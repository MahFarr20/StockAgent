"""Generate a self-contained private HTML research report; no server or external assets."""
import argparse
from datetime import datetime, timezone
from decimal import InvalidOperation
import json
from pathlib import Path
import sqlite3
from .history_cli import research_report
from .indicators import ema, rsi, macd
from .storage import HistoryStore

def dashboard_payload(store: HistoryStore, now: datetime) -> dict:
    stocks = []
    for ticker in store.tickers():
        history=store.load(ticker)
        report=research_report(history,now)
        prices=[b.close for b in history.bars]
        series={f"EMA {p}":ema(prices,p) for p in (20,50,200)}
        series["RSI 14"]=rsi(prices)
        series.update({f"MACD {k}":v for k,v in macd(prices).items()})
        stocks.append({"report":report, "candles":[
            {"session":b.session.isoformat(),"open":b.open,"high":b.high,"low":b.low,
             "close":b.close,"volume":b.volume} for b in history.bars], "series":series})
    if not stocks:
        raise ValueError("No saved histories. Import a CSV first.")
    return {"stocks": stocks, "generated_at":now.isoformat()}

def render_dashboard(payload: dict) -> str:
    # Prevent CSV-controlled strings from closing the script element or becoming markup.
    serialized=json.dumps(payload,default=str,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return PAGE.replace("__DATA__",serialized,1)

def main():
    p=argparse.ArgumentParser(description="Build offline StockAgent research dashboard")
    p.add_argument("--db",type=Path,default=Path("private/stockagent.sqlite"))
    p.add_argument("--output",type=Path,default=Path("reports/stockagent.html"))
    p.add_argument("--as-of",help="ISO timestamp for reproducible research snapshot")
    a=p.parse_args()
    try:
        now=datetime.fromisoformat(a.as_of) if a.as_of else datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("Evaluation timestamp requires timezone")
        report=render_dashboard(dashboard_payload(HistoryStore(a.db),now))
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(report,encoding="utf-8")
    except (OSError,ValueError,InvalidOperation,sqlite3.Error) as exc:
        p.exit(2,f"Dashboard error: {exc}\n")
    print(f"Offline dashboard written to {a.output}. Contains private imported data; do not upload or share.")

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:;">
<title>StockAgent | Daily Research</title>
<style>
:root{color-scheme:dark;--bg:#101820;--card:#17242e;--border:#31424c;--txt:#eff4f7;--muted:#a6b8c3;--accent:#55d0bb}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.5 system-ui,sans-serif}
header,main{max-width:1240px;margin:auto;padding:20px 24px}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border)}
h1,h2,h3,p{margin:0}h1{font-size:22px}h2{font-size:22px}h3{font-size:16px}small,.muted{color:var(--muted)}label{font-size:13px;color:var(--muted);display:block}select{background:#22323e;color:var(--txt);border:1px solid var(--border);border-radius:6px;padding:9px;min-width:130px;font:inherit}
.tag{color:#b9f4e9;border:1px solid #35675f;border-radius:6px;padding:6px 10px;font-weight:600;font-size:12px}
.toolbar{display:flex;align-items:end;gap:14px;flex-wrap:wrap;margin-bottom:18px}.toolbar .title{flex:1;min-width:160px}
.warning{border-left:3px solid #e5b45a;background:#30291e;padding:10px 14px;margin:12px 0;color:#f7e0af}.warning ul{margin:4px 0;padding-left:20px}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0}.card,.panel{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:16px}.kpi{font-size:25px;font-weight:650;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.layout{display:grid;grid-template-columns:minmax(0,2fr) minmax(250px,1fr);gap:14px}.panel{min-width:0;margin-bottom:14px}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}.legend{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;color:var(--muted)}.legend span:before{content:"";display:inline-block;width:8px;height:8px;margin-right:4px;border-radius:50%;background:var(--dot)}
canvas{display:block;width:100%;height:270px;margin-top:12px}#rsi{height:130px}#macd{height:145px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{padding:9px 4px;border-bottom:1px solid var(--border);text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}th{color:var(--muted);font-size:12px}td:first-child{color:var(--muted)}.meta{display:grid;gap:8px;margin-top:12px;overflow-wrap:anywhere}.meta dt{color:var(--muted);font-size:12px}.meta dd{margin:0}footer{padding:12px 0;color:var(--muted);font-size:12px}
@media(max-width:760px){header,main{padding:16px}.layout{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi{font-size:20px}}
</style></head><body>
<header><div><h1>StockAgent</h1><small>Egyptian market research</small></div><span class="tag">OFFLINE · RESEARCH ONLY</span></header>
<main>
<div class="toolbar"><div class="title"><h2 id="symbol">Daily research</h2><small id="source"></small></div><div><label for="ticker">Ticker</label><select id="ticker"></select></div><div><label for="range">Candle window</label><select id="range"><option value="30">Last 30</option><option value="90" selected>Last 90</option><option value="200">Last 200</option><option value="all">All</option></select></div></div>
<div id="warnings" class="warning" role="status"></div>
<section class="kpis"><div class="card"><small>Closing price (EGP)</small><div class="kpi" id="close"></div></div><div class="card"><small>RSI 14</small><div class="kpi" id="rsiKpi"></div></div><div class="card"><small>Session volume</small><div class="kpi" id="vol"></div></div><div class="card"><small>Stored candles</small><div class="kpi" id="bars"></div></div></section>
<div class="layout"><div>
<section class="panel"><div class="panel-head"><h3>Daily closing price & moving averages</h3><div class="legend"><span style="--dot:#55d0bb">Close</span><span style="--dot:#f4ba68">EMA 20</span><span style="--dot:#8aa9ff">EMA 50</span><span style="--dot:#d7a6ee">EMA 200</span></div></div><canvas id="price" aria-label="Historical closing price and exponential moving averages" role="img"></canvas><small id="dates"></small></section>
<section class="panel"><h3>RSI 14</h3><canvas id="rsi" aria-label="Daily relative strength index" role="img"></canvas></section>
<section class="panel"><div class="panel-head"><h3>MACD 12/26/9</h3><div class="legend"><span style="--dot:#55d0bb">MACD</span><span style="--dot:#f4ba68">Signal</span><span style="--dot:#8aa9ff">Histogram line</span></div></div><canvas id="macd" aria-label="MACD, signal and histogram" role="img"></canvas></section>
</div><aside>
<section class="panel"><h3>Latest indicator values</h3><div class="table-wrap"><table><thead><tr><th>Indicator</th><th>Value</th></tr></thead><tbody id="indicators"></tbody></table></div></section>
<section class="panel"><h3>Data provenance</h3><dl class="meta" id="meta"></dl></section>
</aside></div>
<section class="panel"><h3>Recent daily bars</h3><div class="table-wrap"><table><thead><tr><th>Session</th><th>Open</th><th>High</th><th>Low</th><th>Close</th><th>Volume</th></tr></thead><tbody id="candles"></tbody></table></div></section>
<footer>Historical research only. No trade signals or execution. Exchange sessions, corporate actions and indicator reference comparisons are not verified. This local report contains imported data; do not publish it.</footer>
</main><script type="application/json" id="data">__DATA__</script>
<script>
"use strict";
const data=JSON.parse(document.getElementById("data").textContent),$=id=>document.getElementById(id);
const picker=$("ticker"),range=$("range");
for(const [i,stock] of data.stocks.entries()){const opt=document.createElement("option");opt.value=String(i);opt.textContent=stock.report.data_quality.ticker;picker.append(opt)}
const fmt=(v,d=2)=>v===null||v===undefined||!Number.isFinite(Number(v))?"—":Number(v).toLocaleString(undefined,{maximumFractionDigits:d});
function text(id,v){$(id).textContent=v}
function row(parent,values){const tr=document.createElement("tr");for(const value of values){const td=document.createElement("td");td.textContent=value;tr.append(td)}parent.append(tr)}
function chart(id,series,dates,domain=null,levels=[]){
 const canvas=$(id),w=Math.max(180,canvas.clientWidth),h=canvas.clientHeight,dpr=window.devicePixelRatio||1;
 canvas.width=w*dpr;canvas.height=h*dpr;const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);
 const left=57,top=12,right=12,bottom=27,plotW=w-left-right,plotH=h-top-bottom;
 function num(v){return v===null||v===undefined?null:Number(v)}
 const nums=series.flatMap(s=>s.values.map(num)).filter(v=>v!==null&&Number.isFinite(v));
 if(!nums.length){ctx.fillStyle="#a6b8c3";ctx.fillText("Insufficient history",left,top+20);return}
 let low=domain?domain[0]:Math.min(...nums),high=domain?domain[1]:Math.max(...nums);
 if(low===high){low-=1;high+=1}else if(!domain){const padding=(high-low)*.08;low-=padding;high+=padding}
 const px=i=>left+(dates.length===1?plotW/2:i*plotW/(dates.length-1)),py=v=>top+(high-v)*plotH/(high-low);
 ctx.font="11px system-ui";ctx.lineWidth=1;
 for(let i=0;i<=4;i++){const v=low+(high-low)*i/4,y=py(v);ctx.strokeStyle="#31424c";ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();ctx.fillStyle="#a6b8c3";ctx.fillText(fmt(v,3),3,y+3)}
 for(const v of levels){if(v<low||v>high)continue;ctx.strokeStyle="#a6b8c3";ctx.setLineDash([4,4]);ctx.beginPath();ctx.moveTo(left,py(v));ctx.lineTo(w-right,py(v));ctx.stroke();ctx.setLineDash([])}
 for(const s of series){ctx.strokeStyle=s.color;ctx.lineWidth=1.6;ctx.beginPath();let active=false;for(const [i,value] of s.values.entries()){const v=num(value);if(v===null||!Number.isFinite(v)){active=false;continue}if(active)ctx.lineTo(px(i),py(v));else{ctx.moveTo(px(i),py(v));active=true}}ctx.stroke();if(dates.length===1&&num(s.values[0])!==null){ctx.fillStyle=s.color;ctx.fillRect(px(0)-2,py(num(s.values[0]))-2,4,4)}}
 ctx.fillStyle="#a6b8c3";ctx.fillText(dates[0],left,h-6);if(dates.length>1){ctx.textAlign="right";ctx.fillText(dates.at(-1),w-right,h-6);ctx.textAlign="left"}
}
function render(){
 const s=data.stocks[Number(picker.value||0)],r=s.report,q=r.data_quality,limit=range.value==="all"?s.candles.length:Number(range.value),start=Math.max(0,s.candles.length-limit),candles=s.candles.slice(start),last=candles.at(-1),dates=candles.map(x=>x.session);
 text("symbol",q.ticker);text("source",q.source_kind==="synthetic"?"Synthetic dataset — not actual market data":q.source);
 text("close",fmt(r.latest_close_egp,4));text("rsiKpi",fmt(r.indicators.rsi_14));text("vol",fmt(last.volume,0));text("bars",q.bar_count);
 const warning=$("warnings");warning.replaceChildren();const strong=document.createElement("strong");strong.textContent=q.source_kind==="synthetic"?"Synthetic data · no actual quote":q.fresh_by_calendar_age_rule?"Historical snapshot, not a live quote":"Stale historical snapshot";warning.append(strong);const ul=document.createElement("ul");for(const note of q.warnings){const li=document.createElement("li");li.textContent=note;ul.append(li)}warning.append(ul);
 const tbody=$("indicators");tbody.replaceChildren();for(const [key,value] of Object.entries(r.indicators))row(tbody,[key.replaceAll("_"," ").toUpperCase(),fmt(value,5)]);
 const meta=$("meta");meta.replaceChildren();for(const [k,v] of [["Source",q.source],["Declared source kind",q.source_kind],["Adjustment basis",q.adjustment_basis],["Price timestamp",q.price_as_of],["Generated",q.evaluated_at],["Age test at generation",q.fresh_by_calendar_age_rule?"Within 3 calendar days":"Outside 3 calendar days"]]){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k;dd.textContent=v;meta.append(dt,dd)}
 const body=$("candles");body.replaceChildren();for(const b of candles.slice(-10).reverse())row(body,[b.session,...["open","high","low","close"].map(k=>fmt(b[k],4)),fmt(b.volume,0)]);
 const make=(name,color)=>({values:s.series[name].slice(start),color});
 chart("price",[{values:candles.map(x=>x.close),color:"#55d0bb"},make("EMA 20","#f4ba68"),make("EMA 50","#8aa9ff"),make("EMA 200","#d7a6ee")],dates);
 chart("rsi",[make("RSI 14","#d7a6ee")],dates,[0,100],[30,70]);
 chart("macd",[make("MACD line","#55d0bb"),make("MACD signal","#f4ba68"),make("MACD histogram","#8aa9ff")],dates,null,[0]);
 text("dates",dates.length+" reported sessions · indicator warm-up uses all imported history");
}
picker.addEventListener("change",render);range.addEventListener("change",render);window.addEventListener("resize",render);render();
</script></body></html>"""
if __name__=="__main__":
    main()
