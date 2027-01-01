# Requirements progress — 2027-01-02

Baseline: [SRS 1.0](REQUIREMENTS.md). Status labels: **DONE** = acceptance demonstrated; **PARTIAL** = code exists but acceptance incomplete; **BLOCKED** = external dependency; **PLANNED** = not implemented. Owner review and independent reference comparison remain pending where applicable.

| Requirement | Status | Evidence / outstanding acceptance |
|---|---|---|
| SYS-001 | PARTIAL | CSV/SQLite providers, independent calculation modules and offline dashboard; full architecture pending |
| SYS-002 | PARTIAL | Python 3.12 local unittest suite: 26/26 passing; one-click Windows launcher added (Windows execution pending); prior GitHub Actions run failed before tests at checkout (remote ref not found); Windows and hosted CI unverified |
| SEC-001 | PARTIAL | .gitignore and fictional fixtures; review before each commit; comprehensive privacy checks pending |
| SEC-002 | PARTIAL | No execution code present; future policy tests pending |
| DATA-001 | PARTIAL | tests/test_snapshot.py verifies CSV and calculations; real brokerage reconciliation pending |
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
| PORT-002 | PLANNED | Not implemented |
| RISK-001 | PLANNED | Drawdown explicitly unavailable |
| RISK-002 | PARTIAL | Snapshot stock/sector flags and hypothetical stress; other controls pending |
| RISK-003 | PLANNED | Not implemented |
| RISK-004 | PLANNED | Not implemented |
| STRAT-001 | PLANNED | Not implemented |
| STRAT-002 | PLANNED | Not implemented |
| AI-001 | PLANNED | Not implemented |
| AI-002 | PLANNED | Not implemented |
| TEST-001 | PLANNED | Not implemented |
| UI-001 | PARTIAL | Offline local HTML research dashboard; selector, chart, table, mode and provenance; tests/test_storage.py and Node DOM smoke. Real-browser visual acceptance, portfolio/watchlist and config editing pending |
| ALERT-001 | PLANNED | Not implemented |
| OPS-001 | PLANNED | Not implemented |
| COMM-001 | PLANNED | Not implemented |

## Current increment: 0.3.1

- Local SQLite persistence, idempotent imports, conflict/rollback and import audit.
- Self-contained historical research dashboard (HTML, no external assets or network calls).
- Technical indicator calculations with null for insufficient history, timestamps and explicit research-only warnings.
- Next: authorized data-source quotation/coverage; portfolio reconciliation; session calendar, corporate actions and incremental persistence.
- Previous hosted CI run: https://github.com/MahFarr20/StockAgent/actions/runs/52883283152 (checkout failed before Python). The next run (https://github.com/MahFarr20/StockAgent/actions/runs/52886284020) also completed with failure; local suite remains passing. Current increment: 26 Python tests and optional Node DOM smoke passed; browser renderer unavailable locally. Remote CI and Windows acceptance unverified.

- v0.3.1: one-click Windows demo launcher; no venv or pip needed. Isolated demo database/report. All 26 tests, demo import (260 rows), dashboard generation and Node DOM smoke passed on Linux with PYTHONPATH and no package install. Actual Windows launcher execution and browser rendering not verified. Requirement statuses unchanged.
