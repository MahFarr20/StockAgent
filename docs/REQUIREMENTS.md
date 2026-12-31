# StockAgent — System Requirements Specification

**Baseline:** SRS 1.0 | **Status:** Proposed baseline for owner review | **Updated:** 2026-12-31

## 1. Purpose and boundaries

StockAgent is a read-only EGX investment research, opportunity discovery and portfolio-risk decision-support application, personal first and potentially commercial after validation. It supports short-term swing, medium-term and long-term strategies, not automated execution. Recommendations are conditional research proposals requiring human review; no return or drawdown guarantee. Intraday recommendation mode remains disabled in the personal MVP. The user should be able to review material outputs in 30 minutes per day. Private holdings, financial history and configurable user settings must stay outside the public repository.

## 2. Operating modes

- Research: historical and end-of-day data, company financial statements, disclosures and macro data; no claim of live monitoring.
- Assisted: research plus user verification of executable prices and liquidity in the brokerage interface.
- Live: authorized live feed, measured latency, monitored data service, risk checks and notifications; disabled until external entitlements and technical acceptance pass.
- Each data source and output declares its observation time, freshness, availability, basis and limitations. Missing or unverified critical data blocks actionable proposals.

## 3. Requirements and traceability

Status is maintained in [PROGRESS.md](PROGRESS.md). Requirements below define acceptance, not claims of implemented functionality. IDs are stable; revisions require a documented review. Tests use fictional or authorized fixtures only.

| ID | Milestone | Requirement | Acceptance criteria |
|---|---|---|---|
| SYS-001 | M0 | Modular provider, deterministic analytics, risk, presentation and AI boundaries | Provider replacement does not alter calculation interfaces; modules tested independently |
| SYS-002 | M0 | Windows-compatible reproducible build | Clean setup and tests on supported Python versions; CI passes |
| SEC-001 | M0 | Keep real holdings, transaction data, credentials, reports and configuration private | Ignore private files; no secrets in tracked fixtures/logs; review before publishing |
| SEC-002 | M6 | No brokerage order, transfer or automatic trading execution | No execution client; proposed trades only as reviewable text; test denied actions |
| DATA-001 | M1 | Import holdings, quantities, cost basis, quotes, sector, cash and source | Reconcile with brokerage snapshot; duplicate/invalid rows rejected; timestamp recorded |
| DATA-002 | M1 | Decide authorized EGX market-data provider and usage rights | Verify access, exact pricing, permitted storage, commercial/non-display rights, rate limits, coverage, timestamp and delay before integration |
| DATA-003 | M1 | Handle unavailable or stale data transparently | Missing, stale, future and unverifiable observations are flagged; no fabricated values |
| DATA-004 | M2 | Import daily OHLCV with ticker, session date, source, price timestamp and adjustment basis | Reject malformed, duplicate, out-of-order, mixed-basis and future bars; preserve provenance and volume |
| DATA-005 | M2 | Corporate actions and trading calendar | Verify splits, dividends, rights, suspensions and exchange sessions; do not fill missing sessions as zero-price changes; document adjusted vs raw series |
| DATA-006 | M2 | Persist authorized historical data incrementally | Idempotent upserts, unique symbol/session, atomic updates and provenance; audit ingestion failures |
| DATA-007 | M8 | Licensed live feed, exchange status and freshness gate | Measured exchange-to-agent latency, bid/ask size and availability; fail closed on stale/disconnected feed |
| TECH-001 | M2 | Daily EMA 9/20/50/200, RSI 14 and MACD 12/26/9 | Deterministic documented formulas; insufficient history yields unavailable; compare independent references |
| TECH-002 | M2 | ATR, ADX, Bollinger, OBV, relative strength and volume/liquidity metrics | Verify reference outputs, missing volume, flat data and incomplete series |
| TECH-003 | M2 | Multi-timeframe price structure, support/resistance and confirmation | Distinguish historical hypotheses from validated setups; avoid single-indicator proposals |
| FUND-001 | M3 | Parse fiscal-period income statement, balance sheet and cash flow | Source links, filing dates, reporting currency, unit and period; missing data flagged |
| FUND-002 | M3 | Sector-specific profitability, quality, growth, leverage and cash flow | Test sector metric applicability, denominators and nominal vs real growth |
| FUND-003 | M3 | Valuation with bull/base/bear scenarios, dividend and FX exposure | Show method, assumptions, sensitivity and source; use sector-appropriate peer/DCF/asset/dividend methods |
| MACRO-001 | M4 | Monitor EGX30/70/100, breadth, turnover, volatility and regime | Timestamp each metric; test regime classification and unavailable inputs |
| MACRO-002 | M4 | Analyze CBE rates, FX, inflation, Fed, IMF, energy and geopolitical events | Use attributed, time-stamped releases; map scenarios to actual company exposure |
| FLOW-001 | M4 | Egyptian, Arab, foreign, retail and institutional flows | Distinguish actual equity flows from government-debt hot money and inferred activity |
| NEWS-001 | M4 | Arabic/English corporate news and disclosures | Link primary sources, affected tickers, materiality, confirmation status, publication time and competing interpretations |
| PORT-001 | M0 | Calculate EGP market value, cash, stock weights, sector weights and unrealized price P/L | Exact fixture reconciliation; explicitly exclude fees and dividends from price-only P/L |
| PORT-002 | M5 | Track transaction history, deposits, withdrawals, dividends, fees, realized P/L and benchmarks | Cash-flow-adjusted equity curve and real/nominal returns; separate savings; compare suitable indices; reconcile known ledger |
| RISK-001 | M5 | Configurable 5% desired maximum drawdown and 2/3/4/5% escalation | Use cash-flow-adjusted high-water mark; alerts and risk veto by threshold; never promise loss ceiling |
| RISK-002 | M5 | Configurable concentration limits and stress scenarios | Default proposal: 10% stock, 25% sector, 5% speculative sleeve, 2% combined planned risk; flag overages; scenario loss is not maximum loss |
| RISK-003 | M5 | Risk-based position size by horizon | Initial planned risk fractions 0.25/0.35/0.50% short/medium/long; cap by concentration, cash, liquidity and costs; no leverage; tactical reward/risk at least 2:1 after costs |
| RISK-004 | M5 | EGX liquidity and execution constraints | Model spread, average traded value, order-book depth when available, gaps, suspensions, slippage and partial/unexecuted orders |
| STRAT-001 | M6 | Classify short (2–15 sessions), medium (1–6 months), long (6–36+ months) | Separate horizons and review triggers; user-adjustable core/satellite allocation; intraday disabled by default |
| STRAT-002 | M6 | Scan EGX opportunities and rank using fundamentals, valuation, technicals, flows, macro and news | Horizon-dependent weights documented as unvalidated until calibrated; missing data and independent risk veto override score |
| AI-001 | M6 | Generate conditional, explainable investment proposals | Show ticker, price/time, horizon, thesis, conflicting evidence, catalysts, entry condition, invalidation, valuation/targets, size, costs, liquidity, portfolio impact, confidence and review/expiry; citations; no automatic order |
| AI-002 | M6 | Record decision history and prevent unsafe unsupported claims | Persist evidence, calculation version, user decision and outcome; separate evidence confidence from probability; test prompt injection and missing data |
| TEST-001 | M7 | Validate strategies before real capital use | Point-in-time out-of-sample and paper tests including costs, biases, gaps, slippage, corporate actions and unexecuted trades; compare benchmark and drawdown |
| UI-001 | M8 | Personal dashboard, portfolio, watchlist and research views | Clearly show data mode, latest timestamp, warnings, results and editable local configuration; no unnecessary monitoring |
| ALERT-001 | M8 | Material prioritized risk, news, portfolio and opportunity alerts | Deduplicate; source/time and next action; report unavailable or delayed monitoring; no auto-execution; follow Cairo trading calendar |
| OPS-001 | M8 | Daily reports and operational observability | Pre/post-market and weekly review, health log, recovery and safe failure; target <=30 minutes user review per day |
| COMM-001 | M9 | Commercial readiness gate | Review FRA obligations, licensing, privacy/security, multi-user isolation and authorization with qualified professionals before any sale or distribution |

## 4. Provisional decisions

The risk numbers and scoring strategy are hypotheses for engineering validation, not individualized trade instructions or empirically established limits. Suggested starting core/medium/short/cash mix is 40/20/5/35 percent, adjustable after research, and not guaranteed to satisfy drawdown tolerance. The app will not assume user-specific capital, holdings or historic peak from this repository. Thndr integration is blocked for this user pending its stated regulatory approval; EGID non-display/API rights are unverified. No unofficial access, scraping workarounds, or redistribution rights assumed.

## 5. Definition of done

A requirement becomes complete only with implementation, reproducible acceptance evidence, documented limits and code review. Local automated test pass is not remote CI pass. External source claims need dated evidence. Unknown, partial, blocked and failed tests remain explicit. Update progress at each change and link relevant commit or issue. Do not mark placeholders as implemented.
