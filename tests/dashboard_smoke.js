/* Optional dependency-free DOM/canvas smoke test (Node.js); not a real browser render. */
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync(process.argv[2], "utf8");
const data = html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)[1];
const script = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
class Element {
  constructor() { this.children=[]; this.textContent=""; this.value=""; this.events={}; this.clientWidth=720; this.clientHeight=200; }
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=items}
  addEventListener(event, fn){this.events[event]=fn}
  getContext(){return {scale(){},fillText(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},setLineDash(){},fillRect(){}}}
}
const elements = new Map();
function el(id){if(!elements.has(id)) elements.set(id,new Element());return elements.get(id)}
// Use a second fictional symbol to exercise ticker switching.
const payload=JSON.parse(data);
const second=JSON.parse(JSON.stringify(payload.stocks[0]));
second.report.data_quality.ticker="DEMO-B";
second.report.latest_close_egp="21.50";
payload.stocks.push(second);
el("data").textContent=JSON.stringify(payload);
el("range").value="90";
const document={getElementById:el,createElement:()=>new Element()};
const window={devicePixelRatio:1,addEventListener(){}};
vm.runInNewContext(script,{document,window,console});
assert.equal(el("ticker").children.length,2);
assert.equal(el("symbol").textContent,"DEMO-A");
assert.match(el("dates").textContent,/90 reported sessions/);
assert.equal(el("indicators").children.length,8);
assert.equal(el("candles").children.length,10);
el("range").value="30";el("range").events.change();
assert.match(el("dates").textContent,/30 reported sessions/);
el("range").value="all";el("range").events.change();
assert.match(el("dates").textContent,/260 reported sessions/);
el("ticker").value="1";el("ticker").events.change();
assert.equal(el("symbol").textContent,"DEMO-B");
assert.equal(el("close").textContent,"21.5");
console.log("Dashboard DOM smoke passed (ticker/range selection, report values, table rows). Browser rendering not tested.");
