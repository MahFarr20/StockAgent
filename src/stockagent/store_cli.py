"""Import and inspect locally stored authorized historical data."""
import argparse
from datetime import datetime, timezone
from decimal import InvalidOperation
import json
from pathlib import Path
import sqlite3
from .history import CsvHistoryProvider
from .history_cli import research_report
from .storage import HistoryStore

def main():
    p=argparse.ArgumentParser(description="StockAgent local history database")
    p.add_argument("--db",type=Path,default=Path("private/stockagent.sqlite"))
    sub=p.add_subparsers(dest="command",required=True)
    imp=sub.add_parser("import")
    imp.add_argument("csv",type=Path)
    imp.add_argument("--ticker",required=True)
    imp.add_argument("--as-of")
    rep=sub.add_parser("report")
    rep.add_argument("--ticker",required=True)
    rep.add_argument("--as-of")
    sub.add_parser("list")
    sub.add_parser("audit")
    a=p.parse_args()
    try:
        store=HistoryStore(a.db)
        now=datetime.fromisoformat(a.as_of) if getattr(a,"as_of",None) else datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Evaluation timestamp requires timezone")
        if a.command=="import":
            try:
                h=CsvHistoryProvider(a.csv).load(a.ticker)
            except (OSError, ValueError, InvalidOperation) as exc:
                store.record_failure(a.ticker,now,str(exc))
                raise
            result=store.import_history(h,now)
        elif a.command=="report":
            result=research_report(store.load(a.ticker),now)
        elif a.command=="list":
            result=store.tickers()
        else:
            result=store.audit_runs()
    except (OSError, ValueError, InvalidOperation, sqlite3.Error, RuntimeError) as exc:
        p.exit(2,f"Input/storage error: {exc}\n")
    print(json.dumps(result,default=str,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
