# Delta Desk authentication and security

**Current boundary: private beta / paper mode, source-available repository.** See [ARCHITECTURE.md](ARCHITECTURE.md), [BRD.md](BRD.md) and route implementation. The owner token is not a customer IAM system.

| Boundary | Current mechanism and limitation |
|---|---|
| Owner writes | DD_OWNER_TOKEN gates owner-only endpoints (decisions, kill, configuration, watchlists, alert rules, refresh and F&O review). With no token, local writes are open. Verify every added mutation has server-side owner guard. |
| Owner session | Existing /owner token flow and HttpOnly cookie, or X-Owner-Token header. Avoid query tokens in normal automation/logs; do not expose them in screenshots. |
| Admin traffic | DD_ADMIN_TOKEN protects the summary; keep separate from owner and provider keys. |
| Public reads | Market reads, stream, chat/research and selected beta/alert reads are not per-user isolated. Review exposure of contact/config/derived data before any broadened access. |
| Provider/alert secrets | Environment and ignored local runtime state; rotate compromised keys. No tokens, customer contact details, raw account or personal records in PRs/logs/tests. |
| Trading | Paper broker only in supported workflow; risk veto, owner approval and kill switch stay enforced. No live path without explicit gated release. |

Before a public/paid production rollout: validate TLS, owner token and deny paths, CSRF/session design as applicable, per-user identity/authorization, public endpoint rate/cost limits, redacted logging, contact-data consent/retention, backup/restore and threat model. Review provider rights and regulatory readiness against authoritative sources when implementing live integrations. Do not claim audit or compliance certification from this checklist.

Security bug reports should omit secrets and personal identifiers; send privately to the repository maintainer. If credentials are exposed, revoke them first, preserve evidence, assess impact and fix rather than merely removing the commit.
