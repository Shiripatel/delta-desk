# Delta Desk project implementation

[PLAN.md](PLAN.md) sets out product and engineering phases; [ROADMAP.md](ROADMAP.md) lists work items; [STATUS.md](STATUS.md) is the current handoff. Do not reset those plans or mark historical items done without evidence.

| Stage | Scope | Exit criteria |
|---|---|---|
| Baseline | Current markets, technicals, research, paper pipeline and shared UI | Record current commit/CI and demo using synthetic mode. |
| Data reliability | Provider adapters, F&O refresh, freshness, robust fallback | Deterministic tested failures and source labels; real feed verification separately. |
| Persistence and measurement | Recorder/replay, journal, calibration and reproducible research | No lookahead, evidence-based baseline and restart/restore checks. |
| Product hardening | Role/access, request costs, deployment, sensitive contact data and UX | Owner boundary, rate limiting/privacy/recovery reviewed; all claimed states verified. |
| Live readiness (not authorized by this guide) | Broker, regulatory/compliance, account, risk and execution release decisions | Separate product approval, documented compliance/broker verification, staged validation. Do not switch to live in an ordinary feature PR. |

Each deliverable links a BRD or roadmap item, has a focused branch, owner, acceptance checks and known limitations. Finish with lint, tests, UI checks if relevant and updated handoff. An experiment proposal must include hypothesis, inputs/rights, baseline, bias risk, metrics and reproducibility; no promotional performance claims without evidence.
