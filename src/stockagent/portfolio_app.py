"""Loopback-only StockAgent portfolio workbench. No brokerage or network client."""
import argparse
import csv
import html
import io
import secrets
import sqlite3
import tempfile
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .portfolio_store import PortfolioStore, portfolio, review, equity_curve, DEFAULTS
from .history import CsvHistoryProvider
from .storage import HistoryStore
from .dashboard import dashboard_payload, render_dashboard

FIELDS = ("ticker","sector","shares","average_cost","price","as_of","source")
LABELS = ("Ticker","Sector","Shares","Avg. cost","Last price","Quote time (ISO + offset)","Source")
ROOT = Path(__file__).resolve().parents[2]
MAX_BODY = 2_000_000

def esc(x): return html.escape(str(x),quote=True)
def money(x): return f"{x:,.2f}"
def pct(x): return "Unavailable" if x is None else f"{x*100:.2f}%"
def csv_rows(raw):
    reader = csv.DictReader(io.StringIO(raw.lstrip("\ufeff")))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames) or not set(FIELDS).issubset(reader.fieldnames):
        raise ValueError("CSV requires: " + ", ".join(FIELDS))
    rows = []
    for row in reader:
        if None in row or any(row[k] is None for k in FIELDS):
            raise ValueError("Malformed CSV row")
        rows.append({k:row[k].strip() for k in FIELDS})
    if not rows: raise ValueError("CSV is empty")
    return rows

def form_start(action, token):
    return f'<form method="post" action="{action}"><input type="hidden" name="csrf" value="{token}">'
def row_html(row):
    return "<tr>"+"".join(f'<td><input aria-label="{esc(label)}" name="{k}" value="{esc(row.get(k,""))}"></td>' for k,label in zip(FIELDS,LABELS))+'<td><button type="button" class="remove">Remove</button></td></tr>'

def curve_chart(points):
    if len(points) < 2:
        return "<p>Record at least two valid valuations to see the return index.</p>"
    values = [p["index"] for p in points]
    low, high = min(values), max(values)
    span = high-low or 1
    coords = " ".join(f"{20+760*i/(len(values)-1):.2f},{120-100*float((v-low)/span):.2f}" for i,v in enumerate(values))
    return f'<svg class="curve" viewBox="0 0 800 140" role="img" aria-label="Recorded cash-flow-adjusted return index"><path d="M20 120 H780" stroke="#435a68" fill="none"/><polyline points="{coords}" stroke="#70ddcc" stroke-width="3" fill="none" vector-effect="non-scaling-stroke"/></svg><p>Return index range: {low:.2f}–{high:.2f} · equally spaced recorded observations</p>'

def page(state, token, now, tickers, *, demo=False, message="", error=False):
    config = state["settings"]
    p = portfolio(state["rows"],state["cash"]) if state["rows"] or state["cash"] != "0" else None
    r = review(p,config,now) if p else None
    curve = equity_curve(state["snapshots"],config["drawdown_limit"])
    cards = [
        ("Portfolio value",money(p.value)+" EGP" if p else "—"),
        ("Cash",money(p.cash)+" EGP" if p else "—"),
        ("Unrealized price P/L",money(r["unrealized_pnl_egp"])+" EGP" if r else "—"),
        ("Recorded drawdown",pct(curve["drawdown"]))]
    metrics = "".join(f'<article><small>{esc(k)}</small><strong>{esc(v)}</strong></article>' for k,v in cards)
    flags = "".join(f"<li>{esc(v)}</li>" for v in r["flags"]) if r else ""
    sectors = "".join(f'<li>{esc(k)} <b>{pct(v)}</b><meter min="0" max="1" value="{v}"></meter></li>' for k,v in (r["sector_weights"].items() if r else []))
    holdings = "".join(f'<tr><td>{esc(x["ticker"])}</td><td>{money(x["value_egp"])}</td><td>{pct(x["weight"])}</td><td>{money(x["unrealized_pnl_egp"])}</td><td>{esc(x["price_as_of"])}</td><td>{esc(x["source"])}</td><td>{"Age OK" if x["fresh_by_age_rule"] else "Stale / future"}</td></tr>' for x in (r["positions"] if r else []))
    points = "".join(f'<tr><td>{esc(x["at"])}</td><td>{money(x["value"])}</td><td>{money(x["flow"])}</td><td>{x["index"]:.2f}</td><td>{pct(x["drawdown"])}</td></tr>' for x in reversed(curve["points"]))
    header = "".join(f"<th>{esc(x)}</th>" for x in LABELS)
    editable = "".join(row_html(x) for x in state["rows"]) + row_html({})
    limits = "".join(f'<label>{esc(label)} (%)<input required type="number" step="0.01" min="0.01" max="100" name="{k}" value="{esc(config[k])}"></label>' for k,label in zip(DEFAULTS,("Stock cap","Sector cap","Equity stress decline","Drawdown threshold")))
    stamp = now.isoformat(timespec="seconds")
    edit = "" if demo else f'''
    <section><h2>Manage holdings</h2><p>Enter consolidated positions and authorized quote timestamps. Save replaces the current portfolio, not its recorded valuation history.</p>
    {form_start("/save",token)}<label>Available cash (EGP)<input name="cash" required value="{esc(state["cash"])}"></label><div class="scroll"><table><thead><tr>{header}<th></th></tr></thead><tbody id="editrows">{editable}</tbody></table></div><button type="button" id="add">Add holding</button> <button>Save holdings</button></form>
    <details><summary>Import holdings CSV</summary>{form_start("/import",token)}<label>Cash (EGP)<input name="cash" required value="{esc(state["cash"])}"></label><label>CSV file<input type="file" accept=".csv,text/csv" data-target="holdcsv"></label><label>CSV content<textarea id="holdcsv" name="csv" required placeholder="{','.join(FIELDS)}"></textarea></label><button>Replace holdings from CSV</button></form></details></section>
    <section><h2>Record valuation</h2><p>Save holdings first. Enter net external deposits (+) or withdrawals (-) since the previous valuation. Opening flow is zero. Record immediately after any external flow; the calculation assumes flows at the end of each interval. Not a full transaction ledger.</p>{form_start("/record",token)}<label>Valuation timestamp (ISO, offset required)<input name="at" required value="{esc(stamp)}"></label><label>Net external flow (EGP)<input name="flow" required value="0"></label><button>Record saved valuation</button></form></section>
    <section><h2>Risk settings</h2>{form_start("/settings",token)}<div class="formgrid">{limits}</div><button>Save risk settings</button></form><p>Thresholds are monitoring settings, not guaranteed loss limits.</p></section>
    <section><h2>Historical prices</h2><p>Import authorized daily OHLCV CSV for one ticker; no live quote or automatic portfolio price update. Required headers: ticker,session,open,high,low,close,volume,as_of,source,basis,kind.</p>{form_start("/history",token)}<label>Ticker<input name="ticker" required></label><label>CSV file<input type="file" accept=".csv,text/csv" data-target="historycsv"></label><label>CSV content<textarea id="historycsv" name="csv" required></textarea></label><button>Import history</button></form></section>'''
    history = f'<p>Stored tickers: {esc(", ".join(tickers) or "None")}</p>' + ('<a href="/research">Open technical research dashboard</a>' if tickers else '')
    msg = f'<p role="status" class="{"warning" if error else "success"}">{esc(message)}</p>' if message else ""
    stress = money(r["stress_loss_egp"])+" EGP" if r else "—"
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>StockAgent | Portfolio</title><style>{CSS}</style></head><body><header><div><h1>StockAgent <small>v0.4.0</small></h1><p>EGX portfolio intelligence · local research</p></div><nav><a href="/">My portfolio</a><a href="/demo">Fictional demo</a></nav></header><main><div class="mode">{"FICTIONAL DEMO — NOT MARKET DATA" if demo else "PRIVATE · MANUAL DATA · NOT LIVE"}</div>{msg}<div class="metrics">{metrics}</div><div class="grid"><section><h2>Risk review</h2><p>✓ No trading or order execution. Quotes are not independently verified.</p><h3>{esc(curve["level"])}</h3><p>Maximum recorded drawdown: {pct(curve["maximum"])} · configured threshold: {esc(config["drawdown_limit"])}%</p><p>Hypothetical equity stress loss: {stress}</p><ul>{flags or "<li>No current allocation or age flags (or no portfolio saved).</li>"}</ul><p>Calendar-age rule: 3 days, not EGX-session-aware. Drawdown is available only from manually recorded valuations; it is not a guarantee or full historical loss measure.</p></section><section><h2>Sector exposure</h2><ul class="sectors">{sectors or "<li>No holdings saved.</li>"}</ul></section></div><section><h2>Holdings overview</h2><p>Unrealized price-only P/L excludes dividends and fees. Weights include cash in the denominator.</p><div class="scroll"><table><thead><tr><th>Ticker</th><th>Value (EGP)</th><th>Weight</th><th>P/L (EGP)</th><th>Quote time</th><th>Source</th><th>Age</th></tr></thead><tbody>{holdings}</tbody></table></div></section><section><h2>Valuation history</h2>{curve_chart(curve["points"])}<div class="scroll"><table><thead><tr><th>Time</th><th>Equity (EGP)</th><th>External flow</th><th>Return index</th><th>Drawdown</th></tr></thead><tbody>{points}</tbody></table></div></section>{edit}<section><h2>Research library</h2>{history}</section></main><script>{JS}</script></body></html>'''

CSS = """
:root{color-scheme:dark;font:15px system-ui;background:#101820;color:#edf4f7}*{box-sizing:border-box}body{margin:0}header,main{max-width:1250px;margin:auto;padding:20px}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #304351;gap:12px;flex-wrap:wrap}h1,h2,h3,p{margin:0 0 10px}h1{font-size:25px}h2{font-size:19px}h3{color:#f0c078}p,small{color:#adc0ca}nav{display:flex;gap:15px}a{color:#70ddcc}section,article{background:#182631;border:1px solid #304351;border-radius:9px;padding:17px;margin-bottom:12px}.metrics,.grid,.formgrid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(215px,1fr))}article strong{display:block;font-size:23px;overflow-wrap:anywhere}.mode,.warning,.success{padding:12px;background:#26392e;border-radius:6px;margin-bottom:14px}.warning{background:#4c3323;color:#ffe0bc}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;margin:8px 0}th,td{text-align:left;padding:9px;border-bottom:1px solid #304351;white-space:nowrap}th{color:#b7c8d1;font-size:13px}input,textarea,button{font:inherit;background:#111d26;color:#edf4f7;border:1px solid #435a68;border-radius:5px;padding:8px}input{width:100%;min-width:100px}td input{min-width:110px}td:nth-child(6) input{min-width:245px}textarea{width:100%;min-height:90px}label{display:block;margin:8px 0;color:#bfd1da}label input{display:block;max-width:440px}button{cursor:pointer;background:#234b48;border-color:#397b72;font-weight:600}button.remove{background:#30252a}summary{cursor:pointer;margin:12px 0}meter{width:100%;display:block}.curve{width:100%;max-height:220px;display:block}.sectors{list-style:none;padding:0}.sectors li{margin:12px 0}.sectors b{float:right}ul{padding-left:20px}"""
JS = """
const edit=document.getElementById('editrows');
if(edit){const blank=edit.lastElementChild.cloneNode(true);document.getElementById('add').onclick=()=>edit.append(blank.cloneNode(true));edit.addEventListener('click',e=>{if(e.target.classList.contains('remove'))e.target.closest('tr').remove()})}
document.querySelectorAll('input[data-target]').forEach(i=>i.addEventListener('change',async()=>{if(i.files[0]){if(i.files[0].size>1000000){alert('CSV exceeds 1 MB');return}document.getElementById(i.dataset.target).value=await i.files[0].text()}}));
"""

class App(HTTPServer):
    def __init__(self, root, port=0):
        self.root=Path(root); self.store=PortfolioStore(self.root/"private/portfolio.json")
        self.history=HistoryStore(self.root/"private/portfolio-history.sqlite")
        self.token=secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1",port), Handler)
    @property
    def origin(self): return f"http://127.0.0.1:{self.server_port}"

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def valid_host(self): return self.headers.get("Host")==self.server.origin.removeprefix("http://")
    def send_html(self, body, status=200):
        data=body.encode("utf-8")
        self.send_response(status)
        for k,v in {"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'","Content-Length":str(len(data))}.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(data)
    def show(self, message="", error=False):
        self.send_html(page(self.server.store.load(),self.server.token,datetime.now(timezone.utc),self.server.history.tickers(),message=message,error=error),400 if error else 200)
    def do_GET(self):
        if not self.valid_host(): return self.send_html("Invalid host",403)
        path=urlsplit(self.path).path
        if path=="/":
            status=parse_qs(urlsplit(self.path).query).get("saved",[""])[0]
            return self.show({"holdings":"Holdings saved.","settings":"Risk settings saved.","valuation":"Valuation recorded.","history":"Historical data imported."}.get(status,""))
        if path=="/demo":
            rows=csv_rows((ROOT/"examples/synthetic_portfolio.csv").read_text(encoding="utf-8"))
            state={"rows":rows,"cash":"400","settings":DEFAULTS,"snapshots":[]}
            return self.send_html(page(state,self.server.token,datetime.fromisoformat("2026-12-30T14:30:00+02:00"),[],demo=True))
        if path=="/research":
            try: return self.send_html(render_dashboard(dashboard_payload(self.server.history,datetime.now(timezone.utc))))
            except ValueError: return self.show("No usable historical data",True)
        return self.send_html("Not found",404)
    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin")!=self.server.origin:
            return self.send_html("Forbidden origin",403)
        if self.headers.get_content_type()!="application/x-www-form-urlencoded":
            return self.send_html("Unsupported content type",415)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=MAX_BODY: return self.send_html("Invalid request length",413)
            form=parse_qs(self.rfile.read(size).decode("utf-8"),keep_blank_values=True,max_num_fields=10000)
            if not secrets.compare_digest(form.get("csrf",[""])[0],self.server.token):
                return self.send_html("Forbidden token",403)
            def one(k): return form[k][0]
            now=datetime.now(timezone.utc); path=urlsplit(self.path).path
            if path=="/save":
                columns=[form.get(k,[]) for k in FIELDS]
                if len({len(c) for c in columns})!=1: raise ValueError("Invalid holding rows")
                rows=[dict(zip(FIELDS,x)) for x in zip(*columns) if any(v.strip() for v in x)]
                self.server.store.save(rows,one("cash"),now)
            elif path=="/import": self.server.store.save(csv_rows(one("csv")),one("cash"),now)
            elif path=="/settings": self.server.store.configure({k:one(k) for k in DEFAULTS})
            elif path=="/record": self.server.store.record(one("at"),one("flow"),now)
            elif path=="/history":
                with tempfile.TemporaryDirectory(dir=self.server.root/"private") as folder:
                    f=Path(folder)/"history.csv"; f.write_text(one("csv"),encoding="utf-8")
                    history=CsvHistoryProvider(f).load(one("ticker"))
                    if history.bars[0].kind=="synthetic": raise ValueError("Use real authorized history in personal mode, not synthetic fixtures")
                    self.server.history.import_history(history,now)
            else: return self.send_html("Not found",404)
            status={"/save":"holdings","/import":"holdings","/settings":"settings","/record":"valuation","/history":"history"}[path]
            self.send_response(303); self.send_header("Location","/?saved="+status); self.end_headers()
        except (ValueError, KeyError, ArithmeticError, OSError, RuntimeError, sqlite3.Error) as exc:
            self.show("Unable to save: "+str(exc),True)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--root",type=Path,default=ROOT); parser.add_argument("--port",type=int,default=0); parser.add_argument("--no-browser",action="store_true"); args=parser.parse_args()
    with App(args.root,args.port) as server:
        print("StockAgent:",server.origin,flush=True)
        print("Keep this window open. Press Ctrl+C to stop.",flush=True)
        if not args.no_browser: webbrowser.open(server.origin)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
if __name__=="__main__": main()
