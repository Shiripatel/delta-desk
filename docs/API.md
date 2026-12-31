# Delta Desk API reference

The FastAPI implementation in [deltadesk/server/app.py](../deltadesk/server/app.py) and its request models are the authoritative contracts; this route map was reviewed against application commit `f1e0195` on 31 December 2026. [Code inventory](CODE-INVENTORY.md) lists the actual registered decorators and handlers. No separate /api prefix. Use http://127.0.0.1:8000 for local tests and inspect /docs or /openapi.json for exact parameter, request and response schema.

| Area | Read endpoints | Action endpoints |
|---|---|---|
| Health | GET /healthz, /markets/source | — |
| Markets | GET /markets/indices, /markets/index/{code}, /markets/indicators, /markets/search, /markets/domains, /markets/bars | POST /markets/refresh-constituents (owner) |
| Analysis and F&O | GET /markets/fundamentals/{symbol}, /markets/technicals/{symbol}, /markets/ta/{symbol}?tf=, /markets/peers/{symbol}, /markets/fo | POST /markets/fo/review (owner, always forces the review) |
| Ranking and history | GET /markets/ai, /markets/radar, /markets/council, /markets/track | — |
| News and chat | GET /news/feed, /news/item, /agent/model | POST /agent/chat |
| Research | GET /research/presets, /research/run/{run_id}, /research/runs | POST /research/run with query and preset |
| Sniper | GET /state, /limits, /decisions, /sniper/config; WebSocket /stream | POST /decisions/{did}/approve, /decisions/{did}/reject, /kill, /sniper/config (owner) |
| Watchlist | GET /markets/watchlist, /markets/watchlist/stats, /markets/watchlist/presets | POST /markets/watchlist/{name}, /markets/watchlist/{name}/{symbol}, /markets/watchlist/{name}/rename/{new}, /markets/watchlist/preset/{code}; DELETE /markets/watchlist/{name} and /markets/watchlist/{name}/{symbol} (owner) |
| Beta and alerts | GET /waitlist/stats, /alerts, /alerts/log, /alerts/channel | POST /waitlist; owner POST /alerts, /alerts/test, /alerts/run and DELETE /alerts/{rule_id} |
| Administration | GET /admin/traffic (admin token), /owner, /owner/logout | Owner session endpoint uses configured token; see [Security](SECURITY.md). |

Page routes are separate from JSON endpoints: see PAGE_ROUTES and legacy redirects in server/app.py. The research and desk legacy pages redirect to Quant; chart redirects to Analysis. Research API stays at /research/run.

Owner-only writes require the existing owner token mechanism when DD_OWNER_TOKEN is set; without it they are open for local use. Do not treat public reads, chat or research as per-account private. Respect current error and validation responses, network failures and request costs. The stream carries typed bus events; reconnect/reload behavior must not trigger unintended orders. For changes update server models, web consumers and tests together. All execution remains paper.

## Request contracts and useful read calls

| Method/path | Key inputs and behavior |
|---|---|
| GET `/healthz` | `ok`, quote provider, configured mode, lock state, warmer summary; not proof of real provider access. |
| GET `/markets/search?q=...` | Symbol search. |
| GET `/markets/fundamentals/{symbol}?refresh=false` | Optional refresh, quote/history dependency. |
| GET `/markets/technicals/{symbol}?tf=daily` | Earlier indicator view. |
| GET `/markets/ta/{symbol}?tf=1h` | Dedicated technical page; supported page timeframe tabs 1m, 3m, 5m, 10m, 15m, 30m, 1h, day. |
| GET `/markets/bars?symbol=NIFTY50&range=3m` | Bars for chart/backtest. |
| GET `/markets/ai?index=...&limit=50&mode=short` | Rules ranking, source/time must remain visible. |
| GET `/markets/radar?index=...&days=5&mode=short` | Movers/radar. |
| GET `/markets/council?symbol=HDFCBANK&horizon=1d` | Rule-agent votes. |
| GET `/markets/track?index=...&mode=short` | Historical track record; not predictive guarantee. |
| GET `/news/feed?symbols=...&impact=...&since=0&limit=80` | Filtered news; GET `/news/item?id=...` returns 404 for unknown ID. |
| POST `/agent/chat` | `{symbol, mode: "fundamental", messages: [...]}`; model/rules response. |
| POST `/research/run` | `{query, preset: "investment_committee"}` or `research_desk`; returns run or cached run, 400 invalid query/preset, 429 busy; poll `/research/run/{run_id}`, unknown 404; `/research/runs?limit=12` lists history. |
| POST `/sniper/config` | Owner only; `{monitors: [...], required: number or null}`. |
| POST `/waitlist` | `{name, email, phone, interests, experience, whatsapp_ok}`; use only consented data. |
| POST `/alerts` | Owner only; `{contact, symbol, kind, value, horizon}`; `/alerts/test` `{contact}`. |

For a local paper-only smoke use `curl -fsS http://127.0.0.1:8000/healthz`, `curl -fsS http://127.0.0.1:8000/markets/source` and `curl -fsS http://127.0.0.1:8000/research/presets`; check actual source and responses rather than assuming wire compatibility. Do not invoke owner actions or external notifiers merely to test documentation.
