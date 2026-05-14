"""
Email Sender Service
=====================
Supports two modes:
  - dry_run: Logs the email to console and audit trail (default, safe)
  - smtp: Sends via SMTP (requires valid credentials in .env)
"""

import logging
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import config
from models.schemas import GeneratedEmail, SendStatus

logger = logging.getLogger(__name__)


class EmailSender:
    """Send or simulate sending follow-up emails."""

    def __init__(self, mode: str = "dry_run"):
        """
        Args:
            mode: "dry_run" (log only) or "smtp" (real send).
        """
        self.mode = mode
        self._send_count = 0
        self._last_reset = time.time()

    def _check_rate_limit(self) -> bool:
        """Simple rate limiter to prevent email flooding."""
        now = time.time()
        if now - self._last_reset > 60:
            self._send_count = 0
            self._last_reset = now
        
        if self._send_count >= config.RATE_LIMIT_PER_MINUTE:
            logger.warning("Rate limit reached. Waiting before next send...")
            return False
        return True

    def send(self, email: GeneratedEmail) -> tuple[SendStatus, Optional[str]]:
        """
        Send or simulate sending an email.
        
        Args:
            email: The generated email to send.
        
        Returns:
            Tuple of (SendStatus, error_message or None).
        """
        if not self._check_rate_limit():
            time.sleep(5)  # Back off briefly

        if self.mode == "smtp":
            return self._send_smtp(email)
        else:
            return self._send_dry_run(email)

    def _send_dry_run(self, email: GeneratedEmail) -> tuple[SendStatus, Optional[str]]:
        """Simulate sending — log to console."""
        self._send_count += 1
        
        logger.info(
            f"\n{'='*60}\n"
            f"[DRY RUN] Email Would Be Sent\n"
            f"{'='*60}\n"
            f"To:      {email.client_email}\n"
            f"Subject: {email.subject}\n"
            f"Tone:    {email.tone_used}\n"
            f"Stage:   {email.stage.value}\n"
            f"{'─'*60}\n"
            f"{email.body}\n"
            f"{'='*60}\n"
        )
        
        return SendStatus.DRY_RUN, None

    def _send_smtp(self, email: GeneratedEmail) -> tuple[SendStatus, Optional[str]]:
        """Send via SMTP."""
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = f"{config.SMTP_CONFIG['from_name']} <{config.SMTP_CONFIG['from_email']}>"
            msg["To"] = email.client_email
            msg["Subject"] = email.subject
            msg["Reply-To"] = config.COMPANY_EMAIL
            
            # Plain text body
            msg.attach(MIMEText(email.body, "plain", "utf-8"))
            
            with smtplib.SMTP(
                config.SMTP_CONFIG["host"],
                config.SMTP_CONFIG["port"],
            ) as server:
                server.starttls()
                server.login(
                    config.SMTP_CONFIG["username"],
                    config.SMTP_CONFIG["password"],
                )
                server.send_message(msg)
            
            self._send_count += 1
            logger.info(f"[SENT] Email sent to {email.client_email} -- {email.subject}")
            return SendStatus.SENT, None
        
        except smtplib.SMTPAuthenticationError as e:
            error_msg = f"SMTP authentication failed: {e}"
            logger.error(error_msg)
            return SendStatus.FAILED, error_msg
        
        except smtplib.SMTPException as e:
            error_msg = f"SMTP error: {e}"
            logger.error(error_msg)
            return SendStatus.FAILED, error_msg
        
        except Exception as e:
            error_msg = f"Unexpected error sending email: {e}"
            logger.error(error_msg)
            return SendStatus.FAILED, error_msg
