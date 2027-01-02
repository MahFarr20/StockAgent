# Requirements progress — 2027-01-02

Baseline: [SRS 1.0](REQUIREMENTS.md). Status labels: **DONE** = acceptance demonstrated; **PARTIAL** = code exists but acceptance incomplete; **BLOCKED** = external dependency; **PLANNED** = not implemented. Owner review and independent reference comparison remain pending where applicable.

| Requirement | Status | Evidence / outstanding acceptance |
|---|---|---|
| SYS-001 | PARTIAL | CSV/SQLite providers, independent calculation modules and offline dashboard; full architecture pending |
| SYS-002 | PARTIAL | Python 3.12 local unittest suite: 26/26 passing; v0.3.1 Windows demo launcher confirmed by owner; v0.4.0 Windows app unverified; prior GitHub Actions run failed before tests at checkout (remote ref not found); new Windows app and hosted CI unverified |
| SEC-001 | PARTIAL | .gitignore and fictional fixtures; review before each commit; comprehensive privacy checks pending |
| SEC-002 | PARTIAL | No execution code present; future policy tests pending |
| DATA-001 | PARTIAL | Manual holdings UI/CSV import and private persistence; tests/test_snapshot.py and tests/test_portfolio_app.py; real brokerage reconciliation pending |
| DATA-002 | BLOCKED | Thndr authorization unavailable; EGID API documentation identified; licensing, cost and approved credentials pending |
| DATA-003 | PARTIAL | Snapshot/price history validations and report warnings; session-aware freshness and full proposal gate pending |
| DATA-004 | DONE | tests/test_history.py: OHLCV validation, duplicate/order/basis/source/future checks, provenance and fixture |
| DATA-005 | PLANNED | Basis is declared, not independently verified; EGX calendar/actions not implemented |
| DATA-006 | DONE | tests/test_storage.py: persistent reopen, idempotent imports, append/backfill, corrections, atomic conflict rollback, provenance and failed-run audit; latest observation only, no point-in-time archive |
| DATA-007 | BLOCKED | Authorized live feed and measured latency not available |
| TECH-001 | PARTIAL | tests/test_indicators.py: deterministic EMA/RSI/MACD, warm-up and numeric fixtures; independent market reference comparison pending |
| TECH-002 | PLANNED | Not implemented |
| TECH-003 | PLANNED | Not implemented |
| FUND-001 | PLANNED | Not implemented |
| FUND-002 | PLANNED | Not implemented |
| FUND-003 | PLANNED | Not implemented |
| MACRO-001 | PLANNED | Not implemented |
| MACRO-002 | PLANNED | Not implemented |
| FLOW-001 | PLANNED | Not implemented |
| NEWS-001 | PLANNED | Not implemented |
| PORT-001 | DONE | tests/test_snapshot.py: exact synthetic value, P/L and exposure checks |
| PORT-002 | PARTIAL | Manually recorded valuations and end-period-flow adjusted return index; full transactions, dividends, fees, realized P/L, benchmarks and broker reconciliation pending |
| RISK-001 | PARTIAL | Configurable drawdown threshold, relative 40/60/80/100% escalation (2/3/4/5% at default), recorded peak and max drawdown tested; approximate end-period-flow method; proposal veto, continuous alerts and full ledger pending |
| RISK-002 | PARTIAL | User-configurable stock/sector flags and hypothetical stress; speculative sleeve and combined planned risk pending |
| RISK-003 | PLANNED | Not implemented |
| RISK-004 | PLANNED | Not implemented |
| STRAT-001 | PLANNED | Not implemented |
| STRAT-002 | PLANNED | Not implemented |
| AI-001 | PLANNED | Not implemented |
| AI-002 | PLANNED | Not implemented |
| TEST-001 | PLANNED | Not implemented |
| UI-001 | PARTIAL | Local portfolio workbench, manual edits/import, configurable risk, recorded valuation chart and historical research view; HTTP integration tests; actual browser/Windows acceptance and watchlist pending |
| ALERT-001 | PLANNED | Not implemented |
| OPS-001 | PLANNED | Not implemented |
| COMM-001 | PLANNED | Not implemented |

## Prior increment: 0.3.1

- Local SQLite persistence, idempotent imports, conflict/rollback and import audit.
- Self-contained historical research dashboard (HTML, no external assets or network calls).
- Technical indicator calculations with null for insufficient history, timestamps and explicit research-only warnings.
- Next: authorized data-source quotation/coverage; portfolio reconciliation; session calendar, corporate actions and incremental persistence.
- Previous hosted CI run: https://github.com/MahFarr20/StockAgent/actions/runs/52883283152 (checkout failed before Python). The next run (https://github.com/MahFarr20/StockAgent/actions/runs/52886284020) also completed with failure; local suite remains passing. Current increment: 26 Python tests and optional Node DOM smoke passed; browser renderer unavailable locally. Remote CI and Windows acceptance unverified.

- v0.3.1: one-click Windows demo launcher; no venv or pip needed. Isolated demo database/report. All 26 tests, demo import (260 rows), dashboard generation and Node DOM smoke passed on Linux with PYTHONPATH and no package install. Actual Windows launcher execution and browser rendering not verified. Requirement statuses unchanged.

## Current increment: 0.4.0

- Private portfolio workbench served on loopback only, with origin/host/token checks, local persistence, separate read-only fictional demo, and no external requests or order APIs.
- Holdings and cash editing/import, concentration and stress settings, explicit valuations with signed external flow and recorded peak drawdown, historical CSV import and technical research.
- 34/34 Python tests pass locally, including HTTP success/failure paths and drawdown/cash-flow calculations. Actual browser test attempted but Chromium binary missing; visual acceptance and v0.4.0 Windows launch remain pending.
- v0.3.1 one-click demo confirmed by user (2027-01-02). Earlier CI failure remains unresolved; no claim of hosted CI pass.
- Next: user acceptance, real portfolio reconciliation, complete transaction ledger, EGX calendar and authorized data integration.
