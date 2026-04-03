# cBioPortal - Self-Hosted Docker Compose Deployment

A standalone, fully isolated [cBioPortal](https://www.cbioportal.org/) v7 (ClickHouse-only) deployment using Docker Compose overlays and Ansible orchestration. No external cBioPortal services are required at runtime.

## Architecture

### Core Services (`compose.yml`)

| Service | Image | Description |
|---|---|---|
| cBioPortal | `cbioportal/cbioportal:<v7-tag>` | Main web app (v7, ClickHouse-only mode) |
| ClickHouse | `clickhouse/clickhouse-server:24.10` | Analytical query engine (replaces MySQL for reads) |
| MySQL 8.0 | `mysql:8.0` | Seed/import pipeline database |
| ClickHouse Importer | `cbioportal/clickhouse-importer:latest` | Syncs data from MySQL into ClickHouse |
| Session Service | `cbioportal/session-service:0.6.4` | User sessions and virtual studies |
| MongoDB 4.2 | `mongo:4.2` | Backing store for session service |

### Optional Overlays

| Overlay | File | Description |
|---|---|---|
| Genome Nexus | `genome-nexus.yml` | Variant annotation (GRCh37) with local VEP |
| OncoKB | `oncokb.yml` | Oncogene/tumor suppressor annotation (requires licensed data) |
| Cancer Hotspots | `oncokb.yml` | Variant hotspot annotation |
| OncoTree | `oncokb.yml` | Cancer type taxonomy (served as static API) |
| OIDC | `oidc.yml` | OAuth2 authentication via external Keycloak |

Overlays are selected via the `COMPOSE_FILE` variable in `.env`. By default, `compose.yml`, `genome-nexus.yml`, and `oncokb.yml` are enabled.

### Network

All services share a single `cbio-net` bridge network.

## Prerequisites

- Docker and Docker Compose v2
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

## Quick Start

```bash
# 1. Install Ansible and dependencies
uv sync

# 2. Copy and configure environment variables
cp .env.example .env
# Edit .env — fill in database passwords and image references

# 3. Provision reference data (seed DB, gene panels, oncotree)
cd deploy
uv run ansible-playbook -i inventory/local.yml playbooks/provision-data.yml

# 4. Start the stack (generates config, starts services, waits for healthy)
uv run ansible-playbook -i inventory/local.yml playbooks/start.yml

# 5. Import gene panels (required before studies that reference them)
uv run ansible-playbook -i inventory/local.yml playbooks/import-gene-panels.yml

# 6. Import a study
uv run ansible-playbook -i inventory/local.yml playbooks/import-study.yml \
  -e study_name=lgg_ucsf_2014
```

Access at **http://localhost:8080**.

### Selecting Overlays

The `COMPOSE_FILE` variable in `.env` controls which overlays are loaded. Edit it to match your deployment:

```bash
# Core only (minimal — no annotation services)
COMPOSE_FILE=compose.yml

# Core + annotation services (recommended default)
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml

# Core + annotations + OIDC authentication
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:oidc.yml

# Core + annotations + landing page + custom header tabs + download page
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:customizations/landing-page.yml:customizations/custom-tabs.yml

# Everything (full deployment with all customizations)
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:oidc.yml:customizations/landing-page.yml:customizations/custom-tabs.yml
```

Root-level overlays (`genome-nexus.yml`, `oncokb.yml`, `oidc.yml`) are standard service integrations. Overlays in `customizations/` are site-specific UI customizations.

Once `COMPOSE_FILE` is set, all `docker compose` commands respect it automatically:

```bash
docker compose up -d     # starts whatever COMPOSE_FILE specifies
docker compose down      # stops the same set
docker compose down -v   # stops + removes volumes (full reset)
```

To restart a single container after config changes (e.g. editing `portal-overrides.properties`):

```bash
bash config/init.sh                    # regenerate application.properties
docker restart cbioportal-container    # pick up changes
```

To restart a customization container after HTML changes:

```bash
docker restart landing-page-container
```

Ansible can also override overlays at runtime with `-e` flags:

```bash
uv run ansible-playbook -i inventory/local.yml playbooks/start.yml \
  -e include_oidc=true
```

### Resetting from Scratch

```bash
docker compose down -v
```

## Configuration

### Environment Variables (`.env`)

Copy `.env.example` to `.env` and fill in values. Key variables:

| Variable | Description |
|---|---|
| `COMPOSE_FILE` | Active compose overlays (colon-separated) |
| `DOCKER_IMAGE_CBIOPORTAL` | cBioPortal v7 image tag |
| `DB_MYSQL_*` | MySQL credentials |
| `DB_CLICKHOUSE_*` | ClickHouse credentials |
| `OIDC_*` | Keycloak OIDC settings (for `oidc.yml`) |
| `ONCOKB_*` | OncoKB database images and JWT settings (for `oncokb.yml`) |

### application.properties

Generated automatically by `config/init.sh` (called by `start.yml`). Extracts default properties from the cBioPortal Docker image and rewrites datasource URLs with `.env` credentials.

### Portal Property Overrides (`config/portal-overrides.properties`)

Properties that contain HTML or special characters (which break shell escaping on the command line) go in `config/portal-overrides.properties`. This file is appended to `application.properties` by `config/init.sh`.

To update the **"What's New" sidebar** on the portal homepage, edit the `skin.right_nav.whats_new_blurb` property in this file, then regenerate and restart:

```bash
# Edit config/portal-overrides.properties, then:
bash config/init.sh
docker restart cbioportal-container
```

## Data Provisioning

All reference data is fetched on demand — nothing is stored in git. The `provision-data.yml` playbook handles everything:

| Data | Source | Script |
|---|---|---|
| MySQL schema (`cgds.sql`) | Extracted from cBioPortal Docker image | `data/init.sh` |
| Seed database (`seed.sql.gz`) | [cBioPortal datahub](https://github.com/cBioPortal/datahub) | `data/init.sh` |
| Gene panels | [Public cBioPortal API](https://www.cbioportal.org/api) | `scripts/fetch-gene-panels.py` |
| OncoTree taxonomy | [oncotree.info API](https://oncotree.info/api) | `scripts/update-oncotree.sh` |

## Importing Studies

### Gene Panels

Gene panels must be imported **before** any study that references them:

```bash
cd deploy
uv run ansible-playbook -i inventory/local.yml playbooks/import-gene-panels.yml
```

To fetch panels for a specific study:

```bash
uv run scripts/fetch-gene-panels.py --all-for-study <study_id>
```

### Studies

Studies must be placed in `study/<study_name>/` before import. Download public studies from [cBioPortal datahub](https://github.com/cBioPortal/datahub/tree/master/public):

```bash
# Download a study
git clone --depth 1 https://github.com/cBioPortal/datahub.git /tmp/datahub
cp -r /tmp/datahub/public/<study_id> ./study/

# Import it
cd deploy
uv run ansible-playbook -i inventory/local.yml playbooks/import-study.yml \
  -e study_name=<study_id>
```

### Import Pipeline

Studies load into MySQL first via `metaImport.py`, then the ClickHouse importer syncs the data. The `import-study.yml` playbook handles both steps automatically. Large studies (e.g. `msk_chord_2024` with 25k patients) can take 30-60 minutes.

## Ansible Playbooks

All playbooks are run from the `deploy/` directory.

### Stack Lifecycle

| Playbook | Description |
|---|---|
| `start.yml` | Generate config, download seed data, start stack, wait for healthy |
| `stop.yml` | Stop all services |
| `restart.yml` | Stop and restart all services |

### Data Operations

| Playbook | Description |
|---|---|
| `provision-data.yml` | Download seed data, gene panels, oncotree data |
| `load-seed-data.yml` | Load seed data into MySQL |
| `import-gene-panels.yml` | Import gene panels into MySQL + sync ClickHouse |
| `import-study.yml` | Import a study into MySQL + sync ClickHouse |
| `sync-clickhouse.yml` | Manually trigger MySQL-to-ClickHouse sync |
| `warm-annotation-cache.yml` | Pre-annotate study mutations via Genome Nexus |

### Tests

| Playbook | Description |
|---|---|
| `test-core.yml` | Verify core stack health (MySQL, ClickHouse, session, API) |
| `test-genome-nexus.yml` | Verify Genome Nexus annotation + local VEP |
| `test-oncokb.yml` | Verify OncoKB + Cancer Hotspots health |

## Project Structure

```
.
├── compose.yml                     # Core stack
├── genome-nexus.yml                # Genome Nexus overlay
├── oncokb.yml                      # OncoKB + Cancer Hotspots + OncoTree overlay
├── oidc.yml                        # OIDC authentication overlay
├── .env.example                    # Environment variable template
├── AGENTS.md                       # Agent instructions
├── config/
│   ├── init.sh                     # Generates application.properties
│   ├── clickhouse-users.xml        # ClickHouse tuning
│   ├── oncotree-nginx.conf         # Static OncoTree API config
│   └── ...
├── data/                           # Reference data (fetched on demand, gitignored)
│   └── init.sh                     # Downloads seed data
├── study/                          # Study data (fetched separately, gitignored)
├── scripts/
│   ├── init.sh                     # Master setup script
│   ├── fetch-gene-panels.py        # Fetch gene panels from public API
│   ├── generate-oncokb-token.py    # Generate OncoKB JWT token
│   ├── update-oncotree.sh          # Fetch oncotree taxonomy data
│   ├── merge-study-data.py         # Merge clinical/timeline data into studies
│   └── clickhouse/                 # ClickHouse sync scripts (from upstream)
├── customizations/                 # Site-specific UI customizations
│   ├── README.md                   # Implementation guide
│   ├── landing-page.yml            # Compose overlay: landing page + download data
│   ├── landing-page/               # Landing page assets (HTML, nginx config)
│   ├── custom-tabs.yml             # Compose overlay: inject extra header nav tabs
│   ├── custom-tabs/                # Custom index.html with header tab injection
│   └── download-data/              # Terms-of-access download page
└── deploy/                         # Ansible orchestration
    ├── playbooks/                  # Local playbooks
    ├── playbooks/gcp/              # GCP playbooks (WIP)
    ├── inventory/                  # Local, remote, GCP targets
    └── group_vars/all.yml          # Shared configuration
```

## Customizations

Site-specific UI customizations live in `customizations/` as compose overlays:

| Overlay | What it does |
|---|---|
| `customizations/landing-page.yml` | Adds an nginx container serving a landing page at `/landing` and a download-data page at `/download`. All other routes proxy to cBioPortal. |
| `customizations/custom-tabs.yml` | Replaces the cBioPortal `index.html` to inject extra header nav tabs (e.g. "Download Data" linking to `/download`). |

Enable by adding to `COMPOSE_FILE` in `.env`:

```
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:customizations/landing-page.yml:customizations/custom-tabs.yml
```

### Editing Content

| What to change | File to edit | How to apply |
|---|---|---|
| Landing page HTML | `customizations/landing-page/index.html` | `docker restart landing-page-container` |
| Download data page | `customizations/download-data/index.html` | `docker restart landing-page-container` |
| Header nav tabs | `customizations/custom-tabs/index.html` (see `CUSTOM_HEADER_LINKS`) | `docker compose up -d cbioportal` |
| "What's New" sidebar | `config/portal-overrides.properties` | `bash config/init.sh && docker restart cbioportal-container` |
| Portal title/blurb | `config/portal-overrides.properties` | `bash config/init.sh && docker restart cbioportal-container` |
| Tab visibility | `config/portal-overrides.properties` (`skin.show_*_tab`) | `bash config/init.sh && docker restart cbioportal-container` |

See [`customizations/README.md`](customizations/README.md) for detailed implementation guides.

## GCP Deployment (WIP)

Cloud deployment playbooks are in `deploy/playbooks/gcp/`. These provision a private GCP environment with Cloud Run, Cloud SQL, and Compute Engine. See [`deploy/inventory/gcp/README.md`](deploy/inventory/gcp/README.md) for details.

## Known Issues

- **v7 is ClickHouse-only** — not compatible with v6 MySQL-only configs or older import tools.
- **JVM memory**: cBioPortal needs minimum 2 GB heap (`-Xms2g -Xmx4g`).
- **ClickHouse importer** can take up to 50 minutes on first start (loading seed data).
- **Entrypoint bypass**: The cBioPortal Docker entrypoint is bypassed (`entrypoint: []`) because it runs `mysqladmin ping` against the datasource URL, which is a ClickHouse JDBC URL in v7.
- **`allSampleCount: 1`** on the homepage is a known cosmetic issue in the legacy `/api/studies` endpoint. Use `/api/column-store/studies` for correct counts.

## OIDC Integration (TODO)

The `oidc.yml` overlay provides basic OIDC authentication but is missing several settings for production use:

- `jwt-roles-path` for study-level authorization
- `user-name-attribute` for correct username mapping
- `authorization` flag (public vs role-based access)
- `always_show_study_group` for pre-login visibility
- `dat.method` for data access tokens

## References

- [Upstream cbioportal-docker-compose](https://github.com/cBioPortal/cbioportal-docker-compose)
- [cBioPortal deployment docs](https://docs.cbioportal.org/deployment/docker/)
- [Keycloak integration](https://docs.cbioportal.org/deployment/docker/using-keycloak/)
- [cBioPortal GitHub](https://github.com/cBioPortal/cbioportal)
