from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.models import Transaction


@dataclass
class SpendingSummary:
    total_income: float
    total_expenses: float
    net: float
    transaction_count: int
    top_categories: list[tuple[str, float]]
    monthly_expenses: dict[str, float]
    avg_daily_burn: float

    def to_prompt_block(self) -> str:
        cats = ", ".join(f"{c}: ${a:.2f}" for c, a in self.top_categories[:6])
        months = ", ".join(f"{m}: ${a:.2f}" for m, a in sorted(self.monthly_expenses.items())[-6:])
        return (
            f"Transactions: {self.transaction_count}\n"
            f"Total income: ${self.total_income:.2f}\n"
            f"Total expenses: ${self.total_expenses:.2f}\n"
            f"Net: ${self.net:.2f}\n"
            f"Avg daily burn (expenses): ${self.avg_daily_burn:.2f}\n"
            f"Top categories: {cats or 'n/a'}\n"
            f"Monthly expenses: {months or 'n/a'}"
        )


def transactions_to_frame(transactions: list[Transaction]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": t.date,
                "description": t.description,
                "amount": t.amount,
                "category": t.category,
                "is_expense": t.amount < 0,
                "abs_amount": abs(t.amount),
            }
            for t in transactions
        ]
    )


def summarize(transactions: list[Transaction]) -> SpendingSummary:
    if not transactions:
        return SpendingSummary(0, 0, 0, 0, [], {}, 0.0)

    df = transactions_to_frame(transactions)
    income = df.loc[df["amount"] > 0, "amount"].sum()
    expenses = df.loc[df["amount"] < 0, "amount"].abs().sum()
    net = float(df["amount"].sum())

    exp_df = df[df["is_expense"]]
    by_cat = (
        exp_df.groupby("category")["abs_amount"]
        .sum()
        .sort_values(ascending=False)
        .head(8)
    )
    top_categories = [(str(k), float(v)) for k, v in by_cat.items()]

    exp_df = exp_df.copy()
    exp_df["month"] = pd.to_datetime(exp_df["date"]).dt.to_period("M").astype(str)
    monthly = exp_df.groupby("month")["abs_amount"].sum().to_dict()
    monthly_expenses = {str(k): float(v) for k, v in monthly.items()}

    days = max((df["date"].max() - df["date"].min()).days, 1)
    avg_burn = float(expenses) / days if expenses else 0.0

    return SpendingSummary(
        total_income=float(income),
        total_expenses=float(expenses),
        net=net,
        transaction_count=len(transactions),
        top_categories=top_categories,
        monthly_expenses=monthly_expenses,
        avg_daily_burn=avg_burn,
    )


def category_pie_chart(transactions: list[Transaction]) -> go.Figure:
    df = transactions_to_frame(transactions)
    exp = df[df["is_expense"]]
    if exp.empty:
        fig = go.Figure()
        fig.update_layout(title="No expenses to chart")
        return fig
    grouped = exp.groupby("category", as_index=False)["abs_amount"].sum()
    fig = px.pie(grouped, names="category", values="abs_amount", title="Spending by Category", hole=0.35)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


def monthly_trend_chart(transactions: list[Transaction]) -> go.Figure:
    df = transactions_to_frame(transactions)
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)
    exp = df[df["is_expense"]].groupby("month", as_index=False)["abs_amount"].sum()
    if exp.empty:
        fig = go.Figure()
        fig.update_layout(title="No monthly expense data")
        return fig
    fig = px.bar(exp, x="month", y="abs_amount", title="Monthly Expenses", labels={"abs_amount": "USD"})
    return fig
