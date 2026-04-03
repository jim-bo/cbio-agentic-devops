# config/ — Service Configuration

- `init.sh` generates `application.properties` from the cBioPortal Docker image + `.env` credentials. Run via `bash config/init.sh` or through Ansible (`start.yml`).
- `application.properties` is **gitignored** — generated at deploy time, never committed.
- `portal-overrides.properties` is appended to `application.properties` by `init.sh`. Use it for properties containing HTML or special characters (e.g. `skin.right_nav.whats_new_blurb`). To update the "What's New" sidebar: edit this file, run `bash config/init.sh`, then `docker restart cbioportal-container`.
- All config files are mounted **read-only** into containers.
- `clickhouse-users.xml` tunes ClickHouse memory/parallelism.
- `oncotree-nginx.conf` serves cached oncotree JSON as a static API.
- `gn-vep-db-init.sql` creates the VEP MySQL user for Perl DBI compatibility.
