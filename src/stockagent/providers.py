"""Provider interface; CSV is the first authorized, offline adapter."""
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Protocol
from .models import Portfolio, Position

class PortfolioProvider(Protocol):
    def load(self) -> Portfolio: ...

class CsvPortfolioProvider:
    def __init__(self, path: Path, cash: Decimal):
        self.path, self.cash = path, cash

    def load(self) -> Portfolio:
        positions = []
        required = {"ticker", "sector", "shares", "average_cost", "price", "as_of", "source"}
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if not required.issubset(reader.fieldnames or []):
                raise ValueError("CSV missing required columns")
            for row in reader:
                try:
                    positions.append(Position(
                        row["ticker"].strip().upper(), row["sector"].strip(),
                        int(row["shares"]), Decimal(row["average_cost"]),
                        Decimal(row["price"]), datetime.fromisoformat(row["as_of"]),
                        row["source"].strip(),
                    ))
                except (ValueError, TypeError, AttributeError, InvalidOperation) as exc:
                    raise ValueError(f"Invalid portfolio CSV row {reader.line_num}: {exc}") from exc
        return Portfolio(tuple(positions), self.cash)
