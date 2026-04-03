# deploy/ — Ansible Orchestration

- Ansible is the single orchestration layer for local, remote, and cloud deployments.
- `group_vars/all.yml` is the central config — compose file references, feature flags, timeouts.
- `COMPOSE_FILE` in `.env` sets the default compose overlay combination. Ansible `-e include_*=true` flags override it.
- Local playbooks are in `playbooks/`. GCP playbooks are in `playbooks/gcp/` (WIP).
- `inventory/local.yml` targets the local machine. `inventory/gcp/gcp.yml.example` is the GCP template.
- Playbooks are idempotent and safe to re-run.
- All data provisioning uses `curl` with Chrome user-agent headers to avoid download blocks.
