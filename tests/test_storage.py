import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
from stockagent.history import DailyBar, DailyHistory
from stockagent.storage import HistoryStore
from stockagent.dashboard import dashboard_payload, render_dashboard

NOW=datetime(2026,12,30,14,30,tzinfo=timezone(timedelta(hours=2)))
def bar(day=29, **changes):
    return replace(DailyBar("DEMO",date(2026,12,day),D("10.0001"),D(12),D(9),D(11),
                           100,NOW-timedelta(days=30-day),"fixture","unadjusted","synthetic"),**changes)

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"data.sqlite"
        self.store=HistoryStore(self.path)

    def test_insert_reopen_and_repeat(self):
        hist=DailyHistory((bar(),bar(30)))
        self.assertEqual(self.store.import_history(hist,NOW)["inserted"],2)
        self.assertEqual(HistoryStore(self.path).load("demo"),hist)
        result=self.store.import_history(hist,NOW)
        self.assertEqual((result["inserted"],result["updated"],result["unchanged"]),(0,0,2))
        self.assertEqual(self.store.tickers(),["DEMO"])
        self.assertEqual(len(self.store.audit_runs()),2)

    def test_append_and_backfill(self):
        self.store.import_history(DailyHistory((bar(),)),NOW)
        self.assertEqual(self.store.import_history(DailyHistory((bar(28),)),NOW)["inserted"],1)
        self.assertEqual(self.store.import_history(DailyHistory((bar(30),)),NOW)["inserted"],1)
        self.assertEqual([b.session.day for b in self.store.load("DEMO").bars],[28,29,30])

    def test_newer_correction(self):
        self.store.import_history(DailyHistory((bar(),)),NOW)
        correction=bar(close=D("11.1234"),as_of=bar().as_of+timedelta(minutes=1))
        self.assertEqual(self.store.import_history(DailyHistory((correction,)),NOW)["updated"],1)
        self.assertEqual(self.store.load("DEMO").bars[0],correction)

    def test_conflict_rolls_back_whole_import(self):
        self.store.import_history(DailyHistory((bar(),)),NOW)
        with self.assertRaises(ValueError):
            self.store.import_history(DailyHistory((bar(28),bar(close=D("10.5")))),NOW)
        self.assertEqual(self.store.load("DEMO").bars,(bar(),))
        self.assertEqual(self.store.audit_runs()[-1]["status"],"FAILED")
        self.assertEqual(self.store.audit_runs()[-1]["inserted"],0)

    def test_mixed_provenance_and_future(self):
        self.store.import_history(DailyHistory((bar(),)),NOW)
        for h,now in ((DailyHistory((bar(30,source="other"),)),NOW),
                      (DailyHistory((bar(30),)),NOW-timedelta(seconds=1))):
            with self.assertRaises(ValueError):
                self.store.import_history(h,now)
        self.assertEqual(self.store.load("DEMO").bars,(bar(),))
        self.assertEqual([r["status"] for r in self.store.audit_runs()],["IMPORTED","FAILED","FAILED"])

    def test_failed_adapter_import_log(self):
        self.store.record_failure("demo",NOW,"missing headers")
        self.assertEqual(self.store.audit_runs()[0]["error"],"missing headers")
        self.assertEqual(self.store.tickers(),[])

    def test_dashboard_payload_escapes_input(self):
        sneaky="</script><img src=x onerror=alert(1)>"
        self.store.import_history(DailyHistory((bar(source=sneaky),)),NOW)
        p=dashboard_payload(self.store,NOW)
        self.assertEqual(p["stocks"][0]["report"]["data_quality"]["source"],sneaky)
        self.assertIsNone(p["stocks"][0]["report"]["indicators"]["rsi_14"])
        html=render_dashboard(p)
        self.assertNotIn(sneaky,html)
        self.assertIn("\\u003c/script\\u003e",html)
        self.assertIn("OFFLINE · RESEARCH ONLY",html)

    def test_empty_dashboard(self):
        with self.assertRaises(ValueError):
            dashboard_payload(self.store,NOW)

if __name__=="__main__":
    unittest.main()
