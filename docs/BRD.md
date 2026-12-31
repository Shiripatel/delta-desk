# Delta Desk: Business Requirements Document

| | |
|---|---|
| Document | Business Requirements Document (BRD) |
| Product | Delta Desk, an agentic research and trading desk for Indian markets |
| Version | 1.1 (implementation alignment; draft) |
| Date | 31 December 2026 |
| Owner | Shirish Patel (product owner) |
| Status | Draft for review; code alignment checked against `f1e0195`. Regulatory section is an existing planning assumption, not independently verified legal guidance; verify applicable broker/regulatory requirements before any live implementation. |
| Related | [ARCHITECTURE.md](ARCHITECTURE.md) · [PLAN.md](PLAN.md) · [ROADMAP.md](ROADMAP.md) · [STATUS.md](STATUS.md) |

---

## 1. Executive summary

Delta Desk is a web product for Indian retail investors and F&O traders. A team of specialised software agents
researches stocks, watches the market for pre-defined set-ups, and proposes one risk-checked decision at a time.
The user sets the limits and approves every order. Most retail tools are built for browsing. Delta Desk is built
for discipline: it stays idle until its rules are met, explains every call, and measures its own record against
the market.

The product has two tiers. The **free tier** brings users in with market data and analysis: an AI-ranked market
overview, heatmap, news wire with impact calls, stock analysis, screener and backtests. The **premium tier**
sells the agentic side: research teams, the Sniper options desk, real-time alerts and an LLM assistant.

The software runs end to end in paper mode on delayed public data. The work that matters most commercially is
the measurement chain (recorder, journal, calibration). It turns "AI" labels into a published track record.

## 2. Business context and problem

| Observation | Consequence for the user |
|---|---|
| Retail F&O participation in India is large, and most retail traders lose money | Losses come from impulse entries, no stop discipline and oversizing |
| Broker apps (Groww, Zerodha Kite, Upstox) optimise for order placement and chart browsing | Nothing enforces a plan or a risk limit before the order |
| "AI" stock tools rarely publish how their calls performed | Users cannot tell signal from marketing |
| SEBI's retail algo framework (in force from 1 April 2026) formalises automated retail trading through brokers | A compliant, auditable agent desk is now a legitimate product category |

**Problem statement.** Retail traders have no affordable tool that waits for a qualified set-up, sizes and
vetoes trades against hard limits, explains its reasoning, and proves its accuracy over time.

## 3. Objectives

| ID | Objective | Measure |
|---|---|---|
| BO-1 | Launch a public free tier that attracts a waitlist | Public URL live; waitlist sign-ups tracked per week |
| BO-2 | Give every AI call a measured track record | Each score, council vote and research decision is scored walk-forward against its base rate |
| BO-3 | Deliver a disciplined, auditable decision engine | Every decision, veto, order and fill is persisted and can be replayed |
| BO-4 | Reach a credible premium offer | Sniper desk runs on a real broker feed in paper mode with a calibration report |
| BO-5 | Stay compliant | No live order routing until SEBI strategy registration, static IP and kill switch are in place |

## 4. Scope

### 4.1 In scope

* Indian equities (NIFTY 50, NIFTY 100, NIFTY NEXT 50, BANK NIFTY, FIN NIFTY, SENSEX constituents) and index
  options on NIFTY and BANK NIFTY.
* Web application for desktop and phone browsers.
* Paper trading with full decision, risk and execution logic.
* Free data sources first (Yahoo delayed quotes, public RSS, NSE constituent files), then broker feeds (Upstox,
  with Kite and Dhan as alternatives).

### 4.2 Out of scope for this release

* Live order routing to a broker (gated, see section 9).
* Stock options beyond the two indices, commodities and currency derivatives.
* Native mobile apps.
* Licensed data products (shareholding patterns, IPO calendar, analyst estimates). These are licensing decisions
  that come after launch.
* Multi-user accounts. One owner account with a public read-only site is the launch model.

## 5. Stakeholders and users

| Role | Interest |
|---|---|
| Product owner | Direction, priorities, budget for APIs and hosting |
| Retail investor (free tier) | A quick, trustworthy view of the market and of individual stocks |
| Active F&O trader (premium) | A desk that plans, waits, sizes and explains, with the trader approving each order |
| Broker partner (future) | Registered strategy, tagged orders, order rates far below exchange thresholds |
| Regulator (SEBI, exchanges) | Algo ID on orders, static IP, kill switch, audit trail |

### 5.1 Personas

* **Investor Priya** checks the market before work, wants to know which large caps look strong, and reads one
  stock in depth at the weekend. Uses Home, Heatmap, News, Analysis and Research.
* **Trader Arjun** trades NIFTY weekly options two or three times a week and keeps losing to over-trading. Wants
  the desk to tell him when there is a set-up, how big to go, and where the stop is. Uses Sniper and alerts.

## 6. Functional requirements

Priority: **M** must have for launch, **S** should have, **C** could have. Status as of the date above.

### 6.1 Market overview and discovery

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-01 | Home shows index sentiment, an AI radar (buy, hold, sell bands; short and long term), a top-10 ranking and the score's track record | M | Built |
| FR-02 | Heatmap of an index sized by weight, grouped by sector, coloured by day, 1-month, 3-month change or AI score | M | Built |
| FR-03 | Global search (Ctrl K) reaches any stock, index or instrument | M | Built |
| FR-04 | Screener filters the universe and links each result to analysis and Quant | S | Built |
| FR-05 | Sticky index ticker with the data source shown | M | Built |

### 6.2 Analysis and research

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-10 | Stock analysis fundamentals (statements, ratios, dividends, history, profile) and dedicated Technical page (F&O list, factors, pivots, patterns, chart, timeframes) | M | Implemented; Technical links redirect to dedicated page. |
| FR-11 | Quant backtest of a moving-average rule on daily bars, with costs, equity curve and trade list | S | Built |
| FR-12 | Research teams: a multi-agent run on one stock with visible tool calls and one typed decision (Investment Committee; Research Desk with a five-point rating and cited sources) | M | Built, rules mode; LLM mode untested on a live key |
| FR-13 | Compare two saved research reports side by side | C | Built |
| FR-14 | Markdown export of a research report | C | Built |

### 6.3 News and alerts

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-20 | News wire from public RSS, tagged to stocks, each item marked good, bad or no impact | M | Built, simple word-list classifier |
| FR-21 | Telegram alerts on verdict changes, bad news on a watched stock, sniper decisions and the kill switch | S | API built, triggers not wired |
| FR-22 | WhatsApp alerts for the premium tier | C | Notifier built, paid templates not set up |

### 6.4 Sniper decision engine (premium)

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-30 | Pre-market day plan: levels, zones, expected move, allowed structures | M | Built (rules) |
| FR-31 | Monitor agents vote each cycle; a confluence gate fires only when the required number agree | M | Built |
| FR-32 | Strategy agent turns a trigger into a defined-risk options structure with entry, stop and target | M | Built |
| FR-33 | Risk agent can veto any trade on margin, max loss, Greeks, daily drawdown, open structures or the trading window | M | Built |
| FR-34 | The user approves or rejects every order unless auto-approve is explicitly enabled | M | Built |
| FR-35 | Kill switch flattens all positions and disarms the desk | M | Built (API; owner only) |
| FR-36 | Live chart and timestamped blotter of every call and fill | M | Built |
| FR-37 | Runs on a real broker feed (Upstox) | M | Adapter written, never run live |

### 6.5 Measurement and trust

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-40 | Walk-forward track record for the AI score: hit rate per zone against the base rate | M | Built; currently shows no edge |
| FR-41 | Recorder: every tick, bar and chain snapshot stored per session | M | Not started |
| FR-42 | Replay feed: run the desk over any recorded day at any speed | M | Not started |
| FR-43 | Journal: every decision joined to its outcome (P&L, adverse and favourable excursion, time in trade) | M | Not started |
| FR-44 | Calibration report: stated confidence against realised hit rate, feeding the gate threshold | M | Not started |
| FR-45 | Accuracy badges per council agent and per research team | S | Not started |

### 6.6 Accounts and access

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-50 | Beta waitlist with position and live count | M | Built |
| FR-51 | Owner lock on every state-changing route on a public host | M | Built |
| FR-52 | User accounts and per-user watchlists | S | Not started |
| FR-53 | Legal page: disclaimer, risk disclosure, terms, privacy, data sources | M | Built |

## 7. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Correctness | Every agent output is a typed schema. Free text is limited to explanation fields |
| NFR-02 | Safety | Risk rules are enforced in code after any model output. A model can never raise size, move a stop or override a veto |
| NFR-03 | Auditability | Every cycle, decision, veto, order and fill is stored with timestamps and inputs (target; partly met) |
| NFR-04 | Performance | Pages load from warm caches; heavy endpoints answer within 1 s once warm; the sniper cycle completes within its 2 s interval |
| NFR-05 | Availability | Feed heartbeat, gap detection and automatic reconnect (target for the broker feed) |
| NFR-06 | Security | Secrets only in environment variables; owner token on every write; no credentials in the repository |
| NFR-07 | Transparency | Every modelled or sample figure is labelled (delayed, computed, rules model v0) and every page says it is not investment advice |
| NFR-08 | Usability | One line per agent, explanations in tooltips, phone layout at 400 px with no sideways scroll, three maintained themes (Mist, White, Ink), a colour-safe mode |
| NFR-09 | Quality | Lint and the full test suite pass in CI on every push |
| NFR-10 | Portability | Feed and broker sit behind interfaces; changing vendor is a configuration change |

## 8. Business rules

| ID | Rule |
|---|---|
| BR-01 | Paper mode is the default. Live mode needs explicit configuration and the gates in section 9 |
| BR-02 | Default paper limits: account ₹5,00,000; margin cap ₹3,50,000; max loss per trade ₹50,000; daily drawdown ₹25,000; at most 4 lots and 2 open structures; trading window 09:30 to 14:45 IST |
| BR-03 | A long research decision is refused when the risk reviewer opposes; a Research Desk rating cannot exceed hold in that case |
| BR-04 | Stop distance is the larger of 5 % and a 10-session 95 % move; position size caps the loss at the stop to about 1 % of the portfolio, at most 10 % |
| BR-05 | An "AI" label may not be described as predictive until its walk-forward table beats the base rate on held-out data |
| BR-06 | No scraping of nseindia.com; data comes from public feeds, broker APIs or licensed vendors |

## 9. Regulatory and compliance requirements

* SEBI's retail algo framework applies to every broker from 1 April 2026. Live automated orders must:
  carry an exchange-issued Algo ID through a registered strategy; originate from a static, broker-whitelisted
  IP; keep order rates below the exchange's per-second algo threshold; and have a working kill switch.
* Delta Desk does not give investment advice and is not a registered investment adviser or research analyst.
  Every page carries the disclaimer, and the legal page holds the risk disclosure.
* User personal data is limited to waitlist fields (name, email, optional phone) and is never shared.

**Live-trading gate.** Live routing is enabled only when all of these hold: (1) calibration report on at
least 30 recorded sessions; (2) strategy registered with the broker; (3) deployment on a static IP in Mumbai;
(4) staged size limits starting at one lot.

## 10. Assumptions and dependencies

| Type | Item |
|---|---|
| Dependency | Yahoo's unofficial endpoints remain available until the Upstox feed runs |
| Dependency | The owner creates the Upstox developer app (free) and logs in once a day |
| Dependency | An Oracle Cloud always-free VM in Mumbai for hosting |
| Dependency | An LLM API key (Groq free tier first) for model-driven agents |
| Assumption | Users accept delayed data on the free tier |
| Assumption | One owner account is acceptable until accounts ship |

## 11. Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Yahoo endpoints change or block | All pages go blank | Medium | Upstox REST quotes as fallback; cache warmer; source shown in the UI |
| AI signals show no edge | Premium offer lacks credibility | High (current data) | Track record published; calibration work is next on the roadmap; no claims beyond the table |
| Regulatory change or misclassification as advice | Legal exposure | Low to medium | Paper by default, disclaimers, no personalised advice, live gate |
| LLM cost on public endpoints | Unbounded spend | Medium | Free-tier keys first, rate limit before any paid key, rules fallback |
| Single developer and single host | Delivery and uptime risk | Medium | Daily sessions with STATUS.md hand-off, CI, one-command deploy |

## 12. Success metrics

| Metric | Target for the first 90 days after launch |
|---|---|
| Public site uptime | 99 % monthly |
| Waitlist sign-ups | Tracked weekly; target set at launch |
| Walk-forward hit rate of the buy zone | Above the base rate on the held-out quarter |
| Sniper calibration | Each confidence bucket within 10 points of its realised hit rate |
| Trades per week (sniper, paper) | A handful, not a day; zero risk-rule breaches |

## 13. Open decisions

| ID | Decision | Recommendation |
|---|---|---|
| OD-1 | Positioning: information site on licensed data, or a decision engine with a track record | Decision engine; the free pages stay as the landing surface |
| OD-2 | When to buy licensed data (shareholding, IPO calendar, estimates) | After launch, driven by user demand |
| OD-3 | Premium pricing and billing provider | After the calibration report exists |

## 14. Approval

| Role | Name | Date | Decision |
|---|---|---|---|
| Product owner | | | |
