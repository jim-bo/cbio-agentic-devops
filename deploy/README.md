# cBioPortal Ansible Deploy

Ansible playbooks for orchestrating the cBioPortal Docker Compose stack.

## Prerequisites

- Ansible 2.14+
- Docker and Docker Compose v2
- For remote targets: SSH access to the target host

## Quick Start

All commands are run from the `deploy/` directory:

```bash
cd deploy
```

### Start the stack

```bash
ansible-playbook playbooks/start.yml
```

### Stop the stack

```bash
ansible-playbook playbooks/stop.yml
```

### Restart the stack

```bash
ansible-playbook playbooks/restart.yml
```

### Optional Services

By default, `docker compose` loads the overlays listed in `COMPOSE_FILE` in `.env` (e.g. `compose.yml:genome-nexus.yml:oncokb.yml`). To override at runtime, pass `-e` flags:

```bash
# Add OIDC authentication on top of whatever .env specifies
ansible-playbook playbooks/start.yml -e include_oidc=true
```

These flags can be used with `start.yml`, `stop.yml`, `restart.yml`, and any other playbook that interacts with the Docker Compose stack.

### Provision data files

Downloads or rsyncs all required data files (seed data, gene panels, certs, Keycloak config).
Each item uses a local rsync source if configured, otherwise falls back to the public download URL.
Institutional files (gene panels, certs, Keycloak) are skipped with a warning if no local source is set.

> **Note:** Genome Nexus VEP data is provided via the Docker image `genomenexus/homo-sapiens-core-112-37` — no file-based VEP cache provisioning needed.

```bash
# Use all public download fallbacks (no local sources configured)
ansible-playbook playbooks/provision-data.yml

# Use local network sources for institutional files
ansible-playbook playbooks/provision-data.yml \
  -e local_gene_panels_dir="fileserver:/data/gene-panels" \
  -e local_keycloak_config_dir="fileserver:/data/keycloak" \
  -e local_tls_certs_dir="fileserver:/data/certs"
```

Or set the local paths permanently in `group_vars/all.yml` (recommended for your environment).

### Load seed data

Loads the provisioned MySQL seed data into the database:

```bash
ansible-playbook playbooks/load-seed-data.yml
```

### Import gene panels

Imports all `.txt` gene panel files from `data/gene-panels/` into MySQL. Gene panels must be imported **before** any study that references them.

```bash
ansible-playbook playbooks/import-gene-panels.yml
```

### Import a study

Requires `study_name` — the directory name under `study/`:

```bash
ansible-playbook playbooks/import-study.yml -e study_name=lgg_ucsf_2014
```

> **Tip:** If using local Genome Nexus with VEP, run the [cache warming playbook](#warm-genome-nexus-annotation-cache) after importing to avoid slow first page loads.

### Warm Genome Nexus annotation cache

Pre-annotates all mutations so that VEP results are cached in MongoDB before users hit the frontend. This avoids page hangs for uncached variants, especially when VEP runs under Rosetta (x86 on ARM).

Resumable — re-running is safe; already-cached variants are skipped instantly.

```bash
# Single study
ansible-playbook playbooks/warm-annotation-cache.yml -e study_name=gist_msk_2022

# All studies at once
ansible-playbook playbooks/warm-annotation-cache.yml -e study_name=_all
```

| Variable | Description | Default |
|---|---|---|
| `study_name` | Study directory name, or `_all` for all studies | (required) |
| `warm_timeout` | Timeout for annotation pipeline (seconds) | `86400` (24h) |
| `mutation_file` | Mutation data filename to look for | `data_mutations.txt` |
| `batch_size` | Variants per POST to Genome Nexus | `10` |

> **Known issue: VEP zombie processes.** The `genome-nexus-vep` Java wrapper spawns Perl VEP subprocesses that become zombies after completing. The wrapper doesn't call `waitpid()`, and Docker's `init: true` (tini) cannot reap them because they're children of the Java process (PID 7), not PID 1. When enough zombies accumulate, VEP stops responding to new requests. Workaround: restart `gn-vep` (`docker compose restart gn-vep`) if annotation stalls. For large studies, reduce `batch_size` to `1` to limit concurrent Perl forks. Small studies (~1k mutations) complete without issues; larger studies (~18k+) may need periodic VEP restarts.

> **TODO:** Evaluate [vibe-vep](https://github.com/inodb/vibe-vep) as a replacement for the current Genome Nexus + Ensembl VEP Perl stack. vibe-vep is a Go reimplementation by a core Genome Nexus maintainer that offers ~720k variants/sec (vs ~1/sec under Rosetta), native ARM support, ~95 MB data footprint (vs 23 GB), and Genome Nexus-compatible HTTP endpoints. If adopted, cache warming and the zombie issue would both be eliminated. Experimental (no releases yet) but purpose-built for cBioPortal.

### Sync ClickHouse

Manually trigger a MySQL-to-ClickHouse data sync:

```bash
ansible-playbook playbooks/sync-clickhouse.yml
```

## Targeting Remote Hosts

Copy the remote inventory template and fill in your server details:

```bash
cp inventory/remote.yml.example inventory/remote.yml
# Edit inventory/remote.yml with your host details
```

Run any playbook against the remote target:

```bash
ansible-playbook -i inventory/remote.yml playbooks/start.yml
```

## Configuration

Shared variables are in `group_vars/all.yml`:

| Variable | Description | Default |
|---|---|---|
| `command_timeout` | Timeout for long-running commands (seconds) | `60` |
| `include_genome_nexus` | Include Genome Nexus annotation service | `false` |
| `include_oncokb` | Include OncoKB/Cancer Hotspots services | `false` |
| `include_oidc` | Include Keycloak OIDC authentication overlay | `false` |
| `compose_files` | (Internal) Constructed list of Compose files | (Generated) |
| `seed_cgds_url` | URL for cgds.sql download | cBioPortal datahub |
| `seed_sql_url` | URL for seed SQL dump download | cBioPortal datahub |
| `local_seed_cgds` | Rsync source for cgds.sql | `""` (use public URL) |
| `local_seed_sql` | Rsync source for seed.sql.gz | `""` (use public URL) |
| `local_gene_panels_dir` | Rsync source for gene panels | `""` (skip with warning) |
| `local_keycloak_config_dir` | Rsync source for Keycloak realm config | `""` (skip with warning) |
| `local_tls_certs_dir` | Rsync source for TLS certificates | `""` (skip with warning) |

Override any variable at runtime:

```bash
ansible-playbook playbooks/start.yml -e command_timeout=120
```
