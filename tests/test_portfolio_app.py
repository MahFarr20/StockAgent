import http.client
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from stockagent.portfolio_store import PortfolioStore, equity_curve
from stockagent.portfolio_app import App, csv_rows

NOW=datetime(2027,1,2,12,tzinfo=timezone.utc)
ROW={"ticker":"TEST","sector":"Industry","shares":"10","average_cost":"8","price":"10","as_of":"2027-01-02T10:00:00+00:00","source":"manual test fixture"}

class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.store=PortfolioStore(Path(self.tmp.name)/"portfolio.json")
    def test_save_reopen_and_record(self):
        self.store.save([ROW],"100",NOW)
        self.store.record("2027-01-02T10:00:00+00:00","0",NOW)
        self.store.save([{**ROW,"price":"9"}],"100",NOW)
        self.store.record("2027-01-02T11:00:00+00:00","0",NOW)
        state=PortfolioStore(self.store.path).load()
        c=equity_curve(state["snapshots"],"5")
        self.assertEqual(len(c["points"]),2)
        self.assertEqual(c["drawdown"],Decimal(".05"))
        self.assertEqual(c["level"],"LIMIT REACHED")
        self.assertEqual(state["snapshots"][0]["rows"][0]["price"],"10")
    def test_flow_adjustment(self):
        c=equity_curve([{"at":"a","value":"1000","flow":"0"},{"at":"b","value":"1500","flow":"500"},{"at":"c","value":"1200","flow":"-300"}],"5")
        self.assertEqual(c["drawdown"],0)
        self.assertEqual(c["points"][-1]["index"],100)
    def test_peak_recovery_and_escalation(self):
        vals=["100","110","105.6","110"]
        c=equity_curve([{"at":str(i),"value":v,"flow":"0"} for i,v in enumerate(vals)],"5")
        self.assertEqual(c["maximum"],Decimal(".04"))
        self.assertEqual(c["drawdown"],0)
        self.assertEqual(equity_curve([{"at":"0","value":"100","flow":"0"}],"5")["drawdown"],None)
    def test_bad_inputs_leave_saved_data(self):
        self.store.save([ROW],"0",NOW)
        for rows in ([ROW,ROW],[{**ROW,"price":"NaN"}],[{**ROW,"as_of":"2028-01-01T10:00:00+00:00"}],[{**ROW,"ticker":"DEMO-A"}]):
            with self.assertRaises(ValueError): self.store.save(rows,"0",NOW)
        self.assertEqual(self.store.load()["rows"],[ROW])
        with self.assertRaises(ValueError): self.store.record("2027-01-02T10:00:00+00:00","1",NOW)
        self.assertEqual(self.store.load()["snapshots"],[])
    def test_stale_future_duplicate_valuation(self):
        self.store.save([ROW],"0",NOW)
        with self.assertRaises(ValueError): self.store.record("2027-01-02T09:00:00+00:00","0",NOW)
        self.store.record("2027-01-02T10:00:00+00:00","0",NOW)
        with self.assertRaises(ValueError): self.store.record("2027-01-02T10:00:00+00:00","0",NOW)
        with self.assertRaises(ValueError): self.store.record("2027-01-06T10:00:00+00:00","0",datetime(2027,1,7,tzinfo=timezone.utc))
    def test_settings_and_csv_validation(self):
        with self.assertRaises(ValueError): csv_rows("ticker,ticker\nABC,X")
        self.store.configure({"stock_limit":"15","sector_limit":"30","stress":"10","drawdown_limit":"4"})
        self.assertEqual(self.store.load()["settings"]["drawdown_limit"],"4")
        with self.assertRaises(ValueError): self.store.configure({"stock_limit":"101","sector_limit":"30","stress":"10","drawdown_limit":"4"})

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.app=App(Path(self.tmp.name)); self.addCleanup(self.app.server_close)
        self.thread=threading.Thread(target=self.app.serve_forever,daemon=True); self.thread.start()
        self.addCleanup(self.thread.join,2); self.addCleanup(self.app.shutdown)
    def req(self, method,path,fields=None,headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.app.server_port,timeout=3)
        try:
            conn.request(method,path,urlencode(fields,doseq=True) if fields is not None else None,headers or {})
            r=conn.getresponse(); return r.status,r.read().decode()
        finally: conn.close()
    def test_history_import_and_research(self):
        headers={"Content-Type":"application/x-www-form-urlencoded","Origin":self.app.origin}
        csv="ticker,session,open,high,low,close,volume,as_of,source,basis,kind\nEXAMPLE,2020-01-01,10,11,9,10,100,2020-01-01T14:30:00+02:00,test fixture,unadjusted,user_supplied"
        args={"csrf":self.app.token,"ticker":"EXAMPLE","csv":csv}
        self.assertEqual(self.req("POST","/history",args,headers)[0],303)
        self.assertEqual(self.app.history.tickers(),["EXAMPLE"])
        status,body=self.req("GET","/research")
        self.assertEqual(status,200); self.assertIn("EXAMPLE",body)
        self.assertEqual(self.req("POST","/history",{**args,"csv":csv.replace("user_supplied","synthetic")},headers)[0],400)
        self.assertEqual(len(self.app.history.load("EXAMPLE").bars),1)
        self.assertEqual(self.app.store.load()["rows"],[])

    def test_ui_demo_and_security(self):
        status,body=self.req("GET","/")
        self.assertEqual(status,200); self.assertIn("NOT LIVE",body)
        self.assertNotIn("DEMO-A",body)
        status,body=self.req("GET","/demo")
        self.assertEqual(status,200); self.assertIn("DEMO-A",body)
        self.assertEqual(self.app.store.load()["rows"],[])
        self.assertEqual(self.req("GET","/",headers={"Host":"evil.test"})[0],403)
        self.assertEqual(self.req("POST","/save",{},{"Content-Type":"application/x-www-form-urlencoded","Origin":"http://evil.test"})[0],403)
        headers={"Content-Type":"application/x-www-form-urlencoded","Origin":self.app.origin}
        self.assertEqual(self.req("POST","/save",{"csrf":"wrong"},headers)[0],403)
        fields={**ROW,"as_of":"2020-01-01T10:00:00+00:00","cash":"100","csrf":self.app.token}
        self.assertEqual(self.req("POST","/save",fields,headers)[0],303)
        self.assertIn("200.00 EGP",self.req("GET","/")[1])
        self.assertEqual(self.req("POST","/save",{**fields,"price":"-1"},headers)[0],400)
        self.assertEqual(self.app.store.load()["rows"][0]["price"],"10")
        self.assertEqual(self.req("GET","/not-found")[0],404)

if __name__=="__main__": unittest.main()
