"""Deterministic close-based indicators; no trading signals."""
from decimal import Decimal as D
from collections.abc import Sequence

def _validate(values: Sequence[D], period: int) -> None:
    if type(period) is not int or period < 1:
        raise ValueError("Period must be a positive integer")
    if any(not v.is_finite() for v in values):
        raise ValueError("Nonfinite indicator input")

def ema(values: Sequence[D], period: int) -> list[D | None]:
    """SMA seed on period-th close, then alpha=2/(period+1)."""
    _validate(values, period)
    result = [None] * len(values)
    if len(values) < period:
        return result
    prev = sum(values[:period], D(0)) / D(period)
    result[period - 1] = prev
    alpha = D(2) / D(period + 1)
    for i in range(period, len(values)):
        prev += alpha * (values[i] - prev)
        result[i] = prev
    return result

def rsi(values: Sequence[D], period: int = 14) -> list[D | None]:
    """Wilder smoothing; flat series is defined as neutral (50)."""
    _validate(values, period)
    out = [None] * len(values)
    if len(values) <= period:
        return out
    changes = [b-a for a, b in zip(values, values[1:])]
    gains = [max(c, D(0)) for c in changes]
    losses = [max(-c, D(0)) for c in changes]
    gain, loss = sum(gains[:period])/period, sum(losses[:period])/period
    def score(g, l):
        if not l:
            return D(100) if g else D(50)
        return D(100) - D(100)/(1+g/l)
    out[period] = score(gain, loss)
    for i in range(period, len(changes)):
        gain = (gain*(period-1)+gains[i])/period
        loss = (loss*(period-1)+losses[i])/period
        out[i+1] = score(gain, loss)
    return out

def macd(values: Sequence[D], fast=12, slow=26, signal=9) -> dict:
    if not 0 < fast < slow or signal < 1:
        raise ValueError("Require 0 < fast < slow and positive signal")
    fast_values, slow_values = ema(values, fast), ema(values, slow)
    line = [a-b if a is not None and b is not None else None
            for a,b in zip(fast_values, slow_values)]
    valid = [x for x in line if x is not None]
    signal_values = [None]*(len(line)-len(valid)) + ema(valid, signal)
    hist = [a-b if a is not None and b is not None else None
            for a,b in zip(line, signal_values)]
    return {"line": line, "signal": signal_values, "histogram": hist}
