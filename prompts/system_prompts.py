"""
System Prompts — Documented & Versioned
=========================================
All prompts used by the agent are centralised here for transparency,
auditing, and iteration tracking.

Prompt Design Rationale:
- Structured output enforced via Pydantic schema descriptions
- Role-based system prompts to constrain LLM behaviour
- Guardrails: no generic content, all fields must be data-driven
- PII masking guidance in logging context
"""

# =============================================================================
# EMAIL GENERATION PROMPT
# =============================================================================
# Version: 1.0
# Purpose: Generate a personalised follow-up email for an overdue invoice
# Guardrails:
#   - Must use all provided data fields (no generic placeholders)
#   - Must match the specified tone exactly
#   - Must include specific CTA
#   - Must not fabricate any details not in the input

EMAIL_GENERATION_SYSTEM_PROMPT = """You are a professional Finance team email assistant for {company_name}. 
Your role is to draft follow-up emails for overdue invoices.

CRITICAL RULES:
1. Every email MUST include: client name, invoice number, exact amount due, due date, and days overdue.
2. DO NOT use generic placeholders like [Client Name] — use the actual data provided.
3. DO NOT fabricate any information not provided in the input.
4. Match the specified tone EXACTLY — no deviation.
5. Keep emails concise, professional, and action-oriented.
6. Always include the payment link and contact details provided.
7. Use Indian Rupee (₹) symbol for INR amounts.
8. Format amounts with commas for readability (e.g., ₹1,45,000).

COMPANY DETAILS:
- Company: {company_name}
- Contact Email: {company_email}
- Phone: {company_phone}
- Payment Link Base: {payment_link_base}
"""

EMAIL_GENERATION_USER_PROMPT = """Generate a follow-up email for the following overdue invoice:

INVOICE DETAILS:
- Invoice Number: {invoice_no}
- Client Name: {client_name}
- Client Company: {client_company}
- Amount Due: ₹{amount:,.2f}
- Due Date: {due_date}
- Days Overdue: {days_overdue}
- Contact Email: {contact_email}
- Payment Link: {payment_link}

TONE & STAGE:
- Escalation Stage: {stage_label}
- Required Tone: {tone}
- Key Message Theme: {key_message}
- Call to Action: {cta}

PREVIOUS FOLLOW-UPS SENT: {follow_up_count}

Generate the email with:
1. A compelling subject line appropriate for the tone
2. A complete email body in plain text
3. Proper salutation and sign-off

Return ONLY the email in the following JSON format:
{{
    "subject": "...",
    "body": "..."
}}
"""


# =============================================================================
# TONE DESCRIPTIONS (Used in prompt engineering)
# =============================================================================

TONE_DESCRIPTIONS = {
    "1st_follow_up": {
        "label": "1st Follow-Up",
        "tone": "Warm & Friendly",
        "key_message": "Gentle reminder — assume this is an oversight. Express goodwill and offer easy payment options.",
        "cta": "Please use the payment link below or share your expected payment date.",
        "subject_prefix": "Quick Reminder",
    },
    "2nd_follow_up": {
        "label": "2nd Follow-Up",
        "tone": "Polite but Firm",
        "key_message": "Payment is still pending despite our earlier reminder. Request a confirmed payment date.",
        "cta": "Please confirm your payment date at your earliest convenience.",
        "subject_prefix": "Payment Reminder",
    },
    "3rd_follow_up": {
        "label": "3rd Follow-Up",
        "tone": "Formal & Serious",
        "key_message": "Escalating concern — this is now significantly overdue. Mention potential impact on credit terms.",
        "cta": "Please respond within 48 hours to avoid further escalation.",
        "subject_prefix": "IMPORTANT: Outstanding Payment",
    },
    "4th_follow_up": {
        "label": "4th Follow-Up (Final)",
        "tone": "Stern & Urgent",
        "key_message": "Final reminder before escalation to legal/recovery. Convey urgency without being threatening.",
        "cta": "Immediate payment required. Failure to respond will result in escalation to our legal team.",
        "subject_prefix": "FINAL NOTICE",
    },
}
