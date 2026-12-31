# Delta Desk living documentation

**Baseline reviewed:** 31 December 2026 • application commit `f1e0195`. This is a source review, not a new runtime test or product-owner approval. Use [DOCUMENTATION.md](DOCUMENTATION.md) to navigate the 15 areas. Historical decisions and target-state requirements remain clearly distinguished from implemented features.

## Daily routine

- Start a task by reading the shared [AGENTS.md](../AGENTS.md), PRD, relevant design or architecture, and the actual source/structural [inventory](CODE-INVENTORY.md).
- Define the approved requirement, smallest change, acceptance scenarios, security/data implications and any unresolved assumptions before coding.
- During the task change the canonical docs when behavior changes. If a prior document conflicts with source, correct it and explain the change; do not create a competing specification.
- Before PR, regenerate `python3 tools/check_docs.py --write` if routes, configuration, contracts, page routes or test files changed. Review the generated diff. Run `python3 tools/check_docs.py` and relevant runtime tests. CI runs the same structural check on PRs.
- Capture the reviewed code commit, actual test outcomes/limitations and dated status/implementation entry for material changes. No manual timestamp-only refresh; verify the claims, and leave proposed features clearly labelled.
- At the start of a new milestone, compare all 15 areas against current source and open gaps. Keep requirements product-owner reviewed; do not infer approval from repository state.

## What to update (one canonical reference per area)

| Trigger | Documentation impact |
|---|---|
| New feature, scope or acceptance change | PRD, BRD/feature register, roadmap; QA acceptance |
| Route, request/response, UI flow | API, Design, architecture as appropriate; regenerate inventory |
| Model, migration, persisted record or retention changes | Database/data model, security, recovery/setup; inventory |
| Agent logic, prompts/provider, tools or guardrails | Architecture/plan and research/agent contracts, integrations, QA and security; inventory if interfaces change |
| New identity/authorization/data boundary | Security, API, test-denial cases and release gates |
| Environment/dependency/deployment | Setup, integrations, debugging, architecture/deployment; inventory for settings |
| New or fixed test/module | QA baseline and inventory; record exact executed tests and results |
| R&D only | Document hypothesis, synthetic/reproducible data, baseline, measured result, limitations and promotion conditions; never mark as shipped |

## Automated structural guard

The root script uses only Python stdlib, parses static source without application imports or secrets, verifies 15 canonical index links, and compares the generated inventory exactly. It records route declarations, page routes and typed contracts, configuration **names only**, and test file presence. This deliberately catches structural drift; it cannot verify semantic correctness, role enforcement, model results, current market or provider access, regulatory compliance or test execution. The PR author and reviewer remain responsible for those claims. If CI fails, change the affected canonical reference and regenerate; don't weaken the check.

## Pull request completion record

- Requirement/issue:
- Implementation scope and current versus planned:
- Manual docs consulted/changed (or reason no behavioral documentation changes are needed):
- Structural inventory changed? (yes/no, check output):
- Exact tests and outcomes; skipped/unverified scenarios:
- Security/data/provider impact and limitations:
- Follow-up and release gate:

No credentials, confidential evidence, real contact data or customer information in the record.
