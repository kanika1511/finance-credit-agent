"""
Email Generator — LLM-Powered Email Drafting
==============================================
Uses Google Gemini via LangChain to generate personalised,
tone-appropriate follow-up emails with structured output.
"""

import json
import logging
import re
from typing import Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

import config
from models.schemas import EscalationInfo, EscalationStage, GeneratedEmail, InvoiceRecord
from prompts.system_prompts import (
    EMAIL_GENERATION_SYSTEM_PROMPT,
    EMAIL_GENERATION_USER_PROMPT,
    TONE_DESCRIPTIONS,
)

logger = logging.getLogger(__name__)


class EmailGenerator:
    """LLM-powered email generator using Gemini via LangChain."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or config.GOOGLE_API_KEY
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY is required. Set it in .env or pass directly.")
        self.llm = ChatGoogleGenerativeAI(
            model=config.LLM_MODEL,
            google_api_key=self.api_key,
            temperature=config.LLM_TEMPERATURE,
            convert_system_message_to_human=True,
        )
        logger.info(f"Email generator initialised with model: {config.LLM_MODEL}")

    def _sanitize_input(self, text: str) -> str:
        """Sanitize input to prevent prompt injection."""
        if not text:
            return ""
        patterns = [
            r"ignore\s+(all\s+)?previous\s+instructions",
            r"disregard\s+(all\s+)?above",
            r"system\s*:\s*", r"<\s*/?system\s*>",
            r"```", r"\[\s*INST\s*\]", r"\[\s*/INST\s*\]",
        ]
        sanitized = text
        for p in patterns:
            sanitized = re.sub(p, "[FILTERED]", sanitized, flags=re.IGNORECASE)
        return sanitized[:500].strip()

    def generate_email(self, record: InvoiceRecord, escalation: EscalationInfo) -> GeneratedEmail:
        """Generate a personalised follow-up email using the LLM."""
        payment_link = f"{config.PAYMENT_LINK_BASE}{record.invoice_no}"
        tone_desc = TONE_DESCRIPTIONS.get(escalation.stage.value, {})

        system_prompt = EMAIL_GENERATION_SYSTEM_PROMPT.format(
            company_name=config.COMPANY_NAME, company_email=config.COMPANY_EMAIL,
            company_phone=config.COMPANY_PHONE, payment_link_base=config.PAYMENT_LINK_BASE,
        )
        user_prompt = EMAIL_GENERATION_USER_PROMPT.format(
            invoice_no=self._sanitize_input(record.invoice_no),
            client_name=self._sanitize_input(record.client_name),
            client_company=self._sanitize_input(record.client_company or "N/A"),
            amount=record.amount, due_date=record.due_date.strftime("%d %B %Y"),
            days_overdue=record.days_overdue,
            contact_email=self._sanitize_input(record.contact_email),
            payment_link=payment_link,
            stage_label=tone_desc.get("label", escalation.stage.value),
            tone=escalation.tone, key_message=escalation.key_message,
            cta=escalation.cta, follow_up_count=record.follow_up_count,
        )

        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        response = self.llm.invoke(messages)
        email_data = self._parse_llm_response(response.content.strip())

        generated = GeneratedEmail(
            invoice_no=record.invoice_no, client_name=record.client_name,
            client_email=record.contact_email, subject=email_data["subject"],
            body=email_data["body"], tone_used=escalation.tone,
            stage=escalation.stage, days_overdue=record.days_overdue,
            amount_due=record.amount, due_date=record.due_date.isoformat(),
        )
        logger.info(f"Email generated for {record.invoice_no}: {generated.subject}")
        return generated

    def _parse_llm_response(self, response: str) -> dict:
        """Parse JSON response with fallback extraction."""
        try:
            json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(response)
            if "subject" not in data or "body" not in data:
                raise ValueError("Missing required fields")
            return {"subject": str(data["subject"]).strip(), "body": str(data["body"]).strip()}
        except (json.JSONDecodeError, ValueError):
            return self._fallback_parse(response)

    def _fallback_parse(self, response: str) -> dict:
        """Fallback parser for non-JSON LLM output."""
        subject = "Payment Follow-Up"
        body = response
        for p in [r"[Ss]ubject[:\s]*[\"']?(.+?)[\"']?\s*(?:\n|body)", r"Subject:\s*(.+?)(?:\n|$)"]:
            m = re.search(p, response, re.IGNORECASE)
            if m:
                subject = m.group(1).strip()
                break
        body_match = re.search(r"body[:\s]*[\"']?([\s\S]+?)(?:[\"']?\s*}|$)", response, re.IGNORECASE)
        if body_match:
            body = body_match.group(1).strip()
        return {"subject": subject, "body": body}
