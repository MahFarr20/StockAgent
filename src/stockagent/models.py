"""Validated domain models. EGP amounts use Decimal, not binary floats."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

@dataclass(frozen=True)
class Position:
    ticker: str
    sector: str
    shares: int
    average_cost: Decimal
    price: Decimal
    as_of: datetime
    source: str

    def __post_init__(self):
        if not self.ticker.strip() or not self.sector.strip() or not self.source.strip():
            raise ValueError("Ticker, sector and source must be present")
        if type(self.shares) is not int or self.shares <= 0:
            raise ValueError("Shares must be a positive integer")
        for value in (self.average_cost, self.price):
            if not value.is_finite() or value <= 0:
                raise ValueError("Prices must be finite and positive")
        if self.as_of.tzinfo is None or self.as_of.utcoffset() is None:
            raise ValueError("Price timestamp requires a timezone")

    @property
    def value(self) -> Decimal:
        return self.price * self.shares

    @property
    def cost(self) -> Decimal:
        return self.average_cost * self.shares

@dataclass(frozen=True)
class Portfolio:
    positions: tuple[Position, ...]
    cash: Decimal

    def __post_init__(self):
        if not self.cash.is_finite() or self.cash < 0:
            raise ValueError("Cash must be finite and non-negative")
        tickers = [p.ticker.upper() for p in self.positions]
        if len(set(tickers)) != len(tickers):
            raise ValueError("Duplicate positions; consolidate before import")
        if self.value <= 0:
            raise ValueError("Portfolio must have positive value")

    @property
    def value(self) -> Decimal:
        return self.cash + sum((p.value for p in self.positions), Decimal(0))
