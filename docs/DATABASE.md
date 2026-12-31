# Delta Desk data model and persistence

The current application is a single Python service with typed, in-process agent contracts in [schemas.py](../deltadesk/schemas.py), not a fully relational, multi-user trading database. [ARCHITECTURE.md](ARCHITECTURE.md) is the system reference.

| Current state | Storage / ownership |
|---|---|
| Instrument, Tick, Bar, Snapshot, DayPlan, Trigger, CandidateTrade, RiskVerdict, Decision, Fill, Position, OrderState, CycleReport | Pydantic typed pipeline and in-process bus/paper broker; do not imply durable trading journal or replay. |
| Watchlists | Environment-local shared data/watchlist.json, managed by watchlist.py; no multi-user isolation. |
| Research runs | data/research.json by default (DD_RESEARCH_STORE override); retained recent runs and cached identical requests per research.py. |
| F&O list | data/fo_list.json, with bundled fo_seed.json fallback; records changes and refresh metadata. |
| Sniper configuration | data/sniper.json (DD_SNIPER_CFG override). |
| Beta waitlist | data/waitlist.jsonl or optional PostgreSQL waitlist via DATABASE_URL. This is not an account/trades database. |
| Alert rules / log, traffic, cached market data | Runtime files under data/; access and retention require review before public or multi-user scale. |

Runtime files are intentionally ignored by Git. Protect backup, restore, retention and permissions for contact information, tokens and private research state. Use temporary directories and synthetic fixtures in tests. Do not wipe files to hide a defect.

Target persistence (proposed in [PLAN](PLAN.md) and [ROADMAP](ROADMAP.md)): recorded ticks with replay, structured decision/fill/outcome journal, then per-user data with authorization. Before adoption define IDs, time zone/timestamps, schema/migration, consistency, concurrency, retention and recovery. Verify restart behavior and data isolation; do not claim scalability based on a JSON prototype.

## Current contract facts

See [source inventory](CODE-INVENTORY.md) for Pydantic contracts/settings and actual routes. The default Pipeline's decision dict, bus and PaperBroker state are process-local; restart resets the paper session. `DD_FEED=replay` is listed in Settings but no feed factory implementation exists. A waitlist PostgreSQL table is not a trading journal or tenant database. The durable research store retains the last 40 runs; repeated matching runs within 600 seconds may reuse an existing result; at most three run at once. Treat research results and client contact details as sensitive runtime data.
