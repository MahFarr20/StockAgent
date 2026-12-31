"""Deterministic snapshot risk review, not trading advice."""
from datetime import datetime, timedelta
from decimal import Decimal
from .models import Portfolio

D = Decimal

def audit(portfolio: Portfolio, now: datetime, *, max_age=timedelta(days=3),
          stock_limit=D("0.10"), sector_limit=D("0.25"), stress=D("0.10")) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Audit time must include timezone")
    if max_age < timedelta(0):
        raise ValueError("Negative maximum age")
    if any(not v.is_finite() or not D(0) <= v <= D(1) for v in (stock_limit, sector_limit, stress)):
        raise ValueError("Limits and stress must be fractions between zero and one")
    total = portfolio.value
    sectors, flags, positions = {}, [], []
    for p in portfolio.positions:
        weight = p.value / total
        age = now - p.as_of
        fresh = timedelta(0) <= age <= max_age
        if not fresh:
            flags.append(f"{p.ticker}: stale or future price timestamp")
        if weight > stock_limit:
            flags.append(f"{p.ticker}: exceeds position allocation threshold")
        sectors[p.sector] = sectors.get(p.sector, D(0)) + p.value
        positions.append({"ticker": p.ticker, "value_egp": p.value,
                          "weight": weight, "unrealized_pnl_egp": p.value - p.cost,
                          "price_as_of": p.as_of.isoformat(), "source": p.source,
                          "fresh_by_age_rule": fresh})
    sector_weights = {sector: amount / total for sector, amount in sectors.items()}
    for sector, weight in sector_weights.items():
        if weight > sector_limit:
            flags.append(f"{sector}: exceeds sector allocation threshold")
    stress_loss = (total - portfolio.cash) * stress
    return {"as_of": now.isoformat(), "portfolio_value_egp": total,
            "cash_egp": portfolio.cash, "positions": positions,
            "sector_weights": sector_weights,
            "unrealized_pnl_egp": sum((p.value - p.cost for p in portfolio.positions), D(0)),
            "stress_decline_fraction": stress, "stress_loss_egp": stress_loss,
            "stress_loss_fraction": stress_loss / total,
            "drawdown": None, "drawdown_status": "Requires cash-flow-adjusted equity history",
            "flags": flags, "status": "REVIEW_REQUIRED" if flags else "SNAPSHOT_ONLY",
            "limitations": ["No trade proposals or execution", "Unrealized P/L excludes fees and dividends",
                            "Stress scenario is hypothetical, not a maximum loss",
                            "Age check is calendar-based, not EGX session-aware",
                            "No independent price verification"]}
