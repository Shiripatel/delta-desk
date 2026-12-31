# Delta Desk debugging runbook

Reproduce with synthetic feed and quotes, paper mode, no real credentials, temporary runtime files. Record commit, environment, symbol/timeframe, observed timestamp/source, expected vs actual and sanitized logs.

| Symptom | First checks |
|---|---|
| Server or page fails | Check uv sync, port and /healthz; server logs, active route and assets. Check inline/shared JS syntax and browser console. |
| Wrong/stale/missing market data | Check /markets/source, feed/quotes settings, market session/timezone, cache freshness and provider response. Compare against synthetic fixture; don't relabel stale data as live. |
| F&O list incorrect | Inspect list source/age, seed vs refreshed list and change metadata. Test failed refresh without destroying last good data. |
| Research or chat failed | Check model availability, rules fallback, input symbol, request status/preset, cached results, tool error and risk overrides. Reproduce with a fake LLM; do not invent a report. |
| No sniper trigger/decision | Inspect /state, /limits, /decisions and stream/cycle status. Check plan, monitor votes, risk reason and cooldown/window; don't bypass controls to force a trade. |
| Unauthorized mutation | Confirm server owner configuration and session/header on local test. Never print or disable secrets/authorization for public setup. |
| Restart lost paper history or files | Check current file location/volume and known in-process journal limitations. Preserve backups and inspect data safely; don't claim a durable journal. |

Add a regression fixture and smallest fix, run [QA](TESTING-QA.md), then update [STATUS](STATUS.md). Redact owner/admin/provider tokens and contact data; stop and escalate if a change would compromise paper-only operation or access controls.

## Daily diagnostics (local paper mode)

- `curl -fsS http://127.0.0.1:8000/healthz` reports quote source, mode, owner lock and warmer state; `/markets/source` exposes source labeling.
- `uv run pytest -q tests/test_server.py tests/test_pipeline.py` isolates routes and paper workflow; `uv run pytest -q tests/test_research.py tests/test_ta_view.py` checks research and technical views; use the source fixture and never force a live order.
- `node --test tests/backtest.test.mjs` checks client backtest behavior. Run `python3 tools/check_docs.py` when a runbook/API path seems stale.
