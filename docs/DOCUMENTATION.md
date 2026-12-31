# Delta Desk documentation index

Source-reviewed baseline • 31 December 2026 • application commit `f1e0195`. Start with the [code inventory](CODE-INVENTORY.md) and [documentation maintenance](DOCS-MAINTENANCE.md). This links the 15 engineering areas needed for AI-assisted development. Existing BRD, architecture, build plan, roadmap and handoff remain authoritative for their topics. The code is the source for implemented behavior. [STATUS.md](STATUS.md) records the latest changes; historical or planned features must be clearly labelled.

| # | Documentation area | Canonical entry point | Supporting references |
|---|---|---|---|
| 1 | Product requirements | [PRD](PRD.md) | [BRD](BRD.md) |
| 2 | UI/UX design | [Design](DESIGN.md) | [Design skill](../.claude/skills/delta-desk-design/SKILL.md), [UX review](UX_REVIEW.md) |
| 3 | Architecture | [Architecture](ARCHITECTURE.md) | [Build plan](PLAN.md) |
| 4 | Database | [Database and storage](DATABASE.md) | [Schemas](../deltadesk/schemas.py) |
| 5 | API | [API](API.md) | [FastAPI routes](../deltadesk/server/app.py) |
| 6 | Coding agent rules | [AGENTS.md](../AGENTS.md) | [CLAUDE.md](../CLAUDE.md) |
| 7 | Project README | [README](../README.md) | [Status](STATUS.md) |
| 8 | Project implementation | [Implementation](PROJECT-IMPLEMENTATION.md) | [Plan](PLAN.md), [roadmap](ROADMAP.md) |
| 9 | Setup | [Setup](SETUP.md) | [Environment example](../.env.example) |
| 10 | Feature development | [Feature development](FEATURE-DEVELOPMENT.md) | [CI](../.github/workflows/ci.yml) |
| 11 | Authentication and security | [Security](SECURITY.md) | [Architecture](ARCHITECTURE.md) |
| 12 | MCP connections | [MCP connection](MCP-CONNECTION.md) | [Research tools](../deltadesk/markets/research.py) |
| 13 | Integrations | [Integrations](INTEGRATIONS.md) | [Environment example](../.env.example) |
| 14 | Testing and QA | [Testing and QA](TESTING-QA.md) | [Tests](../tests/) |
| 15 | Debugging | [Debugging](DEBUGGING.md) | [Handoff](STATUS.md) |

When documents disagree, inspect the code and recent STATUS entry, record the conflict and obtain approval for a new product/architecture decision. Update the source document rather than copying large sections into new files. Research is not a release; paper trading remains the default and only supported operational scope.
