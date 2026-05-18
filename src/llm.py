from __future__ import annotations

import os

from src.analytics import SpendingSummary
from src.prompts import CHAT_SYSTEM, CHAT_USER, INSIGHTS_SYSTEM, INSIGHTS_USER


def _api_key() -> str | None:
    return os.getenv("OPENAI_API_KEY")


def llm_available() -> bool:
    return bool(_api_key())


def _chat_completion(system: str, user: str, max_tokens: int = 700) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=_api_key())
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=max_tokens,
    )
    return (response.choices[0].message.content or "").strip()


def generate_insights(summary: SpendingSummary) -> tuple[str, str]:
    """Returns (insights_text, mode) where mode is 'llm' or 'demo'."""
    if llm_available():
        text = _chat_completion(
            INSIGHTS_SYSTEM,
            INSIGHTS_USER.format(summary=summary.to_prompt_block()),
            max_tokens=800,
        )
        return text, "llm"

    return _demo_insights(summary), "demo"


def answer_question(question: str, context: str) -> tuple[str, str]:
    if llm_available():
        text = _chat_completion(
            CHAT_SYSTEM,
            CHAT_USER.format(context=context, question=question),
            max_tokens=400,
        )
        return text, "llm"
    return _demo_answer(question, context), "demo"


def _demo_insights(summary: SpendingSummary) -> str:
    top = summary.top_categories[:3]
    top_lines = "\n".join(f"- **{c}**: ${a:.2f}" for c, a in top) if top else "- Upload more data to see patterns."
    net_note = "positive" if summary.net >= 0 else "negative"
    return f"""## Overview
You tracked **{summary.transaction_count}** transactions with **${summary.total_expenses:.2f}** in expenses and **${summary.total_income:.2f}** in income (net: **${summary.net:.2f}**, {net_note}).

## Top Spending Patterns
{top_lines}

## Budget Alerts
- Daily burn rate is about **${summary.avg_daily_burn:.2f}/day** — review if this exceeds your weekly budget target.
- Categories not in your top list may hide small recurring charges (subscriptions).

## Actionable Tips
1. Set a weekly cap for your #1 category and check mid-week.
2. Move one discretionary subscription to a shared student plan or free tier.
3. Export CSV monthly so you can compare term-over-term in this app.

*Demo mode: add `OPENAI_API_KEY` for LLM-generated insights.*"""


def _demo_answer(question: str, context: str) -> str:
    q = question.lower()
    if "food" in q or "dining" in q:
        hint = "Search the retrieved lines for Food category amounts."
    elif "transport" in q or "uber" in q:
        hint = "Look for Transport-related merchants in the context below."
    elif "month" in q:
        hint = "Compare monthly totals in the summary and retrieved lines."
    else:
        hint = "Use the retrieved transaction lines to sum or compare categories."

    return (
        f"**Demo advisor** ({hint})\n\n"
        f"Based on retrieved context:\n{context}\n\n"
        f"*Add `OPENAI_API_KEY` for natural-language answers grounded by RAG.*"
    )
