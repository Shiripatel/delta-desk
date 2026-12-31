# Delta Desk — coding agent instructions

Applies to Codex, Claude Code and all coding assistants working in this repository.

## Before implementation

- Read [the documentation index](docs/DOCUMENTATION.md), [STATUS.md](docs/STATUS.md) (handoff and latest state), [PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [plan](docs/PLAN.md) and relevant guides. Distinguish rules, synthetic/delayed data, live integrations and unimplemented target state.
- Inspect code, Git status and existing tests. Branch from main on an isolated feature/fix branch; preserve other people's changes. One deliverable per PR. Describe acceptance criteria and risks; get approval before architectural, data-provider, live-trading, or product-direction changes.
- Research experiments must be separated from production and use synthetic or authorized, reproducible data. Compare against an explicit baseline; record data leakage, assumptions and limitations before proposing adoption.

## Non-negotiable rules

- Paper trading only. Preserve typed Pydantic contracts, confluence, strategy and deterministic risk vetoes, owner approval and kill switch. Never create a live order route, bypass the risk agent or soften existing controls without a separate, explicit, reviewed release decision.
- Label simulated, delayed, computed, LLM and rules outputs honestly. Avoid unsupported performance claims and guard against lookahead, stale data, biased samples and invented sources. Keep investment/legal disclaimers and never confuse research ratings with executable trades.
- Read [design](docs/DESIGN.md) and the [design skill](.claude/skills/delta-desk-design/SKILL.md) for every UI change. Reuse shared tokens, components and nav; do not clone a competitor interface.
- Keep secrets and runtime data out of Git. No personal customer records, keys, account tokens or private data in fixtures, telemetry or prompts. Protect every owner-only mutation on the server; never replace error handling with silent fake success.
- Avoid unnecessary dependencies. Keep provider selection, network failure, caching and fallback explicit. Test offline with synthetic feeds or fake model responses.

## Before opening a pull request

Read [documentation maintenance](docs/DOCS-MAINTENANCE.md), update routes/contracts and regenerate `python3 tools/check_docs.py --write` when applicable; run `python3 tools/check_docs.py`. Run the checks in [TESTING-QA.md](docs/TESTING-QA.md); report exact commands, pass/fail and anything skipped. Update affected API/data/design/security docs and append a dated handoff to STATUS.md for behavior changes. Provide requirement, screenshots for UI changes, test evidence and remaining gaps. Do not merge or deploy without maintainer direction.
