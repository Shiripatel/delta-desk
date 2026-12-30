# Delta Desk

[![CI](https://github.com/Shiripatel/delta-desk/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Shiripatel/delta-desk/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB)](pyproject.toml)
[![Source available](https://img.shields.io/badge/license-source%20available-525866)](LICENSE)

**Screen Indian equities, backtest a trading rule and inspect simulated options trades in one local dashboard.** The default demo uses synthetic prices and a paper broker. You can try it without a brokerage account or API keys.

[Quick start](#quick-start) · [First contribution](CONTRIBUTING.md) · [Developer reference](docs/DEVELOPMENT.md) · [Report a bug](https://github.com/Shiripatel/delta-desk/issues/new/choose)

![Sniper showing a NIFTY candlestick chart, a simulated options spread and risk limits](docs/images/sniper.png)

*Sniper in paper mode with synthetic data. The chart shows where an order was considered. The order panel shows that it expired.*

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git. From a new terminal, run

```sh
git clone https://github.com/Shiripatel/delta-desk.git
cd delta-desk
uv sync --locked --group dev
uv run deltadesk serve
```

Open [localhost:8000](http://127.0.0.1:8000/). Leave the terminal running and press Ctrl+C to stop. For the synthetic demo, start with a fresh clone and skip the optional `.env` file. News and other external resources may still need internet access.

## Try one stock from screen to backtest

1. Open **Screener**, choose NIFTY 50 and search for `INFY`.
2. Choose **Quant** in the Infosys row. Run the default 10-day and 30-day moving averages, then change the cost per side.
3. Compare the two return curves and inspect individual entries and exits. The strategy uses the previous close to decide whether to trade at the next open.

Synthetic ranking data and chart bars come from separate generators. Use the demo to explore the workflow. Its results do not measure historical investment performance.

## Explore the desk

| Page | What you can inspect |
| --- | --- |
| [Market radar](web/pages/home.html) | Index breadth, momentum scores and how the ranking rule is calculated |
| [Heatmap](web/pages/heatmap.html) | Index weights, sector groups and returns over different periods |
| [News](web/pages/news.html) | Headlines, linked instruments and the rules behind impact labels |
| [Screener](web/pages/screener.html) | Sector, score, return and volatility filters with sortable results |
| [Quant](web/pages/quant.html) | A long-or-cash strategy, buy-and-hold comparison, drawdown and simulated trades |
| [Sniper](web/pages/sniper.html) | Agent votes, risk checks, executions, open and closed positions, and P&L |
| [Analysis](web/pages/analysis.html) | Price history, technical indicators and financial statements when available |

## Contribute

[Pick a starter task](CONTRIBUTING.md#starter-tasks), [report a bug](https://github.com/Shiripatel/delta-desk/issues/new/choose) or [propose a feature](https://github.com/Shiripatel/delta-desk/issues/new/choose). A useful first report includes a symbol, timeframe and steps someone can repeat on the synthetic feed.

Read the [contribution guide](CONTRIBUTING.md) and [code of conduct](CODE_OF_CONDUCT.md) before submitting changes. Please report vulnerabilities [privately](SECURITY.md).

## Data and safety

- **Paper trading only.** The default account and orders are simulated. Restarting the server starts a new paper session.
- **Data sources.** Optional Yahoo data may be delayed or incomplete. Scores and news impact labels use rules. See [data sources and limitations](docs/DEVELOPMENT.md#data).
- **Local use.** Keep the server on loopback. Read endpoints and the event stream can expose account data if you make the server public. See the [security policy](SECURITY.md).
- Delta Desk is experimental software. Nothing here is investment advice.

## License

Copyright © 2026 Shirish Patel. Delta Desk is **source-available** under a [custom license](LICENSE). It permits personal, non-commercial use and forks for contributing back to this project. Independent redistribution, product reuse and commercial use require written permission.

[TradingView Lightweight Charts](https://www.tradingview.com/lightweight-charts/) is available under the [Apache License 2.0](web/static/vendor/lightweight-charts.LICENSE.txt). See the [upstream notice](web/static/vendor/lightweight-charts.NOTICE.txt). Third-party components and data remain subject to their own terms.
