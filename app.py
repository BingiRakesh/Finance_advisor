"""AI-Powered Student Finance Analyzer — Streamlit entrypoint."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from src.analytics import category_pie_chart, monthly_trend_chart, summarize
from src.llm import answer_question, generate_insights, llm_available
from src.parser import parse_upload
from src.rag import TransactionRAG

load_dotenv()

SAMPLE_CSV = Path(__file__).parent / "data" / "sample_statement.csv"

st.set_page_config(
    page_title="Student Finance Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main-header { font-size: 2rem; font-weight: 700; margin-bottom: 0.25rem; }
    .sub-header { color: #6b7280; margin-bottom: 1.5rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
        padding: 1rem;
        border-radius: 0.75rem;
        border: 1px solid #e2e8f0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_state() -> None:
    if "transactions" not in st.session_state:
        st.session_state.transactions = []
    if "parse_note" not in st.session_state:
        st.session_state.parse_note = ""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def load_sample() -> None:
    raw = SAMPLE_CSV.read_bytes()
    txs, note = parse_upload("sample_statement.csv", raw)
    st.session_state.transactions = txs
    st.session_state.parse_note = note
    st.session_state.chat_history = []


def sidebar() -> None:
    with st.sidebar:
        st.markdown("### ⚙️ Setup")
        if llm_available():
            st.success("OpenAI connected")
        else:
            st.info("Demo mode — add `OPENAI_API_KEY` in `.env` for full LLM features.")

        st.markdown("---")
        st.markdown("**Quick start**")
        if st.button("Load sample data", use_container_width=True):
            load_sample()
            st.rerun()

        st.markdown("---")
        st.caption("Session-only storage · No database")
        st.caption("Portfolio demo — not financial advice.")


def ingest_tab() -> None:
    st.markdown('<p class="main-header">Upload & Parse</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">CSV (recommended), PDF text statements, or receipt images (OCR).</p>',
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader(
        "Bank export or statement",
        type=["csv", "pdf", "png", "jpg", "jpeg"],
        help="Structured CSV works best for demos and interviews.",
    )

    if uploaded is not None:
        try:
            txs, note = parse_upload(uploaded.name, uploaded.getvalue())
            st.session_state.transactions = txs
            st.session_state.parse_note = note
            st.session_state.chat_history = []
            if txs:
                st.success(note)
            else:
                st.warning(note)
        except Exception as exc:
            st.error(str(exc))

    if st.session_state.parse_note:
        st.caption(st.session_state.parse_note)

    txs = st.session_state.transactions
    if txs:
        st.dataframe(
            [
                {
                    "date": t.date.isoformat(),
                    "description": t.description,
                    "amount": t.amount,
                    "category": t.category,
                    "source": t.source,
                }
                for t in txs
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Upload a file or load sample data from the sidebar.")


def dashboard_tab() -> None:
    txs = st.session_state.transactions
    if not txs:
        st.warning("No transactions yet. Use **Upload & Parse** or load sample data.")
        return

    summary = summarize(txs)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions", summary.transaction_count)
    c2.metric("Total expenses", f"${summary.total_expenses:,.2f}")
    c3.metric("Total income", f"${summary.total_income:,.2f}")
    c4.metric("Net", f"${summary.net:,.2f}")

    st.caption(f"Estimated daily burn (expenses): **${summary.avg_daily_burn:.2f}** / day")

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(category_pie_chart(txs), use_container_width=True)
    with col_b:
        st.plotly_chart(monthly_trend_chart(txs), use_container_width=True)

    if summary.top_categories:
        st.markdown("#### Top categories")
        for cat, amt in summary.top_categories:
            st.progress(min(amt / max(summary.total_expenses, 1), 1.0), text=f"{cat}: ${amt:,.2f}")


def insights_tab() -> None:
    txs = st.session_state.transactions
    if not txs:
        st.warning("Upload data first.")
        return

    summary = summarize(txs)
    st.markdown("#### AI spending insights")
    st.caption("Prompt-engineered analysis over your aggregated summary (not raw PII dumps).")

    if st.button("Generate insights", type="primary"):
        with st.spinner("Analyzing spending patterns..."):
            text, mode = generate_insights(summary)
        st.session_state.last_insights = text
        st.session_state.insights_mode = mode

    if insights := st.session_state.get("last_insights"):
        mode = st.session_state.get("insights_mode", "demo")
        st.caption(f"Generated via: **{mode}**")
        st.markdown(insights)


def advisor_tab() -> None:
    txs = st.session_state.transactions
    if not txs:
        st.warning("Upload data first.")
        return

    rag = TransactionRAG(txs)
    st.markdown("#### Ask your finance advisor (RAG)")
    st.caption("Retrieves relevant transactions, then answers with LLM or demo mode.")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("context"):
                with st.expander("Retrieved context"):
                    st.code(msg["context"])

    question = st.chat_input("e.g. How much did I spend on food?")
    if question:
        context = rag.context_block(question)
        answer, mode = answer_question(question, context)
        st.session_state.chat_history.append(
            {"role": "user", "content": question, "context": None}
        )
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": f"{answer}\n\n*({mode} mode)*",
                "context": context,
            }
        )
        st.rerun()


def main() -> None:
    init_state()
    sidebar()

    st.markdown('<p class="main-header">📊 AI Student Finance Analyzer</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Document intelligence · Analytics · RAG chat · LLM insights — Python + Streamlit, no database.</p>',
        unsafe_allow_html=True,
    )

    tab_upload, tab_dash, tab_insights, tab_advisor = st.tabs(
        ["Upload & Parse", "Dashboard", "AI Insights", "Ask Advisor"]
    )

    with tab_upload:
        ingest_tab()
    with tab_dash:
        dashboard_tab()
    with tab_insights:
        insights_tab()
    with tab_advisor:
        advisor_tab()


if __name__ == "__main__":
    main()
