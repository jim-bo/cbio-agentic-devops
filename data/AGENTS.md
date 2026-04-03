# data/ — Reference Data

- **Nothing in this directory should be committed to git.** All data is fetched on demand.
- `init.sh` downloads `cgds.sql` (MySQL schema) and `seed.sql.gz` (seed database) from the cBioPortal datahub.
- `gene-panels/` — fetched by `scripts/fetch-gene-panels.py` from the public cBioPortal API.
- `oncotree/` — fetched by `scripts/update-oncotree.sh` from the oncotree.info API.
- Provisioning is automated via `ansible-playbook deploy/playbooks/provision-data.yml`.
