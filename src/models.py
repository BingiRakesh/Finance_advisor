from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Transaction:
    date: date
    description: str
    amount: float  # negative = expense, positive = income
    category: str
    source: str = "upload"

    def to_line(self) -> str:
        kind = "income" if self.amount >= 0 else "expense"
        return (
            f"{self.date.isoformat()} | {self.category} | {self.description} | "
            f"{abs(self.amount):.2f} USD ({kind}) | source={self.source}"
        )
