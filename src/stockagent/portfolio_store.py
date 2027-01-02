"""Private, local portfolio state and explicitly recorded valuations."""
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .models import Portfolio, Position
from .risk import audit

D = Decimal
DEFAULTS = {"stock_limit": "10", "sector_limit": "25", "stress": "10", "drawdown_limit": "5"}

def decimal(value):
    try:
        d = D(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid numeric input") from None
    if not d.is_finite() or abs(d) > D("100000000000000"):
        raise ValueError("Number is nonfinite or exceeds supported range")
    return d

def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must include an offset, e.g. +02:00")
    return dt

def portfolio(rows, cash):
    positions = []
    for row in rows:
        ticker, sector, source = (row[k].strip() for k in ("ticker", "sector", "source"))
        if any(len(x) > 150 for x in (ticker, sector, source)):
            raise ValueError("Ticker, sector and source must be at most 150 characters")
        positions.append(Position(ticker.upper(), sector, int(row["shares"]),
                                  decimal(row["average_cost"]), decimal(row["price"]),
                                  timestamp(row["as_of"]), source))
    return Portfolio(tuple(positions), decimal(cash))

def settings(raw):
    result = {}
    for key in DEFAULTS:
        value = decimal(raw[key])
        if not D(0) < value <= D(100):
            raise ValueError("Risk percentages must be greater than 0 and at most 100")
        result[key] = str(value)
    return result

def review(p, config, now):
    return audit(p, now, **{k: D(config[k])/100 for k in ("stock_limit","sector_limit","stress")})

def equity_curve(snapshots, limit):
    """Chain interval returns assuming external cash flow at each interval end.
    This is an approximation if capital moved earlier in an interval.
    """
    index = peak = D(100)
    maximum = D(0)
    previous = None
    points = []
    for s in snapshots:
        value, flow = decimal(s["value"]), decimal(s["flow"])
        if value <= 0 or (previous is None and flow != 0):
            raise ValueError("Positive valuations and zero opening flow required")
        if previous is not None:
            if value - flow <= 0:
                raise ValueError("Valuation less end-period flow must be positive")
            index *= (value-flow)/previous
            peak = max(peak,index)
        dd = (peak-index)/peak
        maximum = max(maximum, dd)
        points.append({"at":s["at"],"value":value,"flow":flow,"index":index,"drawdown":dd})
        previous = value
    if len(points) < 2:
        return {"points":points,"drawdown":None,"maximum":None,"level":"NOT ENOUGH HISTORY"}
    dd = points[-1]["drawdown"]
    ratio = dd / (D(limit)/100)
    level = ("LIMIT REACHED" if ratio >= 1 else "CRITICAL" if ratio >= D(".8")
             else "HIGH" if ratio >= D(".6") else "WATCH" if ratio >= D(".4") else "BELOW THRESHOLD")
    return {"points":points,"drawdown":dd,"maximum":maximum,"level":level}

class PortfolioStore:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return {"rows":[],"cash":"0","settings":dict(DEFAULTS),"snapshots":[]}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        name = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             suffix=".tmp", delete=False) as f:
                name = f.name
                json.dump(state,f,ensure_ascii=False,indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name,self.path)
        finally:
            if name and os.path.exists(name):
                os.unlink(name)

    def save(self, rows, cash, now):
        p = portfolio(rows,cash)
        if any(pos.as_of > now for pos in p.positions):
            raise ValueError("Future quote timestamps are not accepted")
        if any(pos.source.casefold() == "synthetic" or pos.ticker.startswith("DEMO-") for pos in p.positions):
            raise ValueError("Fictional demo holdings cannot be saved in the personal portfolio")
        state = self.load()
        state.update(rows=rows,cash=str(p.cash))
        self.write(state)

    def configure(self, raw):
        state = self.load()
        state["settings"] = settings(raw)
        self.write(state)

    def record(self, at, flow, now):
        state = self.load()
        p = portfolio(state["rows"],state["cash"])
        dt, flow = timestamp(at), decimal(flow)
        if dt > now:
            raise ValueError("Valuation timestamp cannot be in the future")
        if any(not timedelta(0) <= dt-pos.as_of <= timedelta(days=3) for pos in p.positions):
            raise ValueError("Every quote must be at or before valuation and at most 3 calendar days old")
        snaps = state["snapshots"]
        if snaps and dt <= timestamp(snaps[-1]["at"]):
            raise ValueError("Valuation must be strictly later than the last recorded valuation")
        snap = {"at":dt.isoformat(),"value":str(p.value),"flow":str(flow),
                "cash":state["cash"],"rows":state["rows"]}
        proposed = snaps + [snap]
        equity_curve(proposed,state["settings"]["drawdown_limit"])
        state["snapshots"] = proposed
        self.write(state)
