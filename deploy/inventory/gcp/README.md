# GCP Inventory (WIP)

GCP deployment is a work in progress. The playbooks in `deploy/playbooks/gcp/` are functional but not fully validated for production use.

## Setup

1. Copy `gcp.yml.example` to `gcp.yml`
2. Fill in your GCP project ID, region, and SSH username
3. Run `gcloud auth login` and `gcloud config set project YOUR_PROJECT_ID`
4. Install the GCP Ansible collection: `ansible-galaxy collection install google.cloud`

## Architecture

- **Cloud Run**: Stateless cBioPortal web app (private ingress only)
- **Cloud SQL**: Managed MySQL (private IP, VPC-peered)
- **Compute Engine**: ClickHouse + MongoDB on a single VM (private IP)
- **Networking**: All communication over private VPC; no public IPs

See `deploy/playbooks/gcp/README.md` for playbook details.
