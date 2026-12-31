"""Offline daily market research report."""
import argparse
from datetime import datetime, timezone
from decimal import InvalidOperation
import json
from pathlib import Path
from .history import CsvHistoryProvider, DailyHistory
from .indicators import ema, rsi, macd

def research_report(history: DailyHistory, now: datetime) -> dict:
    quality = history.quality(now)
    closes = [b.close for b in history.bars]
    indicators = {f"ema_{p}": ema(closes,p)[-1] for p in (9,20,50,200)}
    indicators["rsi_14"] = rsi(closes)[-1]
    indicators.update({f"macd_{k}": v[-1] for k,v in macd(closes).items()})
    return {"data_quality": quality, "latest_close_egp": closes[-1],
            "indicators": indicators, "missing_indicators": [k for k,v in indicators.items() if v is None],
            "recommendation": None, "execution_enabled": False,
            "limitations": ["Historical research only; no buy/sell signal",
                            "Indicator seeds may differ from vendors; independent validation pending",
                            "Date gaps and corporate actions require exchange-aware validation"]}

def main():
    p = argparse.ArgumentParser(description="Read-only daily OHLCV technical research")
    p.add_argument("csv", type=Path)
    p.add_argument("--ticker", required=True)
    p.add_argument("--as-of", help="ISO timestamp; defaults to UTC now")
    a = p.parse_args()
    try:
        now = datetime.fromisoformat(a.as_of) if a.as_of else datetime.now(timezone.utc)
        report = research_report(CsvHistoryProvider(a.csv).load(a.ticker), now)
    except (OSError, ValueError, InvalidOperation) as exc:
        p.exit(2, f"Input error: {exc}\n")
    print(json.dumps(report, default=str, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
