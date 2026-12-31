# Delta Desk testing and QA

## Current automated gates

- From repository root: uv sync --group dev, uv run ruff check ., uv run pytest -q.
- [CI](../.github/workflows/ci.yml) also extracts inline page scripts and runs node --check. For changed shared JS run node --check on each affected script. Include the [backtest test](../tests/backtest.test.mjs) with node --test tests/backtest.test.mjs for backtest changes.
- Run the [page harness](../tools/page_harness.js) against a disposable running server where appropriate; inspect its invocation/options before use.

## Acceptance matrix

| Area | Coverage |
|---|---|
| Providers and analytics | Synthetic feed, malformed/stale/missing data, no external credentials; NSE symbols/timeframe, numerical/option contracts, deterministic output. |
| Sniper pipeline | Risk veto, confluence including opposing votes, cooldown, approval/reject, paper fills, kill switch and owner denial. Never test by placing live orders. |
| Research, news and AI | Scripted model responses, tools/fallback, risk constraints after model judgment, source and timestamp labels, failure and cached/reused results. |
| Backtest / ranking | No future leakage; signal/next-open rule, costs and sample size stated, baseline, adverse outcomes visible. |
| API / persistence | Request validation, missing data, owner-token denial, shared-state limits, restart expectations and temp data fixtures. |
| Web | Route/nav consistency, charts at narrow/wide sizes and all themes, keyboard, loading/error/empty, no stale or mislabelled source. |

Tests live under [tests/](../tests/) and mirror package features. Record commit, environment, exact commands/result, manual cases, failures and skipped checks. Live market/provider testing requires a separate observed run and cannot be inferred from synthetic tests. File-backed persistence, privacy and regulatory/live readiness require separate acceptance before release.

## Routine checks and reported evidence

Last application handoff (31 Dec) reports 64 pytest passes for the earlier implementation session; that is historical, not a fresh result for this documentation refresh. During routine development run `uv run pytest -q`, `uv run ruff check .`, `node --test tests/backtest.test.mjs`; add targeted test file(s) from [code inventory](CODE-INVENTORY.md). Run `python3 tools/check_docs.py` for structure; it cannot verify financial correctness, live feed access, legal readiness, or browser behavior.
