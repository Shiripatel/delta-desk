# Delta Desk MCP connections

**Status: not configured in application source as of `f1e0195` (31 December 2026).** No MCP server manifest or dependency was found in the inspected tree. This is an unimplemented capability, not a working configuration. Research teams already use named tools on the internal markets service in [research.py](../deltadesk/markets/research.py), and optional LLM tool calls through [llm.py](../deltadesk/markets/llm.py). These are not an MCP server. A developer's MCP connection is distinct from product connectivity.

Candidate read-only experiments: approved market-data or filing lookup with clear provider provenance. Document use case, data rights and freshness, tool schema, permissions, rate/cost limits, credentials, failure/retry behavior and data destinations first.

- Use isolated synthetic fixtures with scoped read-only permissions. Treat tool results as untrusted; validate inputs/output and enforce limits. Never let returned text alter risk/approval rules.
- No brokerage order, money movement, owner-token access, customer data, on-disk secret access or unrestricted execution through an experimental server. Write tools require separate product and security review.
- Test invalid symbol, stale/unavailable feed, malformed output, prompt injection, revoked credential and unauthorized access; compare against current local provider.
- Keep configuration placeholders only in repository. Record verified results, fallback, costs and promotion criteria. A research prototype is not live execution authorization.

Update [Integrations](INTEGRATIONS.md), [Security](SECURITY.md) and [API](API.md) when a real integration is approved.
