#!/usr/bin/env bash
# Master setup script — run once before starting the stack for the first time.
#
# Steps:
#   1. Generate config/application.properties from the cBioPortal Docker image
#   2. Download seed database files (cgds.sql + seed.sql.gz)
#
# Usage (from repo root):
#   ./scripts/init.sh
#
# Prerequisites:
#   - .env file exists (copy from .env.example and fill in credentials)
#   - Docker is running
#   - wget is available

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Generating config/application.properties ..."
bash "$ROOT/config/init.sh"

echo "==> Fetching seed data ..."
bash "$ROOT/data/init.sh"

echo ""
echo "Setup complete. Next steps:"
echo "  docker compose up -d"
