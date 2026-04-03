# scripts/ — Utility Scripts

- All HTTP requests **must** use Chrome user-agent headers to avoid download blocks.
- `init.sh` — master setup: generates config + downloads seed data.
- `fetch-gene-panels.py` — fetches gene panel definitions from the public cBioPortal API.
- `generate-oncokb-token.py` — generates HS512 JWT for OncoKB Transcript authentication.
- `merge-study-data.py` — merges clinical/timeline data into existing studies (handles cBioPortal 4-line headers).
- `update-oncotree.sh` — downloads oncotree tumor type data from oncotree.info API.
- `clickhouse/` — upstream scripts from `cBioPortal/cbioportal-docker-compose` for ClickHouse sync.
