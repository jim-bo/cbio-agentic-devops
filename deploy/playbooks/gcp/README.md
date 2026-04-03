# GCP Deployment Playbooks (WIP)

These playbooks provision and manage a private cBioPortal environment on Google Cloud Platform. They are functional but **not yet validated for production use**.

## Architecture

```
Cloud Run (cBioPortal)  <-- VPC Access Connector --> Cloud SQL (MySQL)
                                                      Compute Engine VM (ClickHouse + MongoDB)
```

- **Cloud Run**: Stateless cBioPortal web app (private ingress only)
- **Cloud SQL**: Managed MySQL with private IP (VPC-peered)
- **Compute Engine**: Single VM running ClickHouse and MongoDB (private IP)
- **Networking**: All communication over private VPC; no public IPs

## Prerequisites

- GCP project with billing enabled
- `gcloud` CLI authenticated (`gcloud auth login`)
- Ansible GCP collection: `ansible-galaxy collection install google.cloud`
- GCP Python dependencies: `uv sync --extra gcp`
- Inventory configured: copy `deploy/inventory/gcp/gcp.yml.example` to `gcp.yml`

## Playbooks

| Playbook | Description |
|---|---|
| `setup-gcp-apis.yml` | Enable required Google Cloud APIs |
| `provision-gcp-base.yml` | Create VPC, subnets, private service networking |
| `provision-gcp-app.yml` | Provision Cloud SQL, Compute Engine, Cloud Run |
| `gcp-start.yml` | Start storage VM and scale Cloud Run |
| `init-gcp-db.yml` | Initialize Cloud SQL database (from storage VM) |
| `init-gcp-db-local.yml` | Initialize Cloud SQL database (from local machine) |
| `import-gene-panels-job.yml` | Run gene panel import as Cloud Run job |
| `import-study-job.yml` | Run study import as Cloud Run job |
| `sync-clickhouse-job.yml` | Run ClickHouse sync as Cloud Run job |
| `sync-vm-configs.yml` | Copy compose files to storage VM |

## Known Limitations

- Credentials are hardcoded in several playbooks (must migrate to Secret Manager)
- No HIPAA compliance validation
- No automated rollback logic
- Gene panel import job has hardcoded panel names
