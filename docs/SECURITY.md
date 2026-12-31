# Delta Desk authentication and security

**Current boundary: private beta / paper mode, source-available repository.** See [ARCHITECTURE.md](ARCHITECTURE.md), [BRD.md](BRD.md) and route implementation. Source-reviewed against `f1e0195` on 31 December 2026. The owner token is not a customer IAM system.

| Boundary | Current mechanism and limitation |
|---|---|
| Owner writes | DD_OWNER_TOKEN gates owner-only endpoints (decisions, kill, configuration, watchlists, alert rules, refresh and F&O review). With no token, local writes are open. Verify every added mutation has server-side owner guard. |
| Owner session | Existing /owner token flow uses 303 redirect and a 30-day HttpOnly SameSite=Lax cookie; Secure is set for HTTPS as seen by the request/proxy. X-Owner-Token header or query token is also accepted. Avoid query tokens in normal automation/logs; do not expose them in screenshots. |
| Admin traffic | DD_ADMIN_TOKEN protects the summary; keep separate from owner and provider keys. |
| Public reads | Market reads, stream, chat/research and selected beta/alert reads are not per-user isolated. Review exposure of contact/config/derived data before any broadened access. |
| Provider/alert secrets | Environment and ignored local runtime state; rotate compromised keys. No tokens, customer contact details, raw account or personal records in PRs/logs/tests. |
| Trading | Pipeline defaults to PaperBroker, including if the mode setting is changed; no live order adapter is present. Paper-only supported scope; risk veto, owner approval and kill switch stay enforced. No live path without explicit gated release. |

Before a public/paid production rollout: validate TLS, owner token and deny paths, CSRF/session design as applicable, per-user identity/authorization, public endpoint rate/cost limits, redacted logging, contact-data consent/retention, backup/restore and threat model. Review provider rights and regulatory readiness against authoritative sources when implementing live integrations. Do not claim audit or compliance certification from this checklist.

Security bug reports should omit secrets and personal identifiers; send privately to the repository maintainer. If credentials are exposed, revoke them first, preserve evidence, assess impact and fix rather than merely removing the commit.

Owner lock is not public-user authentication: `/research/run` and `/agent/chat` remain public and may consume external model credits. The waitlist/alert contact read surfaces need privacy review, and query-token acceptance is leak-prone. These are documented gaps, not resolved by this docs PR. Use [API](API.md) and current route decorators for exact coverage.
