"""
Credit Follow-Up Agent — Main Orchestrator
============================================
Implements a ReAct-style agent loop:
  1. Ingest data → 2. Determine escalation → 3. Generate email →
  4. Send/dry-run → 5. Log audit → 6. Report
"""

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import config
from models.schemas import (
    AgentRunSummary, AuditEntry, EscalationStage,
    GeneratedEmail, InvoiceRecord, SendStatus,
)
from agents.tone_engine import determine_escalation
from agents.email_generator import EmailGenerator
from services.data_ingestion import load_invoice_data, filter_overdue_records
from services.email_sender import EmailSender
from services.audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class CreditFollowUpAgent:
    """
    Main orchestrator agent for the credit follow-up workflow.

    Agent Architecture: ReAct (Reason → Act) loop
    - Reason: Determine escalation stage for each overdue record
    - Act: Generate email, send/dry-run, log audit entry
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        email_mode: Optional[str] = None,
        data_path: Optional[Path] = None,
    ):
        self.data_path = data_path or config.DATA_FILE_PATH
        self.email_mode = email_mode or config.EMAIL_MODE

        # Initialize components
        self.email_generator = EmailGenerator(api_key=api_key)
        self.email_sender = EmailSender(mode=self.email_mode)
        self.audit_logger = AuditLogger(db_path=config.AUDIT_DB_PATH)

        logger.info(
            f"CreditFollowUpAgent initialised | "
            f"Mode: {self.email_mode} | Data: {self.data_path}"
        )

    def run(self, data_path: Optional[Path] = None) -> AgentRunSummary:
        """
        Execute the full agent pipeline.

        Returns:
            AgentRunSummary with counts and details.
        """
        summary = AgentRunSummary(run_timestamp=datetime.now())
        path = data_path or self.data_path

        # Step 1: Ingest data
        logger.info("=" * 60)
        logger.info("STEP 1: Loading invoice data...")
        all_records = load_invoice_data(path)
        overdue_records = filter_overdue_records(all_records)
        summary.total_records_processed = len(overdue_records)

        if not overdue_records:
            logger.info("No overdue records found. Agent run complete.")
            return summary

        logger.info(f"Processing {len(overdue_records)} overdue records...")

        # Step 2-5: Process each record
        for i, record in enumerate(overdue_records, 1):
            logger.info(f"\n{'─'*60}")
            logger.info(f"Processing [{i}/{len(overdue_records)}]: {record.invoice_no}")
            self._process_record(record, summary)
            # Rate limit: wait between LLM calls to stay within free tier quota
            if i < len(overdue_records):
                time.sleep(4)

        # Step 6: Export results
        logger.info("\n" + "=" * 60)
        logger.info("STEP 6: Generating report...")
        output_path = config.OUTPUT_DIR / "sample_emails.json"
        self.audit_logger.export_to_json(output_path)

        self._print_summary(summary)
        return summary

    def _process_record(self, record: InvoiceRecord, summary: AgentRunSummary):
        """Process a single overdue record through the pipeline."""

        # Step 2: Determine escalation
        escalation = determine_escalation(record)

        # Check if flagged for legal (Stage 5+)
        if not escalation.should_send_email:
            logger.warning(
                f"[FLAG] {record.invoice_no}: FLAGGED FOR LEGAL REVIEW "
                f"({record.days_overdue} days overdue)"
            )
            summary.records_flagged_for_legal += 1
            summary.flagged_records.append(record)

            # Log the flag in audit trail
            self.audit_logger.log_entry(AuditEntry(
                invoice_no=record.invoice_no,
                client_name=record.client_name,
                client_email=record.contact_email,
                stage=escalation.stage,
                tone_used=escalation.tone,
                subject="[FLAGGED] Manual review required",
                body=f"Record flagged for legal/finance review. {record.days_overdue} days overdue. Amount: {record.amount}",
                send_status=SendStatus.FLAGGED,
                days_overdue=record.days_overdue,
                amount_due=record.amount,
            ))
            return

        # Step 3: Generate email via LLM
        try:
            email = self.email_generator.generate_email(record, escalation)
            summary.emails_generated += 1
        except Exception as e:
            logger.error(f"[ERROR] Email generation failed for {record.invoice_no}: {e}")
            summary.errors += 1
            self.audit_logger.log_entry(AuditEntry(
                invoice_no=record.invoice_no,
                client_name=record.client_name,
                client_email=record.contact_email,
                stage=escalation.stage,
                tone_used=escalation.tone,
                subject="[ERROR] Generation failed",
                body="",
                send_status=SendStatus.FAILED,
                days_overdue=record.days_overdue,
                amount_due=record.amount,
                error_message=str(e),
            ))
            return

        # Step 4: Send / dry-run
        send_status, error_msg = self.email_sender.send(email)

        if send_status == SendStatus.SENT:
            summary.emails_sent += 1
        elif send_status == SendStatus.DRY_RUN:
            summary.emails_dry_run += 1
        else:
            summary.errors += 1

        summary.details.append(email)

        # Step 5: Audit log
        self.audit_logger.log_entry(AuditEntry(
            invoice_no=email.invoice_no,
            client_name=email.client_name,
            client_email=email.client_email,
            stage=email.stage,
            tone_used=email.tone_used,
            subject=email.subject,
            body=email.body,
            send_status=send_status,
            days_overdue=email.days_overdue,
            amount_due=email.amount_due,
            error_message=error_msg,
        ))

    def _print_summary(self, summary: AgentRunSummary):
        """Print a formatted run summary."""
        logger.info(
            f"\n{'='*60}\n"
            f"AGENT RUN SUMMARY\n"
            f"{'='*60}\n"
            f"  Total records processed:   {summary.total_records_processed}\n"
            f"  Emails generated:          {summary.emails_generated}\n"
            f"  Emails sent:               {summary.emails_sent}\n"
            f"  Emails dry-run:            {summary.emails_dry_run}\n"
            f"  Flagged for legal review:  {summary.records_flagged_for_legal}\n"
            f"  Errors:                    {summary.errors}\n"
            f"{'='*60}"
        )
