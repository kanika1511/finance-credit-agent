"""
Finance Credit Follow-Up Email Agent — Configuration Module
============================================================
Centralised configuration loaded from environment variables.
All secrets are read from .env via python-dotenv.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# Paths
# =============================================================================
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"

# Ensure directories exist
LOGS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# =============================================================================
# LLM Configuration
# =============================================================================
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL = "gemini-2.0-flash"
LLM_TEMPERATURE = 0.3  # Low temperature for consistent, professional output

# =============================================================================
# Data Source
# =============================================================================
DATA_FILE_PATH = Path(os.getenv("DATA_FILE_PATH", str(DATA_DIR / "sample_invoices.csv")))

# =============================================================================
# Email Configuration
# =============================================================================
EMAIL_MODE = os.getenv("EMAIL_MODE", "dry_run")  # "dry_run" or "smtp"

SMTP_CONFIG = {
    "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
    "port": int(os.getenv("SMTP_PORT", "587")),
    "username": os.getenv("SMTP_USERNAME", ""),
    "password": os.getenv("SMTP_PASSWORD", ""),
    "from_email": os.getenv("SMTP_FROM_EMAIL", "finance@company.com"),
    "from_name": os.getenv("SMTP_FROM_NAME", "Finance Team"),
}

# =============================================================================
# Audit & Logging
# =============================================================================
AUDIT_DB_PATH = Path(os.getenv("AUDIT_DB_PATH", str(LOGS_DIR / "audit.db")))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# =============================================================================
# Security
# =============================================================================
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))

# =============================================================================
# Company Details (used in email generation)
# =============================================================================
COMPANY_NAME = "Horizon Finance Ltd."
COMPANY_EMAIL = "accounts@horizonfinance.com"
COMPANY_PHONE = "+91-11-4567-8900"
PAYMENT_LINK_BASE = "https://pay.horizonfinance.com/invoice/"
