"""
Pydantic Models — Structured Output Schemas
=============================================
All data structures used across the agent pipeline.
Using Pydantic v2 for type-safe validation and LLM structured output.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# =============================================================================
# Enums
# =============================================================================

class EscalationStage(str, Enum):
    """Tone escalation stages matching the mandatory design matrix."""
    STAGE_1 = "1st_follow_up"    # 1-7 days overdue — Warm & Friendly
    STAGE_2 = "2nd_follow_up"    # 8-14 days overdue — Polite but Firm
    STAGE_3 = "3rd_follow_up"    # 15-21 days overdue — Formal & Serious
    STAGE_4 = "4th_follow_up"    # 22-30 days overdue — Stern & Urgent
    ESCALATION = "escalation"    # 30+ days — Flag for Legal


class SendStatus(str, Enum):
    """Email send status."""
    SENT = "sent"
    DRY_RUN = "dry_run"
    FAILED = "failed"
    FLAGGED = "flagged_for_legal"


# =============================================================================
# Input Models
# =============================================================================

class InvoiceRecord(BaseModel):
    """A single pending credit/invoice record from the data source."""
    invoice_no: str = Field(..., description="Unique invoice identifier, e.g. INV-2024-001")
    client_name: str = Field(..., description="Full name of the client/debtor")
    client_company: Optional[str] = Field(None, description="Client's company name")
    amount: float = Field(..., gt=0, description="Amount due in INR")
    currency: str = Field(default="INR", description="Currency code")
    due_date: date = Field(..., description="Original payment due date")
    contact_email: str = Field(..., description="Client's email address")
    follow_up_count: int = Field(default=0, ge=0, description="Number of follow-ups already sent")
    days_overdue: int = Field(default=0, ge=0, description="Computed days overdue")
    notes: Optional[str] = Field(None, description="Any additional notes")

    @field_validator("days_overdue", mode="before")
    @classmethod
    def compute_days_overdue(cls, v, info):
        """Auto-compute days overdue from due_date if not provided."""
        if v and v > 0:
            return v
        due = info.data.get("due_date")
        if due:
            if isinstance(due, str):
                due = date.fromisoformat(due)
            delta = (date.today() - due).days
            return max(0, delta)
        return 0


# =============================================================================
# Escalation Models
# =============================================================================

class EscalationInfo(BaseModel):
    """Escalation stage determination for a record."""
    stage: EscalationStage
    tone: str = Field(..., description="Tone descriptor, e.g. 'Warm & Friendly'")
    key_message: str = Field(..., description="Core message theme")
    cta: str = Field(..., description="Call to action")
    should_send_email: bool = Field(..., description="False if flagged for legal review")


# =============================================================================
# Email Models
# =============================================================================

class GeneratedEmail(BaseModel):
    """LLM-generated follow-up email."""
    invoice_no: str
    client_name: str
    client_email: str
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Full email body in plain text")
    tone_used: str
    stage: EscalationStage
    days_overdue: int
    amount_due: float
    due_date: str


# =============================================================================
# Audit Models
# =============================================================================

class AuditEntry(BaseModel):
    """Audit trail record for every agent action."""
    id: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    invoice_no: str
    client_name: str
    client_email: str
    stage: EscalationStage
    tone_used: str
    subject: str
    body: str
    send_status: SendStatus
    days_overdue: int
    amount_due: float
    error_message: Optional[str] = None


# =============================================================================
# Report Models
# =============================================================================

class AgentRunSummary(BaseModel):
    """Summary of a complete agent run."""
    run_timestamp: datetime = Field(default_factory=datetime.now)
    total_records_processed: int = 0
    emails_generated: int = 0
    emails_sent: int = 0
    emails_dry_run: int = 0
    records_flagged_for_legal: int = 0
    errors: int = 0
    details: list[GeneratedEmail] = Field(default_factory=list)
    flagged_records: list[InvoiceRecord] = Field(default_factory=list)
