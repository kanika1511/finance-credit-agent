"""
Data Ingestion Service
=======================
Reads pending credit records from CSV or Excel files,
validates them via Pydantic, and computes derived fields.
"""

import logging
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from models.schemas import InvoiceRecord

logger = logging.getLogger(__name__)


def _parse_date(value) -> Optional[date]:
    """Safely parse various date formats."""
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                continue
    if pd.notna(value):
        try:
            return pd.Timestamp(value).date()
        except Exception:
            pass
    return None


def load_invoice_data(file_path: Path) -> list[InvoiceRecord]:
    """
    Load and validate invoice records from a CSV or Excel file.
    
    Args:
        file_path: Path to the data file (CSV or XLSX).
    
    Returns:
        List of validated InvoiceRecord objects.
    
    Raises:
        FileNotFoundError: If the file doesn't exist.
        ValueError: If the file format is unsupported.
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")
    
    # Read file based on extension
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(file_path)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Use CSV or Excel.")
    
    # Normalise column names: strip whitespace, lowercase, replace spaces with underscores
    df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]
    
    # Column mapping for common variations
    column_aliases = {
        "invoice_number": "invoice_no",
        "invoice_id": "invoice_no",
        "invoice": "invoice_no",
        "client": "client_name",
        "name": "client_name",
        "company": "client_company",
        "email": "contact_email",
        "contact": "contact_email",
        "amount_due": "amount",
        "total": "amount",
        "date_due": "due_date",
        "payment_due": "due_date",
        "followup_count": "follow_up_count",
        "follow_ups": "follow_up_count",
        "reminders_sent": "follow_up_count",
    }
    
    df.rename(columns={k: v for k, v in column_aliases.items() if k in df.columns}, inplace=True)
    
    logger.info(f"Loaded {len(df)} rows from {file_path.name}")
    
    records = []
    errors = []
    
    for idx, row in df.iterrows():
        try:
            due = _parse_date(row.get("due_date"))
            if due is None:
                errors.append(f"Row {idx + 1}: Invalid or missing due_date")
                continue
            
            days_overdue = max(0, (date.today() - due).days)
            
            record = InvoiceRecord(
                invoice_no=str(row.get("invoice_no", "")).strip(),
                client_name=str(row.get("client_name", "")).strip(),
                client_company=str(row.get("client_company", "")) if pd.notna(row.get("client_company")) else None,
                amount=float(row.get("amount", 0)),
                currency=str(row.get("currency", "INR")).strip(),
                due_date=due,
                contact_email=str(row.get("contact_email", "")).strip(),
                follow_up_count=int(row.get("follow_up_count", 0)),
                days_overdue=days_overdue,
                notes=str(row.get("notes", "")) if pd.notna(row.get("notes")) else None,
            )
            records.append(record)
        except Exception as e:
            errors.append(f"Row {idx + 1}: {e}")
            logger.warning(f"Skipping row {idx + 1}: {e}")
    
    if errors:
        logger.warning(f"{len(errors)} rows had validation errors and were skipped")
    
    logger.info(f"Successfully validated {len(records)} invoice records")
    return records


def filter_overdue_records(records: list[InvoiceRecord]) -> list[InvoiceRecord]:
    """Filter to only overdue records (days_overdue > 0)."""
    overdue = [r for r in records if r.days_overdue > 0]
    logger.info(f"Found {len(overdue)} overdue records out of {len(records)} total")
    return overdue
