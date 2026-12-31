"""Local SQLite daily history store; no network or brokerage access."""
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
import sqlite3
from .history import DailyBar, DailyHistory

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_bars (
    ticker TEXT NOT NULL, session TEXT NOT NULL,
    open_price TEXT NOT NULL, high_price TEXT NOT NULL, low_price TEXT NOT NULL,
    close_price TEXT NOT NULL, volume TEXT NOT NULL,
    as_of TEXT NOT NULL, source TEXT NOT NULL, basis TEXT NOT NULL, kind TEXT NOT NULL,
    PRIMARY KEY (ticker, session)
);
CREATE TABLE IF NOT EXISTS import_runs (
    id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, evaluated_at TEXT NOT NULL,
    source TEXT, basis TEXT, kind TEXT, status TEXT NOT NULL,
    inserted INTEGER NOT NULL, updated INTEGER NOT NULL, unchanged INTEGER NOT NULL,
    error TEXT
);
"""

def _row(b: DailyBar) -> tuple[str, ...]:
    return (b.ticker, b.session.isoformat(), str(b.open), str(b.high),
            str(b.low), str(b.close), str(b.volume), b.as_of.isoformat(),
            b.source, b.basis, b.kind)

def _bar(row) -> DailyBar:
    ticker, session, o, h, l, c, v, stamp, source, basis, kind = row
    return DailyBar(ticker, date.fromisoformat(session), Decimal(o), Decimal(h),
                    Decimal(l), Decimal(c), int(v), datetime.fromisoformat(stamp),
                    source, basis, kind)

class HistoryStore:
    """One declared provenance/basis per ticker. Corrections require newer timestamps."""
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript(SCHEMA)

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    @staticmethod
    def _existing(db, ticker):
        return tuple(_bar(row) for row in db.execute(
            "SELECT * FROM daily_bars WHERE ticker=? ORDER BY session", (ticker,)))

    def tickers(self) -> list[str]:
        with closing(self._connect()) as db:
            return [r[0] for r in db.execute("SELECT DISTINCT ticker FROM daily_bars ORDER BY ticker")]

    def load(self, ticker: str) -> DailyHistory:
        with closing(self._connect()) as db:
            return DailyHistory(self._existing(db, ticker.strip().upper()))

    def audit_runs(self) -> list[dict]:
        with closing(self._connect()) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("SELECT * FROM import_runs ORDER BY id")]

    @staticmethod
    def _record(db, ticker, now, source, basis, kind, status, counts, error=None):
        db.execute("""INSERT INTO import_runs
            (ticker,evaluated_at,source,basis,kind,status,inserted,updated,unchanged,error)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (ticker,now.isoformat(),source,basis,kind,status,
             counts["inserted"],counts["updated"],counts["unchanged"],error))

    def record_failure(self, ticker: str, now: datetime, error: str) -> None:
        """Log an adapter error before a DailyHistory can be constructed."""
        with closing(self._connect()) as db, db:
            self._record(db, ticker.strip().upper(), now, None, None, None, "FAILED",
                         dict(inserted=0,updated=0,unchanged=0), error)

    def import_history(self, history: DailyHistory, now: datetime) -> dict:
        first = history.bars[0]
        ticker = first.ticker
        counts = dict(inserted=0, updated=0, unchanged=0)
        try:
            history.quality(now)
            if ticker != ticker.strip().upper():
                raise ValueError("Ticker must be normalized")
            with closing(self._connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                existing = {b.session: b for b in self._existing(db, ticker)}
                merged = dict(existing)
                dirty = []
                for b in history.bars:
                    old = existing.get(b.session)
                    if old is None:
                        counts["inserted"] += 1
                    elif b == old:
                        counts["unchanged"] += 1
                        continue
                    else:
                        if (b.source,b.basis,b.kind) != (old.source,old.basis,old.kind):
                            raise ValueError("Conflicting provenance; use separate dataset")
                        if b.as_of <= old.as_of:
                            raise ValueError("Conflicting observation requires a newer price timestamp")
                        counts["updated"] += 1
                    merged[b.session] = b
                    dirty.append(b)
                # Validate the entire merged series before writing any observation.
                DailyHistory(tuple(merged[d] for d in sorted(merged))).quality(now)
                db.executemany("""INSERT INTO daily_bars VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(ticker,session) DO UPDATE SET
                    open_price=excluded.open_price,high_price=excluded.high_price,
                    low_price=excluded.low_price,close_price=excluded.close_price,
                    volume=excluded.volume,as_of=excluded.as_of,source=excluded.source,
                    basis=excluded.basis,kind=excluded.kind""", map(_row,dirty))
                self._record(db,ticker,now,first.source,first.basis,first.kind,"IMPORTED",counts)
            return {"ticker":ticker, **counts, "status":"IMPORTED"}
        except (ValueError, sqlite3.Error) as exc:
            # Transaction was rolled back. Log independently; never report a partial import as success.
            try:
                with closing(self._connect()) as db, db:
                    self._record(db,ticker,now,first.source,first.basis,first.kind,"FAILED",
                                 dict(inserted=0,updated=0,unchanged=0),str(exc))
            except sqlite3.Error as audit_error:
                raise RuntimeError(f"Import failed and audit unavailable: {audit_error}") from exc
            raise
