import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .providers import CsvPortfolioProvider
from .risk import audit

def main():
    parser = argparse.ArgumentParser(description="Read-only portfolio snapshot audit")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--cash", required=True, help="Uninvested EGP cash")
    parser.add_argument("--as-of", help="Optional ISO 8601 timestamp (for reproducible tests)")
    args = parser.parse_args()
    try:
        now = datetime.fromisoformat(args.as_of) if args.as_of else datetime.now(timezone.utc)
        report = audit(CsvPortfolioProvider(args.csv, Decimal(args.cash)).load(), now)
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    print(json.dumps(report, default=str, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
