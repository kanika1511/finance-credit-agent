"""
Finance Credit Follow-Up Agent — Streamlit Dashboard
======================================================
Interactive UI showing the agent queue, email previews,
audit trail, and summary statistics.

Run: streamlit run app.py
"""

import sys
import json
from datetime import date, datetime
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import config
from models.schemas import EscalationStage, SendStatus
from services.data_ingestion import load_invoice_data, filter_overdue_records
from services.audit_logger import AuditLogger
from agents.tone_engine import determine_escalation

# =============================================================================
# Page Config
# =============================================================================
st.set_page_config(
    page_title="Credit Follow-Up Agent | Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================================================================
# Custom CSS
# =============================================================================
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    .stage-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .stage-1 { background: #d4edda; color: #155724; }
    .stage-2 { background: #fff3cd; color: #856404; }
    .stage-3 { background: #ffeeba; color: #856404; }
    .stage-4 { background: #f8d7da; color: #721c24; }
    .stage-esc { background: #dc3545; color: white; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8f9fa, #e9ecef);
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    }
</style>
""", unsafe_allow_html=True)


def get_stage_color(stage: str) -> str:
    """Map escalation stage to color."""
    colors = {
        "1st_follow_up": "#28a745",
        "2nd_follow_up": "#ffc107",
        "3rd_follow_up": "#fd7e14",
        "4th_follow_up": "#dc3545",
        "escalation": "#6f42c1",
    }
    return colors.get(stage, "#6c757d")


def get_stage_label(stage: str) -> str:
    """Human-readable stage label."""
    labels = {
        "1st_follow_up": "🟢 Stage 1 — Warm",
        "2nd_follow_up": "🟡 Stage 2 — Firm",
        "3rd_follow_up": "🟠 Stage 3 — Serious",
        "4th_follow_up": "🔴 Stage 4 — Urgent",
        "escalation": "🚩 Escalated — Legal",
    }
    return labels.get(stage, stage)


# =============================================================================
# Sidebar
# =============================================================================
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/money-transfer.png", width=64)
    st.markdown("## ⚙️ Configuration")

    data_source = st.file_uploader(
        "Upload Invoice Data",
        type=["csv", "xlsx"],
        help="Upload CSV or Excel with invoice records",
    )

    api_key_input = st.text_input(
        "Google API Key",
        type="password",
        value=config.GOOGLE_API_KEY or "",
        help="Required for email generation",
    )

    email_mode = st.selectbox(
        "Email Mode",
        ["dry_run", "smtp"],
        help="dry_run: simulate sending | smtp: real emails",
    )

    st.divider()
    st.markdown("### 📋 Quick Info")
    st.markdown(f"**LLM:** Gemini 1.5 Flash")
    st.markdown(f"**Framework:** LangChain")
    st.markdown(f"**Mode:** {email_mode}")


# =============================================================================
# Main Dashboard
# =============================================================================
st.markdown('<div class="main-header">💰 Credit Follow-Up Agent</div>', unsafe_allow_html=True)
st.markdown("*Automated invoice follow-up with intelligent tone escalation*")

# --- Tab Layout ---
tab_overview, tab_queue, tab_run, tab_audit, tab_emails = st.tabs([
    "📊 Overview", "📋 Invoice Queue", "🚀 Run Agent",
    "📝 Audit Trail", "✉️ Email Preview",
])


# =============================================================================
# TAB 1: Overview
# =============================================================================
with tab_overview:
    # Load data for overview
    try:
        if data_source:
            # Save uploaded file temporarily
            temp_path = config.DATA_DIR / data_source.name
            temp_path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp_path, "wb") as f:
                f.write(data_source.getbuffer())
            records = load_invoice_data(temp_path)
        else:
            records = load_invoice_data(config.DATA_FILE_PATH)

        overdue = filter_overdue_records(records)

        # Metrics row
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Total Invoices", len(records))
        with col2:
            st.metric("Overdue", len(overdue), delta=f"-{len(overdue)}" if overdue else None, delta_color="inverse")
        with col3:
            total_amount = sum(r.amount for r in overdue)
            st.metric("Amount at Risk", f"₹{total_amount:,.0f}")
        with col4:
            flagged = sum(1 for r in overdue if r.days_overdue > 30)
            st.metric("🚩 Flagged", flagged)
        with col5:
            avg_days = sum(r.days_overdue for r in overdue) / max(len(overdue), 1)
            st.metric("Avg Days Overdue", f"{avg_days:.0f}")

        st.divider()

        # Charts
        col_left, col_right = st.columns(2)

        with col_left:
            # Stage distribution
            stage_data = []
            for r in overdue:
                esc = determine_escalation(r)
                stage_data.append({"Stage": get_stage_label(esc.stage.value), "Count": 1, "stage_key": esc.stage.value})

            if stage_data:
                df_stages = pd.DataFrame(stage_data)
                df_grouped = df_stages.groupby(["Stage", "stage_key"]).size().reset_index(name="Count")
                fig = px.pie(
                    df_grouped, values="Count", names="Stage",
                    title="Escalation Stage Distribution",
                    color="stage_key",
                    color_discrete_map={
                        "1st_follow_up": "#28a745",
                        "2nd_follow_up": "#ffc107",
                        "3rd_follow_up": "#fd7e14",
                        "4th_follow_up": "#dc3545",
                        "escalation": "#6f42c1",
                    },
                    hole=0.4,
                )
                fig.update_layout(font=dict(size=14))
                st.plotly_chart(fig, use_container_width=True)

        with col_right:
            # Amount by stage
            amount_data = []
            for r in overdue:
                esc = determine_escalation(r)
                amount_data.append({"Stage": get_stage_label(esc.stage.value), "Amount": r.amount, "stage_key": esc.stage.value})

            if amount_data:
                df_amounts = pd.DataFrame(amount_data)
                df_amt_grouped = df_amounts.groupby(["Stage", "stage_key"])["Amount"].sum().reset_index()
                fig2 = px.bar(
                    df_amt_grouped, x="Stage", y="Amount",
                    title="Amount at Risk by Stage (₹)",
                    color="stage_key",
                    color_discrete_map={
                        "1st_follow_up": "#28a745",
                        "2nd_follow_up": "#ffc107",
                        "3rd_follow_up": "#fd7e14",
                        "4th_follow_up": "#dc3545",
                        "escalation": "#6f42c1",
                    },
                )
                fig2.update_layout(showlegend=False, font=dict(size=14))
                st.plotly_chart(fig2, use_container_width=True)

    except FileNotFoundError:
        st.warning("📂 No data file found. Upload one in the sidebar or add sample_invoices.csv to data/")
    except Exception as e:
        st.error(f"Error loading data: {e}")


# =============================================================================
# TAB 2: Invoice Queue
# =============================================================================
with tab_queue:
    st.subheader("📋 Overdue Invoice Queue")

    try:
        if data_source:
            temp_path = config.DATA_DIR / data_source.name
            records = load_invoice_data(temp_path)
        else:
            records = load_invoice_data(config.DATA_FILE_PATH)

        overdue = filter_overdue_records(records)

        if overdue:
            queue_data = []
            for r in overdue:
                esc = determine_escalation(r)
                queue_data.append({
                    "Invoice": r.invoice_no,
                    "Client": r.client_name,
                    "Company": r.client_company or "—",
                    "Amount (₹)": f"₹{r.amount:,.2f}",
                    "Due Date": r.due_date.strftime("%d %b %Y"),
                    "Days Overdue": r.days_overdue,
                    "Stage": get_stage_label(esc.stage.value),
                    "Tone": esc.tone,
                    "Action": "🚩 Flag" if not esc.should_send_email else "📧 Email",
                })

            df = pd.DataFrame(queue_data)
            st.dataframe(df, use_container_width=True, height=450)

            st.download_button(
                "📥 Download Queue as CSV",
                df.to_csv(index=False),
                "overdue_queue.csv",
                "text/csv",
            )
        else:
            st.success("🎉 No overdue invoices! All payments are on track.")

    except Exception as e:
        st.error(f"Error: {e}")


# =============================================================================
# TAB 3: Run Agent
# =============================================================================
with tab_run:
    st.subheader("🚀 Run Follow-Up Agent")

    if not api_key_input:
        st.warning("⚠️ Enter your Google API Key in the sidebar to run the agent.")
    else:
        st.info(f"**Mode:** {email_mode} | **LLM:** Gemini 1.5 Flash")

        col_run, col_status = st.columns([1, 2])

        with col_run:
            run_button = st.button("▶️ Run Agent", type="primary", use_container_width=True)

        if run_button:
            with st.spinner("🤖 Agent is processing overdue invoices..."):
                try:
                    from agents.credit_agent import CreditFollowUpAgent

                    agent = CreditFollowUpAgent(
                        api_key=api_key_input,
                        email_mode=email_mode,
                        data_path=Path(config.DATA_DIR / data_source.name) if data_source else None,
                    )
                    summary = agent.run()

                    st.success("✅ Agent run complete!")

                    # Results
                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric("Processed", summary.total_records_processed)
                    r2.metric("Generated", summary.emails_generated)
                    r3.metric("Sent/Dry-Run", summary.emails_sent + summary.emails_dry_run)
                    r4.metric("🚩 Flagged", summary.records_flagged_for_legal)

                    # Show generated emails
                    if summary.details:
                        st.subheader("📧 Generated Emails")
                        for email in summary.details:
                            with st.expander(f"📨 {email.invoice_no} — {email.subject}"):
                                st.markdown(f"**To:** {email.client_email}")
                                st.markdown(f"**Tone:** {email.tone_used} | **Stage:** {email.stage.value}")
                                st.markdown(f"**Days Overdue:** {email.days_overdue} | **Amount:** ₹{email.amount_due:,.2f}")
                                st.divider()
                                st.text(email.body)

                    if summary.flagged_records:
                        st.subheader("🚩 Flagged for Legal Review")
                        for r in summary.flagged_records:
                            st.error(f"**{r.invoice_no}** — {r.client_name} — ₹{r.amount:,.2f} — {r.days_overdue} days overdue")

                except Exception as e:
                    st.error(f"Agent error: {e}")
                    st.exception(e)


# =============================================================================
# TAB 4: Audit Trail
# =============================================================================
with tab_audit:
    st.subheader("📝 Audit Trail")

    try:
        audit = AuditLogger(db_path=config.AUDIT_DB_PATH)
        entries = audit.get_all_entries()

        if entries:
            stats = audit.get_summary_stats()

            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Total Emails", stats["total_emails"])
            s2.metric("Sent", stats["sent"])
            s3.metric("Dry Run", stats["dry_run"])
            s4.metric("🚩 Flagged", stats["flagged_for_legal"])

            st.divider()

            audit_data = [{
                "Timestamp": e.timestamp.strftime("%Y-%m-%d %H:%M"),
                "Invoice": e.invoice_no,
                "Client": e.client_name,
                "Stage": get_stage_label(e.stage.value),
                "Tone": e.tone_used,
                "Status": e.send_status.value,
                "Subject": e.subject[:60] + "..." if len(e.subject) > 60 else e.subject,
            } for e in entries]

            st.dataframe(pd.DataFrame(audit_data), use_container_width=True, height=400)

            # Export button
            col_export, _ = st.columns([1, 3])
            with col_export:
                export_path = config.OUTPUT_DIR / "audit_export.json"
                if st.button("📥 Export Audit Log"):
                    audit.export_to_json(export_path)
                    st.success(f"Exported to {export_path}")
        else:
            st.info("No audit entries yet. Run the agent first!")

    except Exception as e:
        st.error(f"Error loading audit trail: {e}")


# =============================================================================
# TAB 5: Email Preview
# =============================================================================
with tab_emails:
    st.subheader("✉️ Sample Email Previews")

    sample_path = config.OUTPUT_DIR / "sample_emails.json"

    if sample_path.exists():
        with open(sample_path, "r", encoding="utf-8") as f:
            emails = json.load(f)

        if emails:
            # Filter by stage
            stage_filter = st.selectbox(
                "Filter by Stage",
                ["All"] + [get_stage_label(s.value) for s in EscalationStage],
            )

            for email in emails:
                stage_label = get_stage_label(email.get("stage", ""))
                if stage_filter != "All" and stage_label != stage_filter:
                    continue

                with st.expander(f"📨 {email.get('invoice_no', 'N/A')} — {email.get('subject', 'No Subject')[:80]}"):
                    c1, c2, c3 = st.columns(3)
                    c1.markdown(f"**Client:** {email.get('client_name', 'N/A')}")
                    c2.markdown(f"**Tone:** {email.get('tone_used', 'N/A')}")
                    c3.markdown(f"**Status:** `{email.get('send_status', 'N/A')}`")
                    st.divider()
                    st.text(email.get("body", "No content"))
        else:
            st.info("No sample emails found in the export.")
    else:
        st.info("No sample emails generated yet. Run the agent to generate emails!")


# =============================================================================
# Footer
# =============================================================================
st.divider()
st.markdown(
    "<div style='text-align: center; color: #888; font-size: 0.85rem;'>"
    "Finance Credit Follow-Up Agent v1.0 | Built with LangChain + Gemini 1.5 Flash | "
    "⚠️ Always use dry_run mode for testing"
    "</div>",
    unsafe_allow_html=True,
)
