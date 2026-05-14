https://drive.google.com/file/d/1FnUSPn7F9ysdK7Nf1R1of-zJuBwxtuP8/view?usp=drive_link : DEMO VIDEO
https://drive.google.com/file/d/1BjtNJzprMQ1nblbiqxY0QibkiEhmLnjg/view?usp=drive_link : Presentation link



# 💰 Finance Credit Follow-Up Email Agent

> **AI Enablement Internship — Task 2**  
> An intelligent AI agent that automates follow-up emails for overdue invoices with progressive tone escalation.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![LangChain](https://img.shields.io/badge/LangChain-v0.2+-green?logo=chainlink)
![Gemini](https://img.shields.io/badge/LLM-Gemini%201.5%20Flash-orange?logo=google)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red?logo=streamlit)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Setup & Installation](#setup--installation)
- [Usage](#usage)
- [Tone Escalation Matrix](#tone-escalation-matrix)
- [Security Mitigations](#security-mitigations)
- [Project Structure](#project-structure)
- [Sample Output](#sample-output)

---

## Overview

Finance teams spend significant time chasing overdue payments. Manual follow-ups are inconsistent in tone and timing. This AI agent automates the workflow by:

1. **Reading** pending invoices from CSV/Excel
2. **Determining** the appropriate escalation stage based on days overdue
3. **Generating** personalised, professional emails using Google Gemini LLM
4. **Sending** emails (dry-run mode by default) or flagging for legal review
5. **Logging** every action to a SQLite audit trail for compliance

---

## Features

| Feature | Description |
|---------|-------------|
| 📊 Data Ingestion | CSV/Excel import with auto column mapping and validation |
| 🎭 Tone Escalation | 5-stage escalation matrix (Warm → Stern → Legal Flag) |
| 🤖 LLM Email Generation | Gemini 1.5 Flash generates personalised, tone-appropriate emails |
| 📧 Dual-Mode Sending | Dry-run (safe, default) or SMTP (real email delivery) |
| 📝 Audit Trail | SQLite logging with full traceability |
| 🚩 Escalation Cap | 30+ days overdue → flagged for manual legal/finance review |
| 🛡️ Input Sanitisation | Prompt injection protection on all user-supplied data |
| 📈 Streamlit Dashboard | Interactive UI with charts, queue view, and email previews |
| ⚡ Rate Limiting | Configurable rate limit prevents email flooding |
| 📦 Structured Output | Pydantic v2 models ensure type-safe data throughout |

---

## Architecture

The agent follows a **ReAct (Reason → Act)** architecture:

```
CSV/Excel → Data Ingestion → Filter Overdue Records
    ↓
For each overdue invoice:
    ├── REASON: Determine escalation stage (rule-based)
    ├── ACT: Generate email (LLM) → Send/Dry-run
    └── OBSERVE: Log to audit trail
    ↓
Export Results → Dashboard
```

> 📖 Full architecture documentation: [`docs/architecture.md`](docs/architecture.md)

---

## Tech Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **LLM** | Google Gemini 1.5 Flash | Free tier, fast inference (~1s/email), excellent JSON output, large context window |
| **Agent Framework** | LangChain v0.2+ | Mature ecosystem, native Gemini integration, structured output support |
| **Data Processing** | pandas + Pydantic v2 | Robust CSV/Excel handling with type-safe validation |
| **Email Delivery** | smtplib (dry-run default) | Built-in Python, no external dependencies; SendGrid/Mailgun ready |
| **Audit Trail** | SQLite | Zero-config, portable, queryable, no server setup |
| **Dashboard** | Streamlit + Plotly | Rapid development, interactive charts, Python-native |
| **Logging** | Rich | Beautiful console output with structured formatting |

### Why Gemini 1.5 Flash?
- **Free tier** available for development and testing
- **Fast inference** (~1 second per email generation)
- **Good structured output**: Reliable JSON generation with low hallucination rate
- **Tool-calling support**: Ready for future multi-tool agent expansion
- **1M token context window**: Can handle large batch processing if needed

---

## Setup & Installation

### Prerequisites
- Python 3.10+
- Google AI Studio API key ([Get one free](https://aistudio.google.com/apikey))

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR-USERNAME/finance-credit-agent.git
cd finance-credit-agent

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
copy .env.example .env       # Windows
# cp .env.example .env       # macOS/Linux

# 5. Edit .env and add your Google API key
# GOOGLE_API_KEY=your-key-here
```

---

## Usage

### CLI Mode

```bash
# Run with defaults (dry-run mode, sample data)
python main.py

# Custom data file
python main.py --data path/to/invoices.csv

# Enable real email sending (requires SMTP config in .env)
python main.py --mode smtp

# Verbose logging
python main.py --log-level DEBUG
```

### Streamlit Dashboard

```bash
streamlit run app.py
```

The dashboard provides:
- **📊 Overview**: Metrics and charts showing overdue distribution
- **📋 Invoice Queue**: Sortable table of all overdue invoices with escalation stages
- **🚀 Run Agent**: One-click agent execution with real-time results
- **📝 Audit Trail**: Complete history of all generated/sent emails
- **✉️ Email Preview**: Browse generated emails filtered by stage

---

## Tone Escalation Matrix

| Stage | Trigger | Tone | Key Message | CTA |
|-------|---------|------|-------------|-----|
| 1st Follow-Up | 1–7 days overdue | 🟢 Warm & Friendly | Gentle reminder, assume oversight | Pay now link |
| 2nd Follow-Up | 8–14 days overdue | 🟡 Polite but Firm | Payment still pending | Confirm payment date |
| 3rd Follow-Up | 15–21 days overdue | 🟠 Formal & Serious | Escalating concern | Respond within 48 hrs |
| 4th Follow-Up | 22–30 days overdue | 🔴 Stern & Urgent | Final reminder | Pay immediately |
| Escalation | 30+ days overdue | 🚩 Flagged for Legal | **No auto email** — human review | Assign to manager |

---

## Security Mitigations

| Risk | Mitigation |
|------|-----------|
| **Prompt Injection** | Input sanitisation with regex filtering, structured JSON output, Pydantic validation |
| **Data Privacy / PII** | Local processing, dry-run default, no PII in logs, `.env` for secrets |
| **API Key Exposure** | `python-dotenv`, `.gitignore` excludes `.env`, no hardcoded credentials |
| **Hallucination** | Low temperature (0.3), data-driven prompts, structured output, human-in-the-loop |
| **Unauthorised Access** | Local-only deployment, API key required, rate limiting |
| **Email Spoofing** | Verified sender config, Reply-To headers, dry-run default |

> 📖 Full security documentation: [`docs/security.md`](docs/security.md)

---

## Project Structure

```
finance-credit-agent/
├── .env.example              # Environment template (never commit .env)
├── .gitignore
├── requirements.txt
├── README.md
├── main.py                   # CLI entry point
├── app.py                    # Streamlit dashboard
├── config.py                 # Centralised configuration
├── data/
│   └── sample_invoices.csv   # 12 sample records across all stages
├── agents/
│   ├── credit_agent.py       # Main orchestrator (ReAct loop)
│   ├── tone_engine.py        # Rule-based escalation engine
│   └── email_generator.py    # LLM email generation + sanitisation
├── models/
│   └── schemas.py            # Pydantic v2 data models
├── services/
│   ├── data_ingestion.py     # CSV/Excel reader + validator
│   ├── email_sender.py       # Dry-run / SMTP sender + rate limiter
│   └── audit_logger.py       # SQLite audit trail
├── prompts/
│   └── system_prompts.py     # All LLM prompts (versioned & documented)
├── output/
│   └── sample_emails.json    # Generated sample output
├── logs/
│   └── audit.db              # SQLite audit database
└── docs/
    ├── architecture.md       # Architecture & flow diagrams
    └── security.md           # Security risk mitigations
```

---

## Sample Output

### Stage 1 — Warm & Friendly

> **Subject:** Quick Reminder – Invoice #INV-2025-008 | ₹42,000 Due  
>  
> Hi Meera,  
>  
> I hope you're doing well! This is a friendly reminder that Invoice #INV-2025-008 for ₹42,000.00 was due on 08 May 2025.  
>  
> If you've already processed the payment, please disregard this message. Otherwise, you can use the link below to complete the payment at your convenience:  
>  
> 🔗 https://pay.horizonfinance.com/invoice/INV-2025-008  
>  
> Thank you for your prompt attention!  
>  
> Warm regards,  
> Finance Team | Horizon Finance Ltd.

### Stage 4 — Stern & Urgent

> **Subject:** FINAL NOTICE – Invoice #INV-2025-005 – Immediate Action Required  
>  
> Dear Mr. Singh,  
>  
> This is our final reminder regarding Invoice #INV-2025-005 for ₹3,15,000.00, which is now significantly overdue.  
>  
> Despite our previous reminders, payment remains outstanding. Failure to remit payment within 24 hours will result in escalation to our legal and recovery team.  
>  
> Please act immediately.  
>  
> Contact: accounts@horizonfinance.com | +91-11-4567-8900

---

## Prompt Design

All prompts are centralised in `prompts/system_prompts.py` with:
- **Version tracking** for iteration history
- **Guardrails**: No generic content, all fields data-driven
- **Tone matrix**: Codified tone descriptors for each escalation stage
- **Injection prevention**: Input sanitisation documented inline

Key design decisions:
1. **System prompt** sets the role, rules, and company context
2. **User prompt** injects all invoice-specific data with explicit field labels
3. **JSON output format** specified in the prompt for reliable parsing
4. **Temperature 0.3** balances professionalism with natural language variation

---

## License

This project is developed as part of the AI Enablement Internship Programme. For academic use only.
