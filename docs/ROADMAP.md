# Development milestones

The versioned [requirements baseline](REQUIREMENTS.md) and [progress matrix](PROGRESS.md) are authoritative for acceptance.

| Milestone | Scope | Acceptance |
|---|---|---|
| M0 | Repository foundation, privacy, local CSV ingestion | Unit tests and reproducible offline demo |
| M1 | Portfolio reconciliation and data-source evaluation | Reconcile authorized holdings and quote timestamps; document licensing and freshness |
| M2 | Daily OHLCV provider and technical indicators | Verify corporate actions, missing sessions, EMA/RSI/MACD against reference data |
| M3 | Fundamentals and valuations | Sector-specific metrics backed by filing dates and sources |
| M4 | Macro, news and capital flow intelligence | Separate observed data from inference |
| M5 | Portfolio equity history, risk gates and alerts | Cash-flow-adjusted drawdown; stress and liquidity checks |
| M6 | Explainable AI proposals and decision log | Human review, missing-data refusal, citation and freshness gates |
| M7 | Backtest and paper validation | Out-of-sample tests, costs, slippage, suspensions |
| M8 | Personal dashboard and monitoring | Reviewable, secure scheduled alerts; no automated execution |
| M9 | Commercial readiness | Explicit licensing, regulatory, privacy and security review |

Data-provider access is a separate engineering gate. No unofficial brokerage API, credential sharing, or data redistribution assumed. Commercial use requires explicit licensing and review of applicable regulations.

Proposed workflow: small feature branches, one issue per milestone, explicit acceptance tests, pull request review, and tagged releases. Prefer simple Python modules over complex agent orchestration until the data and risk layers are validated.
