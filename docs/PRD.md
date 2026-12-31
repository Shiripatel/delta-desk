# Delta Desk product requirements

Baseline • 31 December 2026. [BRD.md](BRD.md) is the full business specification (draft for review); this product guide defines the acceptance view, not new approved requirements. [STATUS.md](STATUS.md) records shipped work and unresolved items.

Delta Desk is an agentic research and paper-trading desk for Indian markets. Its users discover securities, understand market context, compare research and test disciplined F&O decisions without assuming a signal is investment advice or a guarantee.

| Workflow | Acceptance |
|---|---|
| Market discovery | Home, heatmap and screener load the appropriate market universe with source/time/freshness and meaningful empty/error states; users navigate to the security. |
| Analysis and technicals | Fundamentals, indicators, timeframes, support/resistance and patterns are clearly distinguished from price data; the Technical page can select the F&O list and symbol. |
| News and agent chat | Show source evidence plus relevant caveats; differentiate rules from model outputs and stale/missing data. Avoid invented citations. |
| Quant and research | Backtests use past-only signals and next-open fills; explain sample/cost assumptions. Run and compare typed research reports; show each team's distinct decision scale, sources and risk-adjusted outcome. |
| Sniper (paper only) | Typed feed/plan/monitor/confluence/strategy/risk decision with vetoes, manual approval by default, paper execution, state and kill switch. No real order placement. |
| Beta and operations | Clearly separate public read views and owner-protected actions; no customer accounts or scalable per-user data represented as shipped. |

Track source latency, error rates, data coverage, historical performance relative to a baseline, out-of-sample and cost assumptions, risk-control false positives/negatives, research factuality and paper execution integrity. Establish actual baselines before claiming quality gains. Live execution, account isolation, production-grade persistence and regulatory/broker readiness remain explicit gates in BRD/roadmap, not current capabilities.
