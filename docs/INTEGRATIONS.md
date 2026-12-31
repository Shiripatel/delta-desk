# Delta Desk integrations

Implemented adapters and optional configuration are not proof of available live credentials or production readiness. Use [README](../README.md#data), [.env.example](../.env.example) and code for setup.

| Integration | State / purpose | Verification and failure boundary |
|---|---|---|
| Synthetic feed / paper broker | Implemented offline baseline | Deterministic fixtures; no real orders. |
| Yahoo quotes, history and fundamentals | Implemented using public endpoints, delayed/source-dependent | Label source and freshness, handle missing/gaps; provider rights and reliability require review before commercial use. |
| Upstox | Feed, quote, instrument-master and login code; public F&O list with stored list/seed fallback | Verify authenticated live data separately when approved; token handling and refresh failures; no live brokerage execution implied. |
| Kite / Dhan | Adapter paths and optional dependencies exist | Validate exact capability and credentials before relying on a real provider. |
| Public RSS news | Implemented news sources and rule-based impact | Preserve source/link and timestamp, mark inferred impact; no invented headlines. |
| LLM providers | Optional provider adapter with rules fallback; configured providers in llm.py | Keep keys out of Git; validate output, tool calls and limits; paid usage/rate limits need review. |
| Telegram / WhatsApp | Optional notifier adapters and dry-run behavior | Explicit consent, avoid unsolicited messages, test against fake channel first. |
| PostgreSQL | Optional waitlist storage | Not an orders/positions database; ensure privacy and persistence. |
| GitHub CI, Docker, Oracle target | Workflow/build and deployment scripts exist | Verify target deployment rather than claiming it is active; no automatic live trading. |
| MCP | Proposed only | See [MCP connection](MCP-CONNECTION.md). |

For changes identify owner, permitted data flow and retention, environment variable names (not values), observability, fallback, rate and cost limits, and deterministic tests. Keep external verification separate from offline CI.

Configuration and actual provider paths are listed in [code inventory](CODE-INVENTORY.md), [.env example](../.env.example) and `markets/llm.py` / `feeds/__init__.py`. `DD_LLM=none` switches to rules; Ollama requires explicit selection. `DD_FEED=replay` is accepted by Settings but unsupported by make_feed. No provider fee/free-tier, real credential or current exchange entitlement is verified by repository inspection.
