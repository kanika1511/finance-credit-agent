"""
Audit Logger Service
=====================
SQLite-backed audit trail for every email generated/sent by the agent.
Provides full traceability for compliance and review.
"""

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.schemas import AuditEntry, EscalationStage, SendStatus

logger = logging.getLogger(__name__)


class AuditLogger:
    """SQLite-backed audit trail for the credit follow-up agent."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Create the audit table if it doesn't exist."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    invoice_no TEXT NOT NULL,
                    client_name TEXT NOT NULL,
                    client_email TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    tone_used TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    send_status TEXT NOT NULL,
                    days_overdue INTEGER NOT NULL,
                    amount_due REAL NOT NULL,
                    error_message TEXT
                )
            """)
            conn.commit()
        logger.info(f"Audit database initialised at {self.db_path}")

    def log_entry(self, entry: AuditEntry) -> int:
        """
        Log an audit entry to the database.
        
        Returns:
            The row ID of the inserted entry.
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO audit_log 
                    (timestamp, invoice_no, client_name, client_email, stage,
                     tone_used, subject, body, send_status, days_overdue,
                     amount_due, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.timestamp.isoformat(),
                    entry.invoice_no,
                    entry.client_name,
                    entry.client_email,
                    entry.stage.value,
                    entry.tone_used,
                    entry.subject,
                    entry.body,
                    entry.send_status.value,
                    entry.days_overdue,
                    entry.amount_due,
                    entry.error_message,
                ),
            )
            conn.commit()
            row_id = cursor.lastrowid
        
        logger.debug(f"Audit entry logged: {entry.invoice_no} — {entry.send_status.value}")
        return row_id

    def get_all_entries(self) -> list[AuditEntry]:
        """Retrieve all audit entries, newest first."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY timestamp DESC"
            ).fetchall()
        
        return [
            AuditEntry(
                id=row["id"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                invoice_no=row["invoice_no"],
                client_name=row["client_name"],
                client_email=row["client_email"],
                stage=EscalationStage(row["stage"]),
                tone_used=row["tone_used"],
                subject=row["subject"],
                body=row["body"],
                send_status=SendStatus(row["send_status"]),
                days_overdue=row["days_overdue"],
                amount_due=row["amount_due"],
                error_message=row["error_message"],
            )
            for row in rows
        ]

    def get_entries_by_invoice(self, invoice_no: str) -> list[AuditEntry]:
        """Retrieve audit entries for a specific invoice."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE invoice_no = ? ORDER BY timestamp DESC",
                (invoice_no,),
            ).fetchall()
        
        return [
            AuditEntry(
                id=row["id"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                invoice_no=row["invoice_no"],
                client_name=row["client_name"],
                client_email=row["client_email"],
                stage=EscalationStage(row["stage"]),
                tone_used=row["tone_used"],
                subject=row["subject"],
                body=row["body"],
                send_status=SendStatus(row["send_status"]),
                days_overdue=row["days_overdue"],
                amount_due=row["amount_due"],
                error_message=row["error_message"],
            )
            for row in rows
        ]

    def get_summary_stats(self) -> dict:
        """Get aggregate statistics for the dashboard."""
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
            sent = conn.execute(
                "SELECT COUNT(*) FROM audit_log WHERE send_status = ?",
                (SendStatus.SENT.value,),
            ).fetchone()[0]
            dry_run = conn.execute(
                "SELECT COUNT(*) FROM audit_log WHERE send_status = ?",
                (SendStatus.DRY_RUN.value,),
            ).fetchone()[0]
            flagged = conn.execute(
                "SELECT COUNT(*) FROM audit_log WHERE send_status = ?",
                (SendStatus.FLAGGED.value,),
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM audit_log WHERE send_status = ?",
                (SendStatus.FAILED.value,),
            ).fetchone()[0]
            
            # Stage breakdown
            stage_counts = {}
            for stage in EscalationStage:
                count = conn.execute(
                    "SELECT COUNT(*) FROM audit_log WHERE stage = ?",
                    (stage.value,),
                ).fetchone()[0]
                stage_counts[stage.value] = count
            
            # Total amount at risk
            amount_flagged = conn.execute(
                "SELECT COALESCE(SUM(amount_due), 0) FROM audit_log WHERE send_status = ?",
                (SendStatus.FLAGGED.value,),
            ).fetchone()[0]

        return {
            "total_emails": total,
            "sent": sent,
            "dry_run": dry_run,
            "flagged_for_legal": flagged,
            "failed": failed,
            "stage_breakdown": stage_counts,
            "amount_flagged_for_legal": amount_flagged,
        }

    def export_to_json(self, output_path: Path) -> Path:
        """Export all audit entries to a JSON file."""
        entries = self.get_all_entries()
        data = [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat(),
                "invoice_no": e.invoice_no,
                "client_name": e.client_name,
                "client_email": e.client_email,
                "stage": e.stage.value,
                "tone_used": e.tone_used,
                "subject": e.subject,
                "body": e.body,
                "send_status": e.send_status.value,
                "days_overdue": e.days_overdue,
                "amount_due": e.amount_due,
                "error_message": e.error_message,
            }
            for e in entries
        ]
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Exported {len(data)} audit entries to {output_path}")
        return output_path
