# Delta Desk local setup

Prerequisites: Git, Python 3.12+, uv and Node.js (for page-script checks). Dependencies and optional broker extras are in [pyproject.toml](../pyproject.toml). Read [README](../README.md#run-it) and [.env.example](../.env.example).

1. From repository root run uv sync --group dev. Copy .env.example to .env locally. Do not commit secrets or runtime files.
2. For fully local paper testing, explicitly set DD_FEED=synthetic, DD_QUOTES=synthetic, DD_MODE=paper, DD_AUTO_APPROVE=false and DD_LLM=none. The example file can choose Yahoo quotes, so set both feed and quote provider. Leave model, broker and notifier keys empty unless testing an approved integration.
3. Run uv run deltadesk serve --port 8000; open http://127.0.0.1:8000 and check /healthz and /markets/source. Confirm synthetic/ paper state in the UI. For terminal smoke use uv run deltadesk run --fast (synthetic paper).
4. Run uv run ruff check . and uv run pytest -q. See [QA](TESTING-QA.md) for UI and script checks.
5. To test a supported provider, install its optional dependency and use the documented local login/config flow; verify source and timestamp. Do not enable live order placement.

For deployment, reference [Architecture](ARCHITECTURE.md) and [Oracle deployment scripts](../deploy/oracle/). Treat deployment as a separate verified task; target infrastructure is not evidence of provisioning. Public hosts require explicit owner token, protected admin configuration, sensitive-data review and rate limits.

## Repeatable commands

From the repository root (local development only):

- `uv sync --group dev` installs the locked development dependencies.
- `DD_FEED=synthetic DD_QUOTES=synthetic DD_MODE=paper DD_LLM=none uv run deltadesk serve --port 8000` explicitly avoids the Yahoo example configuration and model calls. Synthetic market mode does not by itself guarantee absence of all optional network requests; do not use real contact data.
- `DD_FEED=synthetic DD_MODE=paper uv run deltadesk run --fast --cycles 100` bounds a terminal smoke test.
- `uv run ruff check .`, `uv run pytest -q`, `node --test tests/backtest.test.mjs`, `python3 tools/check_docs.py`.
- `python3 tools/check_docs.py --write` refreshes structural documentation after relevant code changes.

The CLI's actual login command supports Upstox; replay is not implemented and the documented support boundary is PaperBroker. See [configuration inventory](CODE-INVENTORY.md).
