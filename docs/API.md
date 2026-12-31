# Delta Desk API reference

The FastAPI implementation in [deltadesk/server/app.py](../deltadesk/server/app.py) and its request models are the authoritative contracts; this is a navigable route map for the inspected main branch. No separate /api prefix. Use http://127.0.0.1:8000 for local tests and inspect /docs or /openapi.json for exact parameter, request and response schema.

| Area | Read endpoints | Action endpoints |
|---|---|---|
| Health | GET /healthz, /markets/source | — |
| Markets | GET /markets/indices, /markets/index/{code}, /markets/indicators, /markets/search, /markets/domains, /markets/bars | POST /markets/refresh-constituents (owner) |
| Analysis and F&O | GET /markets/fundamentals/{symbol}, /markets/technicals/{symbol}, /markets/ta/{symbol}?tf=, /markets/peers/{symbol}, /markets/fo | POST /markets/fo/review?force=true (owner) |
| Ranking and history | GET /markets/ai, /markets/radar, /markets/council, /markets/track | — |
| News and chat | GET /news/feed, /news/item, /agent/model | POST /agent/chat |
| Research | GET /research/presets, /research/run/{run_id}, /research/runs | POST /research/run with query and preset |
| Sniper | GET /state, /limits, /decisions, /sniper/config; WebSocket /stream | POST /decisions/{did}/approve, /decisions/{did}/reject, /kill, /sniper/config (owner) |
| Watchlist | GET /markets/watchlist, /markets/watchlist/stats, /markets/watchlist/presets | POST /markets/watchlist/{name}, /markets/watchlist/{name}/{symbol}, /markets/watchlist/{name}/rename/{new}, /markets/watchlist/preset/{code}; DELETE /markets/watchlist/{name} and /markets/watchlist/{name}/{symbol} (owner) |
| Beta and alerts | GET /waitlist/stats, /alerts, /alerts/log, /alerts/channel | POST /waitlist; owner POST /alerts, /alerts/test, /alerts/run and DELETE /alerts/{rule_id} |
| Administration | GET /admin/traffic (admin token), /owner, /owner/logout | Owner session endpoint uses configured token; see [Security](SECURITY.md). |

Page routes are separate from JSON endpoints: see PAGE_ROUTES and legacy redirects in server/app.py. The research page redirects to Quant; research API stays at /research/run.

Owner-only writes require the existing owner token mechanism when DD_OWNER_TOKEN is set; without it they are open for local use. Do not treat public reads, chat or research as per-account private. Respect current error and validation responses, network failures and request costs. The stream carries typed bus events; reconnect/reload behavior must not trigger unintended orders. For changes update server models, web consumers and tests together. All execution remains paper.
