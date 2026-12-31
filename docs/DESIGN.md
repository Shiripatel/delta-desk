# Delta Desk design and UX guide

Core references: [design skill](../.claude/skills/delta-desk-design/SKILL.md), [design.css](../web/static/css/design.css), [nav.js](../web/static/js/nav.js) and [UX review](UX_REVIEW.md). Some older skill examples are historical: use the latest 31 December STATUS and actual shared CSS/nav as the source for current tokens/routes, not an old example.

## Current design rules

- One shared visual system and page shell. Reuse CSS tokens; font scale --fs-1..7 (12–30 px), spacing --sp-1..10 on a 4px grid, --control-h, shared table-cell padding. Use current weights, no per-page table overrides, no tiny uppercase labels.
- Current main navigation: Home, Heatmap, News, Quant, Screener, Technical, Sniper; the Watchlist is parked. Use established mobile navigation and search, not an independent page header.
- Calm, dense, readable financial interfaces: signed values, consistent Indian number formatting, labels as well as color, tabular numeric alignment, readable axes and explicit source/time. Charts and research teams must expose actual numbers and evidence, not purely decoration.
- Reuse helpers in common.js, nav.js, ui.js, ai.js and the shared chart library. Avoid adding a framework or duplicate CSS. Preserve accessible focus, keyboard activation and error/empty/loading states.
- Distinguish computed/estimated/synthetic/delayed and model/rules output. Keep paper-only and no-investment-advice copy.

Acceptance: test all maintained themes, narrow (~400px) and wide views; check nav and search consistency, table overflow, readable text and charts, source labels, research comparability and owner-locked actions. Run server route tests, page script syntax and runtime smoke where applicable. Do not reproduce a specific competitor's interface.
