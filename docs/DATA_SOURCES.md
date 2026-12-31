# Data source decisions

As of 2026-12-31, this project has no verified licensed live market API.

| Candidate | Evidence | Status |
|---|---|---|
| Thndr MCP | https://docs.thndr.app/how-it-works | User encountered waiting-for-FRA-approval screen; docs warn prices may be delayed; not connected |
| EGID | https://egidegypt.com/market-data.html and https://ticker.egidegypt.com/index.html | Real-time level 1/2 and non-display products documented; public docs do not establish authorized API access, price or rights |
| ICE | https://developer.ice.com/fixed-income-data-services/catalog/egyptian-exchange-egx | Enterprise feed documented; quote/access not verified |
| MIST | https://www.mist-net.com/EGX-Information-Products.aspx | XML delayed feed documented; terms/access unverified |
| TradingView | https://www.tradingview.com/data-coverage/ and https://www.tradingview.com/mcp/docs/ | Display subscription not an automated or commercial feed license; restrictions apply |

Manual CSV import is permitted only for material the user is authorized to use. Data must record source, timestamp, scope, basis and known limitations. Synthetic fixtures are not market data. Notify users of stale or missing data. No scraping/bypass or extrapolation of live prices. Before integrating: obtain written rights, sample schema, auth flow, historical coverage, timing, rate limits, storage and redistribution terms; then reconcile to reference values. No API credential goes into Git.
