"""
Tone Escalation Engine
=======================
Determines the correct escalation stage and tone for each overdue record
based on the mandatory Tone Escalation Matrix.
"""

import logging

from models.schemas import EscalationInfo, EscalationStage, InvoiceRecord

logger = logging.getLogger(__name__)


# =============================================================================
# Escalation Matrix Configuration
# =============================================================================
# This maps days-overdue ranges to escalation stages as per the mandatory design.

ESCALATION_MATRIX = [
    {
        "min_days": 1,
        "max_days": 7,
        "stage": EscalationStage.STAGE_1,
        "tone": "Warm & Friendly",
        "key_message": "Gentle reminder — assume this is an oversight",
        "cta": "Pay now via payment link or bank transfer",
        "should_send_email": True,
    },
    {
        "min_days": 8,
        "max_days": 14,
        "stage": EscalationStage.STAGE_2,
        "tone": "Polite but Firm",
        "key_message": "Payment still pending; request confirmation of payment date",
        "cta": "Confirm payment date at earliest convenience",
        "should_send_email": True,
    },
    {
        "min_days": 15,
        "max_days": 21,
        "stage": EscalationStage.STAGE_3,
        "tone": "Formal & Serious",
        "key_message": "Escalating concern; mention impact on credit terms",
        "cta": "Respond within 48 hours to avoid further escalation",
        "should_send_email": True,
    },
    {
        "min_days": 22,
        "max_days": 30,
        "stage": EscalationStage.STAGE_4,
        "tone": "Stern & Urgent",
        "key_message": "Final reminder before legal/recovery escalation",
        "cta": "Pay immediately or contact us within 24 hours",
        "should_send_email": True,
    },
    {
        "min_days": 31,
        "max_days": 99999,
        "stage": EscalationStage.ESCALATION,
        "tone": "🚩 Flagged for Legal Review",
        "key_message": "Human review required; no automated email will be sent",
        "cta": "Assign to finance manager for manual action",
        "should_send_email": False,
    },
]


def determine_escalation(record: InvoiceRecord) -> EscalationInfo:
    """
    Determine the escalation stage for a given invoice record.
    
    Uses the days_overdue field to look up the correct stage
    from the escalation matrix.
    
    Args:
        record: The invoice record to evaluate.
    
    Returns:
        EscalationInfo with stage, tone, and send decision.
    """
    days = record.days_overdue

    if days <= 0:
        logger.debug(f"{record.invoice_no}: Not overdue (days={days})")
        return EscalationInfo(
            stage=EscalationStage.STAGE_1,
            tone="Not Overdue",
            key_message="No action needed",
            cta="N/A",
            should_send_email=False,
        )

    for level in ESCALATION_MATRIX:
        if level["min_days"] <= days <= level["max_days"]:
            info = EscalationInfo(
                stage=level["stage"],
                tone=level["tone"],
                key_message=level["key_message"],
                cta=level["cta"],
                should_send_email=level["should_send_email"],
            )
            logger.info(
                f"{record.invoice_no}: {days} days overdue → "
                f"{info.stage.value} ({info.tone})"
            )
            return info

    # Fallback: should never reach here, but safety net
    return EscalationInfo(
        stage=EscalationStage.ESCALATION,
        tone="🚩 Flagged for Legal Review",
        key_message="Exceeded all escalation stages",
        cta="Assign to finance manager",
        should_send_email=False,
    )
