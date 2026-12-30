# Contributing to Delta Desk

A reproducible bug report, a test that catches a regression or a clearer explanation of a calculation can all be useful first contributions.

## Before you start

Read the [license](LICENSE) and [code of conduct](CODE_OF_CONDUCT.md). Delta Desk is source-available. You may fork and modify this code for the purpose of submitting changes to this project. You keep ownership of your original work and grant the project permissions described in the license. Only submit work you have the right to contribute.

Use [Issues](https://github.com/Shiripatel/delta-desk/issues) to check for existing work. For a larger change, describe the problem and a proposed test before investing time in implementation. Follow [SECURITY.md](SECURITY.md) for sensitive reports.

## Starter tasks

These are suggested starting points. Check the current code and open issues for recent work.

| Task | Where to start | How to check it |
| --- | --- | --- |
| Test an equal moving average after an entry | [Backtest tests](tests/backtest.test.mjs) | Use a short, deterministic price series. Check the position closes at the following open when the averages become equal. |
| Make the selected Screener sort audible | [Screener](web/static/js/screener.js) | Announce the active column and direction after a keyboard sort. Confirm the result count is still announced. |
| Add an example of a partial close | [Developer reference](docs/DEVELOPMENT.md) | Show a synthetic fill that reduces a position. Explain the remaining quantity and realised P&L with arithmetic that a reader can verify. |

## Set up a fork

Use GitHub’s **Fork** button, then replace `YOUR-USERNAME` below with your GitHub username. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Node.js 22.18 or newer](https://nodejs.org/). Node is used for JavaScript checks. The dashboard runs without an npm install.

```sh
git clone https://github.com/YOUR-USERNAME/delta-desk.git
cd delta-desk
git remote add upstream https://github.com/Shiripatel/delta-desk.git
git switch -c fix/describe-the-change
uv sync --locked --group dev
uv run deltadesk serve
```

Visit [localhost:8000](http://127.0.0.1:8000/). A fresh clone uses the synthetic feed and paper broker. Leave broker keys, messaging integrations and payment credentials out of your test environment. Use another terminal to run checks.

## Check your changes

```sh
uv run ruff check .
uv run pytest -q
node --test tests/backtest.test.mjs
git diff --check
```

- **Python** — add a regression test for the behaviour you changed. Synthetic feeds and fixtures let reviewers reproduce the result without a paid account.
- **Quant** — specify when a signal becomes known, when the trade fills and how costs affect both curves. Use deterministic bars.
- **Interface** — use [shared styles](web/static/css/design.css). Check the affected controls with a keyboard, at a phone width and on desktop. Try Mist, White and Ink.
- **Market data** — label the source and delay. Include an empty or unavailable-data case. Keep proprietary datasets and real account information out of fixtures.

See the [developer reference](docs/DEVELOPMENT.md) for the project layout, configuration and deployment details.

## Send a pull request

1. Keep the change focused. Review `git status` and stage only the files you intended to change.
2. Inspect `git diff --cached`. Remove secrets, runtime state and private screenshots.
3. Commit and push your branch to your fork using `git push -u origin HEAD`.
4. Open a pull request against `Shiripatel/delta-desk:main`. Link the issue, give reproduction steps and list the checks you ran. For visual changes, attach before and after screenshots with synthetic data.
5. Respond to review comments on the same branch. The maintainer reviews changes before merging.
