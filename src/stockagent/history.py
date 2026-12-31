"""Daily OHLCV research data contract and offline adapter."""
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Protocol

BASES = {"unadjusted", "split_adjusted", "total_return_adjusted", "unknown"}
KINDS = {"synthetic", "user_supplied", "licensed"}

@dataclass(frozen=True)
class DailyBar:
    ticker: str
    session: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    as_of: datetime
    source: str
    basis: str
    kind: str

    def __post_init__(self):
        if not self.ticker.strip() or not self.source.strip():
            raise ValueError("Ticker and source required")
        if self.basis not in BASES or self.kind not in KINDS:
            raise ValueError("Invalid adjustment basis or source kind")
        if self.as_of.tzinfo is None or self.as_of.utcoffset() is None:
            raise ValueError("Quote timestamp requires timezone")
        if self.as_of.date() != self.session:
            raise ValueError("Timestamp date must match session in supplied local offset")
        if any(not x.is_finite() or x <= 0 for x in (self.open, self.high, self.low, self.close)):
            raise ValueError("OHLC must be finite positive prices")
        if not self.low <= min(self.open, self.close) <= max(self.open, self.close) <= self.high:
            raise ValueError("Invalid OHLC relationship")
        if type(self.volume) is not int or self.volume < 0:
            raise ValueError("Volume must be a nonnegative integer")

@dataclass(frozen=True)
class DailyHistory:
    bars: tuple[DailyBar, ...]

    def __post_init__(self):
        if not self.bars:
            raise ValueError("No history rows")
        first = self.bars[0]
        previous = None
        for b in self.bars:
            if (b.ticker, b.source, b.basis, b.kind) != (first.ticker, first.source, first.basis, first.kind):
                raise ValueError("Mixed ticker, provider, adjustment basis or source kind")
            if previous and (b.session <= previous.session or b.as_of <= previous.as_of):
                raise ValueError("Duplicate or out-of-order sessions/timestamps")
            previous = b

    def quality(self, now: datetime, max_age=timedelta(days=3)) -> dict:
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Evaluation time requires timezone")
        if max_age < timedelta(0):
            raise ValueError("Negative age limit")
        last = self.bars[-1]
        if last.as_of > now:
            raise ValueError("Future data not permitted in historical analysis")
        age = now - last.as_of
        warnings = ["EGX calendar, corporate actions and external prices not independently verified"]
        if age > max_age:
            warnings.append("Latest bar exceeds calendar-age threshold")
        if last.basis == "unknown":
            warnings.append("Adjustment basis unknown; indicators may be distorted by corporate actions")
        if last.kind == "synthetic":
            warnings.append("Synthetic fixture; not an actual market quote")
        if any(b.volume == 0 for b in self.bars):
            warnings.append("Zero-volume session present; liquidity and price availability unverified")
        return {"ticker": last.ticker, "source": last.source, "source_kind": last.kind,
                "adjustment_basis": last.basis, "latest_session": last.session.isoformat(),
                "price_as_of": last.as_of.isoformat(), "evaluated_at": now.isoformat(),
                "bar_count": len(self.bars), "age_seconds": age.total_seconds(),
                "fresh_by_calendar_age_rule": age <= max_age,
                "mode": "RESEARCH_ONLY", "warnings": warnings}

class HistoryProvider(Protocol):
    def load(self, ticker: str) -> DailyHistory: ...

class CsvHistoryProvider:
    def __init__(self, path: Path):
        self.path = path

    def load(self, ticker: str) -> DailyHistory:
        requested = ticker.strip().upper()
        if not requested:
            raise ValueError("Ticker required")
        bars = []
        required = {"ticker", "session", "open", "high", "low", "close", "volume", "as_of", "source", "basis", "kind"}
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            cols = reader.fieldnames or []
            if not required.issubset(cols) or len(set(cols)) != len(cols):
                raise ValueError("Missing or duplicate CSV headers")
            for row in reader:
                try:
                    if row.get(None) or any(row[k] is None for k in required):
                        raise ValueError("Malformed row")
                    if row["ticker"].strip().upper() != requested:
                        continue
                    bars.append(DailyBar(requested, date.fromisoformat(row["session"]),
                        Decimal(row["open"]), Decimal(row["high"]), Decimal(row["low"]),
                        Decimal(row["close"]), int(row["volume"]), datetime.fromisoformat(row["as_of"]),
                        row["source"].strip(), row["basis"].strip(), row["kind"].strip()))
                except (ValueError, TypeError, AttributeError, InvalidOperation) as exc:
                    raise ValueError(f"Invalid history CSV row {reader.line_num}: {exc}") from exc
        return DailyHistory(tuple(bars))
