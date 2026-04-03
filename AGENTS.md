# AGENTS.md

## Behavioral Rules

- Do not add `Co-Authored-By: Claude` or any Claude attribution to git commits.

## What This Repo Is

Self-hosted cBioPortal v7 (ClickHouse-only) deployment using Docker Compose overlays and Ansible orchestration.

## Compose Architecture

The stack is built from composable overlays selected via `COMPOSE_FILE` in `.env`:

- `compose.yml` — core stack (cbioportal, mysql, clickhouse, session, mongo, importer)
- `genome-nexus.yml` — variant annotation overlay (Genome Nexus + local VEP)
- `oncokb.yml` — oncogene annotation overlay (OncoKB + Cancer Hotspots + OncoTree)
- `oidc.yml` — OIDC authentication overlay (external Keycloak)
- `customizations/*.yml` — site-specific overlays (landing page, custom tabs)

### How overlays work

`COMPOSE_FILE` in `.env` is a colon-separated list of compose files. Docker Compose merges them in order. Root-level overlays are standard integrations; `customizations/` overlays are site-specific:

```
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:customizations/landing-page.yml
```

Once set, `docker compose up -d` / `docker compose down` just work — no `-f` flags needed. Ansible playbooks also respect `COMPOSE_FILE` by default (override with `-e include_*=true` flags).

## Key Constraints

- **OncoKB versions pinned** to `oncokb:3.20.3` + `oncokb-transcript:0.9.4` + `mysql:5.7`. Do not upgrade without a DB schema migration plan.
- **VEP approach**: MySQL Ensembl core image (`genomenexus/homo-sapiens-core-112-37`), not file-based VEP cache.
- **Import pipeline**: Studies load into MySQL first via `metaImport.py`, then ClickHouse importer syncs. Always re-import after upgrading the cBioPortal image.
- **cBioPortal entrypoint is bypassed** (`entrypoint: []` in compose.yml) because the default entrypoint runs `mysqladmin ping` against the datasource URL, which is a ClickHouse JDBC URL in v7.
- **`allSampleCount: 1`** on the homepage is a known cosmetic issue — the legacy `/api/studies` endpoint hardcodes this in v7. `/api/column-store/studies` returns correct counts.

## File Layout

| Path | Notes |
|---|---|
| `compose.yml` | Core stack |
| `genome-nexus.yml` | Genome Nexus overlay |
| `oncokb.yml` | OncoKB overlay |
| `oidc.yml` | OIDC overlay |
| `.env.example` | Template — copy to `.env` and fill in credentials |
| `config/` | Service configuration (init.sh generates application.properties) |
| `data/` | Reference data — fetched on demand, never committed |
| `study/` | Study data — fetched on demand, never committed |
| `deploy/` | Ansible playbooks, inventory, group_vars |
| `scripts/` | Utility scripts (data fetching, token generation) |
| `customizations/` | Site-specific overlays and assets (landing page, custom tabs) |

## Network

All services share a single `cbio-net` bridge network.
