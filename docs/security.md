# Security Risk Mitigation — Detailed Documentation

## Overview

This document details the security risks identified in the Finance Credit Follow-Up Email Agent and the mitigation strategies implemented. Security is treated as a first-class concern given that the system handles sensitive financial data (invoice details, client PII) and interacts with external services (LLM API, SMTP).

---

## Risk Matrix

| # | Risk | Severity | Likelihood | Mitigation Status |
|---|------|----------|-----------|-------------------|
| 1 | Prompt Injection | High | Medium | ✅ Mitigated |
| 2 | Data Privacy / PII Exposure | High | High | ✅ Mitigated |
| 3 | API Key Exposure | Critical | Medium | ✅ Mitigated |
| 4 | Hallucination Risk | Medium | High | ✅ Mitigated |
| 5 | Unauthorised Access | High | Low | ✅ Mitigated |
| 6 | Email Spoofing | Medium | Low | ✅ Mitigated |
| 7 | Rate Limiting / API Abuse | Medium | Medium | ✅ Mitigated |

---

## Detailed Mitigations

### 1. Prompt Injection

**Risk:** Malicious content in invoice data (e.g., client names, notes fields) could manipulate the LLM's behaviour to generate inappropriate emails or leak system prompts.

**Mitigations Implemented:**
- **Input sanitisation** in `EmailGenerator._sanitize_input()`:
  - Regex patterns filter known injection phrases ("ignore previous instructions", "disregard above", etc.)
  - Markdown/code block delimiters stripped to prevent prompt structure manipulation
  - Input truncation (max 500 chars per field) prevents buffer-overflow-style attacks
- **Structured output enforcement**: LLM is instructed to return JSON with only `subject` and `body` fields
- **Output validation**: Pydantic models validate all LLM output before use
- **System/user prompt separation**: System prompt is isolated from user-supplied data

**Code Reference:** `agents/email_generator.py` — `_sanitize_input()` method

### 2. Data Privacy / PII

**Risk:** Invoice data contains client names, email addresses, and financial details that constitute PII under data protection regulations.

**Mitigations Implemented:**
- **Local processing by default**: All data processing happens locally; only the LLM call sends data externally
- **Dry-run mode**: Default mode prevents any external email transmission during development
- **Audit log PII handling**: SQLite audit trail stores data locally — never transmitted to third parties
- **No PII in logs**: Rich logging configured to show metadata (invoice numbers, stages) rather than full email bodies at INFO level
- **Data masking guidance**: System prompts instruct the LLM not to store or reference data beyond the current request
- **`.env` for sensitive config**: No PII or credentials in source code

**Recommendation for Production:**
- Implement field-level encryption for the audit database
- Add data retention policies with automatic purging
- Use a local/self-hosted LLM for maximum data sovereignty

### 3. API Key Exposure

**Risk:** Google API keys or SMTP credentials could be leaked through source code, logs, or version control.

**Mitigations Implemented:**
- **`python-dotenv`**: All secrets loaded from `.env` file (never hardcoded)
- **`.env.example`**: Template file with placeholder values committed to Git
- **`.gitignore`**: `.env` file explicitly excluded from version control
- **CLI override**: API key can be passed via `--api-key` flag (not persisted)
- **No credential logging**: Logger configuration excludes sensitive config values

**Code Reference:** `config.py`, `.env.example`, `.gitignore`

### 4. Hallucination Risk

**Risk:** LLM could generate incorrect invoice amounts, fabricate client details, or produce inappropriate tone in emails.

**Mitigations Implemented:**
- **Structured output (JSON mode)**: LLM instructed to return structured JSON, parsed and validated
- **Pydantic validation**: All generated emails validated against `GeneratedEmail` schema before sending
- **Data-driven prompts**: Every email field (amount, date, invoice number) is injected from the source data — LLM cannot alter these
- **Low temperature (0.3)**: Reduced randomness for consistent, predictable output
- **Fallback parsing**: If JSON parsing fails, a deterministic fallback extracts content safely
- **Human-in-the-loop**: Streamlit dashboard allows reviewing all generated emails before any real sending
- **Dry-run default**: No emails sent automatically without explicit mode change

**Code Reference:** `agents/email_generator.py` — `_parse_llm_response()`, `config.py` — `LLM_TEMPERATURE`

### 5. Unauthorised Access

**Risk:** Exposed endpoints or the Streamlit dashboard could be accessed by unauthorised users.

**Mitigations Implemented:**
- **No public endpoints**: Application runs locally only; no exposed API
- **API key required**: Agent cannot run without a valid Google API key
- **Streamlit password protection**: Can be enabled via Streamlit's built-in authentication
- **Rate limiting**: `RATE_LIMIT_PER_MINUTE` config prevents automated abuse

**Recommendation for Production:**
- Add OAuth/SSO authentication for the dashboard
- Deploy behind a reverse proxy with IP whitelisting
- Implement role-based access control (RBAC)

### 6. Email Spoofing

**Risk:** Generated emails could appear to come from an unauthorised sender, damaging company reputation.

**Mitigations Implemented:**
- **Verified sender config**: SMTP settings use company-owned email addresses
- **Dry-run mode**: Default mode prevents any email transmission
- **From-address validation**: SMTP configuration requires explicit `SMTP_FROM_EMAIL` setting
- **Reply-To header**: Emails include a Reply-To header pointing to the verified company email

**Recommendation for Production:**
- Configure SPF, DKIM, and DMARC records on the sending domain
- Use a verified email service (SendGrid, Mailgun) with domain authentication
- Implement email signing

### 7. Rate Limiting / API Abuse

**Risk:** Runaway agent loop or misconfiguration could send excessive API calls or emails.

**Mitigations Implemented:**
- **Email rate limiter**: `EmailSender._check_rate_limit()` enforces `RATE_LIMIT_PER_MINUTE`
- **Escalation cap**: After Stage 4 (30+ days), no more automated emails — record flagged for human review
- **Single-run design**: Agent processes the queue once per invocation, not continuously
- **Configurable limits**: Rate limit adjustable via `.env`

**Code Reference:** `services/email_sender.py` — `_check_rate_limit()`

---

## Security Checklist for Deployment

- [ ] `.env` file created with real credentials (never committed)
- [ ] `.env` is in `.gitignore`
- [ ] Dry-run mode tested before switching to SMTP
- [ ] SPF/DKIM/DMARC configured on sending domain
- [ ] Dashboard behind authentication
- [ ] Audit logs backed up regularly
- [ ] API key rotation schedule established
- [ ] Data retention policy defined
