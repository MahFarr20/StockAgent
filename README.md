# StockAgent

This is an AI agent for stock analysis.

An Egyptian Exchange research and portfolio monitoring project. Initial release 0.1.0 is an offline, read-only engineering foundation. No brokerage API, trading capability, LLM or live monitoring is implemented.

## Windows quick start

In PowerShell, from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m stockagent.cli examples/synthetic_portfolio.csv --cash 400 --as-of 2026-12-30T14:30:00+02:00
```

The example is fictional. Copy its CSV to a local ignored `private/` directory for real holdings and replace its rows with data you are authorized to use. Use EGP, one consolidated row per ticker, and actual timezone-aware quote timestamps. Pass your actual available investment cash separately. Never commit actual portfolio data, credentials or generated reports, or rely on an example quote as a live price.

## Architecture

CSV adapter -> validated domain models -> deterministic risk audit -> JSON report.
The provider protocol makes it possible to add licensed data access later without rewriting the risk calculations.

## Scope and limitations

Snapshot exposure, unrealized price P/L (not total return), position and sector concentration, simple hypothetical equity stress. Defaults of 10% per position, 25% per sector and 10% stress are unvalidated engineering settings. The age check is calendar-based; it is not a live feed or trading-session freshness guarantee. Drawdown requires a cash-flow-adjusted portfolio history and is explicitly unavailable. No recommendation or order is generated.

See [roadmap](docs/ROADMAP.md) for the staged development plan.
