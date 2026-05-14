# Architecture Documentation

## Agent Architecture: ReAct (Reason → Act) Loop

The Finance Credit Follow-Up Agent uses a **ReAct-style** architecture where each overdue invoice record goes through a structured reasoning and action cycle.

### Agent Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    CREDIT FOLLOW-UP AGENT                    │
│                    (ReAct Architecture)                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────┐    ┌──────────────┐    ┌──────────────────┐   │
│  │  CSV /    │───▶│ Data Ingestion│───▶│ Overdue Filter   │   │
│  │  Excel    │    │ (pandas)      │    │ (days_overdue>0) │   │
│  └──────────┘    └──────────────┘    └────────┬─────────┘   │
│                                                │              │
│                    ┌───────────────────────────▼──────┐      │
│                    │     FOR EACH OVERDUE RECORD       │      │
│                    └───────────────────────────┬──────┘      │
│                                                │              │
│  ┌─────────────────────────────────────────────▼──────┐      │
│  │  REASON: Tone Escalation Engine                     │      │
│  │  ┌─────────────────────────────────────────────┐   │      │
│  │  │ days_overdue → Escalation Matrix → Stage     │   │      │
│  │  │                                               │   │      │
│  │  │  1-7d   → Stage 1 (Warm & Friendly)          │   │      │
│  │  │  8-14d  → Stage 2 (Polite but Firm)          │   │      │
│  │  │  15-21d → Stage 3 (Formal & Serious)         │   │      │
│  │  │  22-30d → Stage 4 (Stern & Urgent)           │   │      │
│  │  │  30+d   → 🚩 Flag for Legal (NO email)       │   │      │
│  │  └─────────────────────────────────────────────┘   │      │
│  └─────────────────────────────────────────────┬──────┘      │
│                                                │              │
│                         ┌──────────────────────┤              │
│                         │                      │              │
│                    ┌────▼────┐            ┌────▼────┐        │
│                    │ Stage≤4 │            │ Stage 5 │        │
│                    │ (Email) │            │ (Flag)  │        │
│                    └────┬────┘            └────┬────┘        │
│                         │                      │              │
│  ┌──────────────────────▼──────┐    ┌─────────▼──────────┐  │
│  │  ACT: Email Generator (LLM) │    │ FLAG: Log to audit  │  │
│  │  ┌──────────────────────┐   │    │ Mark for manual     │  │
│  │  │ Gemini 1.5 Flash     │   │    │ legal/finance review│  │
│  │  │ + Prompt Engineering  │   │    └─────────┬──────────┘  │
│  │  │ + Input Sanitisation  │   │              │              │
│  │  │ + JSON Output Parse   │   │              │              │
│  │  └──────────┬───────────┘   │              │              │
│  └─────────────┼───────────────┘              │              │
│                │                               │              │
│  ┌─────────────▼───────────────┐              │              │
│  │  ACT: Email Sender          │              │              │
│  │  ┌────────┐  ┌───────────┐  │              │              │
│  │  │Dry Run │  │   SMTP    │  │              │              │
│  │  │(Log)   │  │(Real Send)│  │              │              │
│  │  └────┬───┘  └─────┬─────┘  │              │              │
│  └───────┼────────────┼────────┘              │              │
│          │            │                        │              │
│  ┌───────▼────────────▼────────────────────────▼──────┐      │
│  │  OBSERVE: SQLite Audit Logger                       │      │
│  │  (timestamp, invoice, stage, tone, status, body)    │      │
│  └─────────────────────────┬──────────────────────────┘      │
│                            │                                  │
│                    ┌───────▼──────────┐                       │
│                    │  JSON Export +    │                       │
│                    │  Dashboard Stats  │                       │
│                    └──────────────────┘                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Component Descriptions

### 1. Data Ingestion (`services/data_ingestion.py`)
- Reads CSV/Excel files via pandas
- Normalises column names and applies alias mapping
- Validates each row against the `InvoiceRecord` Pydantic schema
- Computes `days_overdue` from `due_date` vs. current date

### 2. Tone Escalation Engine (`agents/tone_engine.py`)
- Pure rule-based (no LLM needed) for deterministic, auditable decisions
- Maps `days_overdue` to one of 5 escalation stages
- Returns stage, tone descriptor, key message, CTA, and send/flag decision

### 3. Email Generator (`agents/email_generator.py`)
- LLM-powered (Gemini 1.5 Flash via LangChain)
- Input sanitisation prevents prompt injection
- Structured JSON output with Pydantic validation
- Fallback parser handles non-standard LLM responses

### 4. Email Sender (`services/email_sender.py`)
- Dual-mode: `dry_run` (log only) or `smtp` (real delivery)
- Built-in rate limiter (configurable via `.env`)
- SMTP with TLS encryption

### 5. Audit Logger (`services/audit_logger.py`)
- SQLite database for zero-config persistence
- Logs every action: generation, send, flag, error
- Supports queries by invoice, aggregate stats, and JSON export

### 6. Streamlit Dashboard (`app.py`)
- 5-tab interface: Overview, Queue, Run Agent, Audit Trail, Email Preview
- Interactive charts via Plotly
- File upload for custom data sources
- Real-time agent execution with progress feedback

## Data Flow

```
Input (CSV) → Parse → Validate → Filter Overdue
    → For each record:
        → Determine Escalation Stage (rule-based)
        → If Stage ≤ 4: Generate Email (LLM) → Send/Dry-Run → Log
        → If Stage 5:   Flag for Legal → Log
    → Export Results (JSON) → Dashboard
```

## Technology Rationale

| Decision | Chosen | Alternatives Considered | Why |
|----------|--------|------------------------|-----|
| LLM | Gemini 1.5 Flash | GPT-4o, Claude 3.5 | Free tier, fast inference, good JSON output |
| Framework | LangChain | CrewAI, AutoGen | Mature, excellent Gemini support, large ecosystem |
| Escalation | Rule-based | LLM-based | Deterministic, auditable, no API cost |
| Output | Pydantic JSON | Free-text | Type-safe, validated, structured |
| Audit | SQLite | JSON files, PostgreSQL | Zero-config, portable, queryable |
| UI | Streamlit | Gradio, React | Rapid development, Python-native, built-in charting |
