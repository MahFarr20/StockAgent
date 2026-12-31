import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
from stockagent.history import DailyBar, DailyHistory, CsvHistoryProvider
from stockagent.history_cli import research_report

NOW=datetime(2026,12,30,14,30,tzinfo=timezone(timedelta(hours=2)))
def bar(**changes):
    return replace(DailyBar("DEMO", date(2026,12,30), D(10), D(12), D(9), D(11),
                           100, NOW, "fixture", "unadjusted", "synthetic"), **changes)
def prior():
    return bar(session=date(2026,12,29),as_of=NOW-timedelta(days=1))

class HistoryTests(unittest.TestCase):
    def test_invalid_bar(self):
        for changes in ({"high":D(9)},{"close":D("NaN")},{"volume":-1},
                        {"as_of":NOW.replace(tzinfo=None)},{"basis":"invalid"},
                        {"session":date(2026,12,29)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                bar(**changes)
    def test_invalid_history(self):
        for bars in ((bar(),bar()),(bar(),prior()),(prior(),bar(source="other")),
                     (prior(),bar(basis="unknown")),(prior(),bar(ticker="OTHER")),()):
            with self.subTest(bars=bars), self.assertRaises(ValueError):
                DailyHistory(bars)
    def test_quality(self):
        h=DailyHistory((bar(volume=0,basis="unknown"),))
        q=h.quality(NOW+timedelta(days=4))
        self.assertFalse(q["fresh_by_calendar_age_rule"])
        self.assertEqual(q["mode"],"RESEARCH_ONLY")
        self.assertEqual(len(q["warnings"]),5)
        with self.assertRaises(ValueError):
            h.quality(NOW-timedelta(seconds=1))
    def test_insufficient_data(self):
        r=research_report(DailyHistory((bar(),)),NOW)
        self.assertTrue(all(x is None for x in r["indicators"].values()))
        self.assertIsNone(r["recommendation"])
        self.assertFalse(r["execution_enabled"])
    def test_csv_fixture(self):
        path=Path(__file__).resolve().parents[1]/"examples/synthetic_daily_history.csv"
        h=CsvHistoryProvider(path).load("demo-a")
        r=research_report(h,NOW)
        self.assertGreaterEqual(len(h.bars),200)
        self.assertEqual(r["data_quality"]["source_kind"],"synthetic")
        self.assertFalse(r["missing_indicators"])
        with self.assertRaises(ValueError):
            CsvHistoryProvider(path).load("absent")
    def test_malformed_csv(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"bad.csv"
            p.write_text("ticker,session\nDEMO,2026-12-30")
            with self.assertRaises(ValueError):
                CsvHistoryProvider(p).load("DEMO")

if __name__=="__main__":
    unittest.main()
