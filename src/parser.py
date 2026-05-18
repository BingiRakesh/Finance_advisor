from __future__ import annotations

import io
import re
from datetime import date, datetime
from typing import BinaryIO

import pandas as pd

from src.models import Transaction

# Keyword rules for auto-categorization (demo-friendly, no ML dependency)
CATEGORY_RULES: list[tuple[str, str]] = [
    (r"uber|lyft|metro|bus|gas|fuel|parking", "Transport"),
    (r"starbucks|mcdonald|restaurant|cafe|doordash|grubhub|grocery|whole foods|trader", "Food"),
    (r"rent|landlord|housing|dorm", "Housing"),
    (r"spotify|netflix|steam|gaming|movie", "Entertainment"),
    (r"amazon|target|walmart|clothing|nike", "Shopping"),
    (r"tuition|bookstore|university|college|course", "Education"),
    (r"pharmacy|cvs|health|gym|fitness", "Health"),
    (r"salary|payroll|deposit|refund|stipend", "Income"),
    (r"electric|internet|phone|utility|wifi", "Utilities"),
]

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%m-%Y", "%Y/%m/%d")


def infer_category(description: str) -> str:
    text = description.lower()
    for pattern, category in CATEGORY_RULES:
        if re.search(pattern, text):
            return category
    return "Other"


def _parse_date(value: str) -> date:
    value = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return datetime.fromisoformat(value[:10]).date()


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    mapping = {
        "transaction date": "date",
        "trans date": "date",
        "posted date": "date",
        "details": "description",
        "memo": "description",
        "narration": "description",
        "merchant": "description",
        "payee": "description",
        "debit": "amount",
        "credit": "amount",
        "transaction amount": "amount",
        "type": "category",
    }
    renamed = {c: mapping.get(c.strip().lower(), c.strip().lower()) for c in df.columns}
    out = df.rename(columns=renamed)
    required = {"date", "description", "amount"}
    missing = required - set(out.columns)
    if missing:
        raise ValueError(f"CSV missing columns: {', '.join(sorted(missing))}. Need date, description, amount.")
    return out


def parse_csv(file_obj: BinaryIO, source: str = "csv") -> list[Transaction]:
    df = pd.read_csv(file_obj)
    df = _normalize_columns(df)
    transactions: list[Transaction] = []

    for _, row in df.iterrows():
        desc = str(row["description"]).strip()
        amount = float(row["amount"])
        # If separate debit/credit style slipped through, prefer signed amount column
        if "category" in df.columns and pd.notna(row["category"]):
            category = str(row["category"]).strip()
        else:
            category = infer_category(desc)
        transactions.append(
            Transaction(
                date=_parse_date(str(row["date"])),
                description=desc,
                amount=amount,
                category=category,
                source=source,
            )
        )
    return transactions


def parse_pdf_text(text: str, source: str = "pdf") -> list[Transaction]:
    """Best-effort parser for simple statement-like PDF text."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    pattern = re.compile(
        r"(?P<date>\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+"
        r"(?P<desc>.+?)\s+"
        r"(?P<amount>-?\$?\d[\d,]*\.\d{2})"
    )
    transactions: list[Transaction] = []
    for line in lines:
        match = pattern.search(line)
        if not match:
            continue
        desc = match.group("desc").strip()
        amount_str = match.group("amount").replace("$", "").replace(",", "")
        amount = float(amount_str)
        transactions.append(
            Transaction(
                date=_parse_date(match.group("date")),
                description=desc,
                amount=amount,
                category=infer_category(desc),
                source=source,
            )
        )
    return transactions


def parse_upload(filename: str, raw_bytes: bytes) -> tuple[list[Transaction], str]:
    """Route upload by extension; return transactions and extraction notes."""
    name = filename.lower()
    notes: list[str] = []

    if name.endswith(".csv"):
        txs = parse_csv(io.BytesIO(raw_bytes), source="csv")
        notes.append(f"Parsed {len(txs)} transactions from CSV.")
        return txs, " ".join(notes)

    if name.endswith(".pdf"):
        from src.ocr import extract_text_from_pdf, normalize_whitespace

        text = normalize_whitespace(extract_text_from_pdf(io.BytesIO(raw_bytes)))
        if not text:
            raise ValueError("No extractable text in PDF. Try CSV or a text-based statement PDF.")
        txs = parse_pdf_text(text, source="pdf")
        if not txs:
            notes.append("PDF text extracted but no transaction lines matched. Try CSV for best results.")
            return [], " ".join(notes)
        notes.append(f"Extracted PDF text ({len(text)} chars), parsed {len(txs)} transactions.")
        return txs, " ".join(notes)

    if name.endswith((".png", ".jpg", ".jpeg", ".webp")):
        from src.ocr import extract_text_from_image, normalize_whitespace

        text = normalize_whitespace(extract_text_from_image(raw_bytes))
        if not text:
            raise ValueError("OCR returned empty text. Use a clearer image or CSV.")
        txs = parse_pdf_text(text, source="ocr")
        notes.append(f"OCR extracted {len(text)} chars, parsed {len(txs)} transactions.")
        return txs, " ".join(notes)

    raise ValueError("Unsupported file type. Upload CSV, PDF, or PNG/JPG.")
