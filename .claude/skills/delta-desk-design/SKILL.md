---
name: delta-desk-design
description: Delta Desk's shared page, navigation, visual token and data-label rules. Read before changing any page, chart, table, or header.
---

# Delta Desk design system

Source-reviewed 31 December 2026 against application commit f1e0195. The actual shared [design.css](../../../web/static/css/design.css), [nav.js](../../../web/static/js/nav.js), [server PAGE_ROUTES](../../../deltadesk/server/app.py) and [design guide](../../../docs/DESIGN.md) are authoritative. Older visual experiments are historical (see [UX review](../../../docs/UX_REVIEW.md)).

## Navigation and page map

| Route | HTML | Role |
|---|---|---|
| / | home.html | Home: market overview, AI radar and ranking |
| /heatmap | heatmap.html | Heatmap and index/sector context |
| /news | news.html | News wire and impact |
| /quant | quant.html | Quant backtest and Research teams (using `?view=research`) |
| /screener | screener.html | Filter ranked universe |
| /technical | technical.html | F&O list, selected symbol/timeframe, factor panels, pivots, candles and patterns |
| /sniper | sniper.html | Paper decision/monitor chart and blotter |
| /analysis | analysis.html | Security fundamentals; Technical tab routes to Technical |
| /quant/compare | compare.html | Compare prior research reports |
| /watchlist | watchlist.html | Parked; no top navigation link |
| /beta, /legal | beta.html, legal.html | Beta and legal |

Top-level nav must be Home · Heatmap · News · Quant · Screener · Technical · Sniper in that order. Mobile bottom bar is Home · Quant · Search · News · More; More links Screener, Technical, Heatmap, Sniper, Beta & alerts, Legal. Legacy /research redirects to Quant; do not add a dead research.html reference. Preserve global search (Ctrl K or /), sticky index ticker, theme, shared footer and clear active state.

## Shared scale (current)

- Typography: `--fs-1..7` = 12, 13, 14, 16, 18, 24, 30 px; weights 400/500/600; body Inter-based sans, display Host Grotesk fallback; monospace for code/logs; tabular `.num` for data. No competing per-page type scale.
- Spacing: defined `--sp-1,2,3,4,5,6,8,10` on 4px grid, plus responsive gutter/space/section-gap tokens. Control height 36px; table padding `--cell-y`/ `--cell-x` = 10/16px. Shared radius and focus styles.
- Themes: Mist (default light), White and Ink (dark); old Paper and Midnight choices are remapped to Mist in nav.js. System preference can select Ink when no choice is stored. Validate every maintained theme, never hard-code page palette.
- Semantic data: --good, --bad, --warn; label/sign as well as color; --s1/--s2 for two series, shared heatmap ramp and color-safe mode. Accent for navigation/action, not numerical meaning. Use shared table header, card and status styling.
- Use sentence-case short labels and existing focus/keyboard styling. Avoid unnecessary text, badges or decorative section numbers.

## UI implementation

Load design.css first, then the relevant existing ai.css/markets.css styles and minimal scoped rules. Use common.js, ui.js, nav.js, ai.js, shared chart library and existing helpers. Do not restyle the header, table, tokens or navigation page by page. Reuse the shared dashboard layout; tables scroll internally on narrow screens. Stock symbols navigate to the appropriate analysis/technical view. Preserve data source, freshness and synthetic/delayed/computed/rules/model labels.

Research reports keep the team decision scale distinct, show final risk-adjusted result and source details, and render saved comparisons without launching new calls. Sniper is paper only: clear risk/veto/manual state, controls and kill switch. Maintain the footer investment disclaimer. Do not copy a competitor's interface; use UX principles only.

## Review before commit

- Run `uv run pytest tests/test_server.py` and `node --check` on changed shared and inline scripts; see [testing and QA](../../../docs/TESTING-QA.md).
- Check Mist/White/Ink, keyboard focus, ~400px mobile, wide layout, tables/charts and meaningful loading/empty/error states.
- Check route/nav consistency, compare labels, source timestamps and paper-only state. Record verified screens and limitations; do not claim a browser check if not run.
