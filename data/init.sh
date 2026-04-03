#!/usr/bin/env bash
# Download cBioPortal seed database files.
#
# Downloads:
#   data/cgds.sql      — MySQL schema (extracted from the cBioPortal image)
#   data/seed.sql.gz   — Pre-populated seed data from cBioPortal datahub
#
# Usage (from repo root):
#   bash data/init.sh
# Or via master setup script:
#   ./scripts/init.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="$ROOT/data"
ENV_FILE="$ROOT/.env"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: .env file not found at $ENV_FILE"
  echo "Copy .env.example to .env and fill in your credentials first."
  exit 1
fi

VERSION=$(grep "^DOCKER_IMAGE_CBIOPORTAL=" "$ENV_FILE" | tail -n1 | cut -d'=' -f2-)

if [ -z "$VERSION" ]; then
  echo "ERROR: DOCKER_IMAGE_CBIOPORTAL not set in .env"
  exit 1
fi

mkdir -p "$DATA_DIR"

# ---------------------------------------------------------------------------
# Schema: extract cgds.sql from the cBioPortal image
# ---------------------------------------------------------------------------
if [ -f "$DATA_DIR/cgds.sql" ]; then
  echo "cgds.sql already exists — skipping extract (delete to re-extract)."
else
  echo "Extracting cgds.sql from $VERSION ..."
  docker run --rm "$VERSION" cat /cbioportal/db-scripts/cgds.sql > "$DATA_DIR/cgds.sql"
  echo "Extracted: data/cgds.sql"
fi

# ---------------------------------------------------------------------------
# Seed data: download from cBioPortal datahub
# Check https://github.com/cBioPortal/datahub/tree/master/seedDB for the
# latest version before first use.
# ---------------------------------------------------------------------------
SEED_URL="https://github.com/cBioPortal/datahub/raw/refs/heads/master/seedDB/seed-cbioportal_hg19_hg38_v2.14.5.sql.gz"

if [ -f "$DATA_DIR/seed.sql.gz" ]; then
  echo "seed.sql.gz already exists — skipping download (delete to re-download)."
else
  echo "Downloading seed database ..."
  # Chrome user-agent avoids download blocks on GitHub raw content.
  curl -fL -H "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
    -o "$DATA_DIR/seed.sql.gz" "$SEED_URL"
  echo "Downloaded: data/seed.sql.gz"
fi
