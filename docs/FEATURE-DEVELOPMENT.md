# Delta Desk feature development

Follow [AGENTS.md](../AGENTS.md), the approved [BRD](BRD.md) and [roadmap](ROADMAP.md).

1. Define the smallest user workflow, data/source contract, owner/read/write authorization, acceptance and out-of-scope behavior. For research/indicators, define timestamps, data coverage, baseline, fees/slippage assumptions and future-leakage risk.
2. Trace existing code before edits: market service/provider and cache, typed schema/agent or analytics, FastAPI route, shared web helpers, relevant tests.
3. Keep calculations deterministic and typed. Provider code handles stale, missing and failing source data; never replace it with fabricated live values. When adding or changing research tools, validate arguments, preserve provenance, fallback and risk overrides.
4. For sniper changes preserve risk vetoes, human approval, cooldown and paper-only broker constraints; negative tests must prove controls cannot be bypassed.
5. For UI changes use [Design](DESIGN.md) and shared scale/navigation. Provide a meaningful loading/empty/error state and labels for rules, synthetic or delayed data.
6. Test offline with fake feeds/models and temporary data; update request/response map, persistence/security notes and STATUS when affected. Log a separate result for any authorized real-feed verification.
7. Submit one PR with requirement/acceptance links, tests, screenshots where relevant, trade-offs and open limitations. No live routing, new paid provider or secret in a documentation or research PR.

## Documentation as a deliverable

Use [maintenance matrix](DOCS-MAINTENANCE.md) and [code inventory](CODE-INVENTORY.md). Run `python3 tools/check_docs.py --write` after changing decorated routes, page mapping, contract fields, config or tests; update the corresponding human-readable API/design/data/security spec together. Do not amend the generated file manually or use a green docs check as a substitute for testing.
