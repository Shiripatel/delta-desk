# Delta Desk: Application Architecture

| | |
|---|---|
| Document | Solution architecture |
| Version | 1.1 (source-reviewed) |
| Date | 31 December 2026 |
| Status | Reviewed against application commit `f1e0195`; target state marked as such. [Code inventory](CODE-INVENTORY.md) is generated from source. |
| Related | [BRD.md](BRD.md) · [PLAN.md](PLAN.md) · [ROADMAP.md](ROADMAP.md) · [STATUS.md](STATUS.md) |

---

## 1. Overview

Delta Desk is a single Python service that serves a multi-page web application. Inside it are two engines that
share data sources and the web layer:

1. **Markets read model.** Quotes, constituents, fundamentals, technicals, news, the AI score and its track
   record, the rule council, and the multi-agent research teams. Every page except Sniper reads from it.
2. **Sniper pipeline.** A cycle-driven chain of trading agents for NIFTY and BANK NIFTY options that plans,
   watches, triggers, sizes, risk-checks and executes (paper) one decision at a time.

```
┌──────────────────────── Data sources ────────────────────────┐
│ Yahoo quotes, bars, fundamentals │ RSS (6 feeds) │ NSE CSVs  │
│ Upstox · Kite · Dhan (adapters)  │ Synthetic feed (default)  │
└───────────────┬───────────────────────────────┬──────────────┘
                │                               │
     ┌──────────▼───────────┐       ┌───────────▼────────────────┐
     │  Markets read model  │       │  Sniper pipeline           │
     │  deltadesk/markets/  │       │  deltadesk/pipeline.py     │
     │  quotes · universe   │       │  feed → planner            │
     │  technicals · funda  │       │  → regime + chain          │
     │  ai_rank · track     │       │  → monitors → confluence   │
     │  council · news      │       │  → sniper → strategy       │
     │  research teams      │       │  → risk → exec → broker    │
     │  llm (providers)     │       │  in-process asyncio bus    │
     └──────────┬───────────┘       └───────────┬────────────────┘
                │      analytics: Greeks, indicators, chain stats
                └───────────────┬───────────────┘
                     ┌──────────▼──────────┐
                     │  FastAPI server     │  REST + WebSocket /stream
                     │  cache warmer, gzip │  owner lock on writes
                     └──────────┬──────────┘
                     ┌──────────▼──────────┐
                     │  Web pages          │  static HTML + shared CSS
                     │  web/pages, static  │  + vanilla JS modules
                     └─────────────────────┘
```

## 2. Technology stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.12, asyncio | Every Indian broker ships a Python SDK first |
| Contracts | pydantic v2 (`deltadesk/schemas.py`) | One typed contract for every agent output |
| Web server | FastAPI + uvicorn | Async REST and WebSocket in one process |
| Front end | Static HTML, one shared stylesheet, vanilla JS modules, TradingView lightweight-charts | No build step; pages load fast and stay consistent |
| Storage (now) | JSON files under `data/`; Postgres for the waitlist when `DATABASE_URL` is set | Simple and enough for one owner |
| Storage (target) | Parquet per session for ticks and bars (DuckDB queries); SQLite for decisions and journal; Postgres when multi-user | Replay and audit |
| LLM | Provider-agnostic client (`markets/llm.py`): Groq, OpenRouter, DeepSeek, OpenAI, Gemini, Ollama | Swap providers by environment variable |
| Packaging | uv, hatchling; CLI `deltadesk` | Reproducible installs |
| Quality | pytest, Node backtest test, ruff; GitHub Actions CI | Tests and page-script parse checks; actual CI result belongs to its commit, not a permanent claim |
| Deploy | Docker; Oracle Cloud always-free VM in Mumbai with Caddy (kit in `deploy/oracle/`) | Static IP needed for SEBI live mode |

## 3. Code layout

| Path | Responsibility |
|---|---|
| `deltadesk/schemas.py` | Typed contracts: `Snapshot`, `DayPlan`, `RegimeCall`, `ChainStats`, `Signal`, `Confluence`, `Trigger`, `CandidateTrade`, `RiskVerdict`, `Decision`, `Fill`, `Position`, `OrderState`, `CycleReport` |
| `deltadesk/config.py` | Settings from `DD_*` environment variables and `.env`, including hard risk limits |
| `deltadesk/bus.py` | In-process topic bus with latest value and history per topic |
| `deltadesk/pipeline.py` | The sniper cycle: runs agents in fixed order and publishes to the bus |
| `deltadesk/agents/` | Feed, planner, regime, chain, monitors and confluence gate, sniper, strategy, risk, exec |
| `deltadesk/feeds/` | `Feed` interface and adapters: synthetic, Upstox, Kite, Dhan |
| `deltadesk/broker/` | `Broker` interface and `PaperBroker` |
| `deltadesk/analytics/` | Black-76 Greeks, indicators, option chain statistics |
| `deltadesk/markets/` | Markets read model (see section 4.1) |
| `deltadesk/server/` | FastAPI app, cache warmer, traffic counter |
| `deltadesk/auth/` | Upstox login flow |
| `deltadesk/beta.py` | Waitlist and notifiers (Telegram, WhatsApp) |
| `web/pages/` | One HTML file per page |
| `web/static/` | `css/design.css` (all themes and components), page scripts, vendored chart library |
| `tests/` | Unit and route tests mirroring the package |
| `deploy/`, `Dockerfile` | Hosting kit |

## 4. Components

### 4.1 Markets read model (`deltadesk/markets/`)

| Module | Function |
|---|---|
| `service.py` | Facade used by every route: indices, index detail with breadth and sectors, search, bars, peers, technicals, fundamentals |
| `quotes*.py` | Quote providers (synthetic, Yahoo, Upstox REST) behind one interface, 180 s cache |
| `universe.py`, `upstox_master.py`, `fo_list.py` | Index constituents and weights, instrument master, F&O equity list (15-day review, stored/bundled fallback) |
| `technicals.py`, `ta_view.py`, `fundamentals.py` | Indicator/technical views, candle patterns and pivots; statements, ratios and scores from filings (12 h cache) |
| `ai_rank.py`, `track.py` | AI score (rules model v0) and its walk-forward track record per zone against the base rate |
| `council.py` | Ten rule agents voting per stock at a chosen horizon |
| `news.py` | RSS wire, stock tagging, impact call (lexicon v0) |
| `research.py` | Research teams as task graphs (see 4.3) |
| `llm.py`, `agent_chat.py` | Model providers with tool calling; grounded chat over a data block |
| `watchlist.py` | Server-side watchlists (parked page) |

### 4.2 Sniper pipeline (`deltadesk/pipeline.py`)

One cycle every `cycle_seconds` (default 2 s). Each agent publishes a typed message to a bus topic:

```
Feed ──Snapshot──► Regime ──RegimeCall──┐
  │                Chain  ──ChainStats──┤
  │                Monitors ─Signals─► Confluence gate ─┐
  │   DayPlan (Planner, pre-market) ──► Sniper ─Trigger─┴─► Strategy ─CandidateTrade─► Risk ─RiskVerdict─► Decision
  │                                                                                                      │
  └──────────────────────────────────────────────── Exec ◄── user approval (or auto-approve) ◄────────────┘
                                                     │
                                                   Broker (PaperBroker) ─► Fill, Position, OrderState
```

Topics: `plan`, `snapshot`, `regime`, `chain`, `signals`, `trigger`, `decision`, `orders`, `cycle`, `log`.
The WebSocket `/stream` relays every topic to the Sniper page. A `CycleReport` records duration and per-agent
status for each cycle.

**Risk controls (configuration enforced by code):** account size, margin cap, max loss per trade, daily drawdown, max lots, max
open structures, net vega and delta bands, trading window. The risk agent can veto any candidate. The kill switch
(`POST /kill`) flattens positions and disarms the desk.

### 4.3 Research teams (`deltadesk/markets/research.py`)

A preset defines agents, their tools and a task graph (`depends_on`). Tasks run in rounds: each round runs every
task whose inputs are ready, in parallel threads. Each agent calls named tools on the read model and hands its
report downstream.

| Preset | Graph | Decision |
|---|---|---|
| Investment Committee | Bull + Bear → Risk officer → Portfolio manager | Long, wait or avoid; confidence; size cap; stop; target |
| Research Desk | Lead plan → Equity + Macro + Quant + Risk → Lead rating | Buy, overweight, hold, underweight or sell; desk score; cited sources |

**Two modes.** With a tool-calling model configured, each agent chooses its tools (up to six turns) and returns
its judgement as JSON. Without one, or when a call fails, the same agent is composed by rules. In both modes
the desk's guard rails are applied after the agent: stop distance and size cap from realised volatility,
target at twice the stop, no long (or no rating above hold) against an opposing risk view. Runs persist to
`data/research.json` (last 40); identical runs within ten minutes are reused; at most three run at once.

### 4.4 Server (`deltadesk/server/`)

* Current routes are enumerated in the [API reference](API.md) and [source inventory](CODE-INVENTORY.md), grouped as: pages; markets (`/markets/*`); news (`/news/*`); research (`/research/*`); desk
  (`/state`, `/limits`, `/decisions`, approve, reject, `/kill`, `/sniper/config`, `/stream`); alerts; waitlist;
  owner and health (`/owner`, `/healthz`, `/admin/traffic`).
* `warm.py` fills caches at start and refreshes quote-driven data every few minutes and rankings every ten.
* Responses over 1 KB are gzipped.

### 4.5 Web client (`web/`)

| Page | Route | Reads |
|---|---|---|
| Home | `/` | Indices, radar, ranking, track record |
| Heatmap | `/heatmap` | Index detail, ranking |
| News | `/news` | News feed and item |
| Quant | `/quant` | Bars (backtest runs in the browser), research runs |
| Compare | `/quant/compare` | Saved research runs |
| Screener | `/screener` | AI ranking |
| Technical | `/technical?s=SYMBOL&tf=1h` | F&O list, `/markets/ta/{symbol}` factors/pivots/candles/patterns; timeframe-specific views |
| Sniper | `/sniper` | `/stream`, decisions, sniper config |
| Analysis | `/analysis#SYMBOL/…` | Fundamentals, peers, council; Technical selection redirects to the dedicated page |
| Watchlist (parked) | `/watchlist` | Watchlist, agent chat |
| Beta, Legal | `/beta`, `/legal` | Waitlist |

Shared scripts: `common.js` (fetch, formatting, ticker), `ui.js` (logos), `nav.js` (header, theme, footer, phone
bar). All look and feel comes from `design.css`, governed by the project design skill.

## 5. Data flow examples

**Research run.** Browser `POST /research/run {query, preset}` → `Research.start` resolves the symbol and starts
a worker thread → each round calls tools (bars, technicals, filings, news, risk, peers, council, macro, factors)
→ agents write reports → the final agent produces the decision → the browser polls `GET /research/run/{id}` every
1.1 s and renders agents, decision and sources.

**Sniper decision.** Feed snapshot → monitors vote → confluence gate fires inside the trading window → strategy
builds a spread → risk approves or vetoes → `Decision` on the bus and the page → user approves → exec places a
paper order → fill and position published → blotter and chart update.

## 6. Security

| Control | Implementation |
|---|---|
| Write protection | `DD_OWNER_TOKEN`: guarded mutations return 401 without the token (header, query or 30-day HttpOnly cookie). With no token the lock is open. Research, chat and waitlist are public; see API/security. |
| Secrets | Environment variables and `.env` (ignored by Git); generated by `deploy/oracle/setup.sh` on the host |
| Broker credentials | Daily login flow per broker; tokens never logged |
| Public surface | Reads, the stream, the waitlist and the chat are public; add a per-IP rate limit before any paid model key |
| Execution | Default Pipeline instantiates `PaperBroker`; there is no live order adapter. `DD_MODE=live` is an accepted configuration value, not proof of live execution or authorization. |

## 7. Deployment

| Environment | Description |
|---|---|
| Local | `uv run deltadesk serve --port 8000`; synthetic data by default; `tools/serve.cmd` uses Yahoo |
| Target production | Oracle Cloud always-free Ampere VM (Mumbai): Docker Compose with the app and Caddy (TLS); pull-based auto-deploy from `main` every five minutes. Not yet provisioned |
| CI | GitHub Actions: `uv sync`, ruff, pytest, page parse checks |

## 8. Quality attributes

| Attribute | Approach |
|---|---|
| Testability | Synthetic feed and quote providers make every test offline and deterministic; scripted fake LLMs test agent modes |
| Extensibility | New monitor = one `_Monitor` subclass; new research team = one `PRESETS` entry plus compose functions; new broker = one `Feed` and `Broker` adapter |
| Observability | `/healthz` (warmer steps, lock state), `CycleReport` per sniper cycle, traffic counter; Prometheus later |
| Performance | Warm caches, gzip, memoised tools inside a research run, parallel agents per round |

## 9. Known limitations and technical debt

* Yahoo's unofficial endpoints provide delayed/source-dependent data. Upstox quote/feed code exists; independently verify live feed credentials, timestamps and entitlement before representing data as live.
* No persistence for sniper decisions and fills across restarts (journal not built).
* The bus is in-process; scaling past one process needs Redis Streams.
* One shared watchlist; accounts are not built.
* The AI ranking, council and news impact are rules-based; chat and research may use an optional model (rules fallback). Research confidence is uncalibrated; only the ranking has an existing historical track-record feature.

## 10. Target architecture (next steps)

1. **Recorder and replay (proposed):** Parquet per session under `data/ticks/`. Settings accepts `DD_FEED=replay`, but `make_feed` currently raises for it; replay is not executable yet.
2. **Journal:** SQLite store of decisions, fills and outcomes; `/journal` endpoint and table.
3. **Calibration:** confidence bucket against hit rate; the confluence gate's threshold learns from it.
4. **Accounts:** single-user login, then per-user data in Postgres.
5. **Live path:** broker order adapter, Algo ID tagging, static IP host, staged limits.
