#!/usr/bin/env bash
# Generate config/application.properties from the cBioPortal Docker image.
#
# Extracts the bundled application.properties from the image and rewrites
# the datasource connection strings with credentials from .env.
#
# Run from the repo root:
#   bash config/init.sh
# Or via the master setup script:
#   ./scripts/init.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/../.env"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: .env file not found at $ENV_FILE"
  echo "Copy .env.example to .env and fill in your credentials first."
  exit 1
fi

VERSION=$(grep "^DOCKER_IMAGE_CBIOPORTAL=" "$ENV_FILE" | tail -n 1 | cut -d'=' -f2-)

if [ -z "$VERSION" ]; then
  echo "ERROR: DOCKER_IMAGE_CBIOPORTAL not set in .env"
  exit 1
fi

echo "Generating config/application.properties from $VERSION ..."

# Upstream workaround: `docker run --env-file` doesn't escape & but
# `docker compose` does. Escape all & in the env file before passing it.
sed 's/&/\\&/g' "$ENV_FILE" > "$SCRIPT_DIR/../.env.temp"

# In v7 ClickHouse-only mode the primary (and only) spring.datasource is ClickHouse.
# MySQL is used only by the external importer, not by cBioPortal itself.
# Replace the localhost placeholder with our container hostname + credentials.
docker run --rm -i --env-file "$SCRIPT_DIR/../.env.temp" "$VERSION" \
  /bin/sh -c 'cat /cbioportal-webapp/application.properties |
    sed "s|spring.datasource.url=.*|spring.datasource.url=${DB_CLICKHOUSE_URL}|" |
    sed "s|spring.datasource.username=.*|spring.datasource.username=${DB_CLICKHOUSE_USERNAME}|" |
    sed "s|spring.datasource.password=.*|spring.datasource.password=${DB_CLICKHOUSE_PASSWORD}|"' \
  > "$SCRIPT_DIR/application.properties"

rm -f "$SCRIPT_DIR/../.env.temp"

# Apply local property overrides from config/portal-overrides.properties (if it exists).
# This is the safe way to set properties containing HTML or special characters
# that would break shell escaping on the command line.
if [ -f "$SCRIPT_DIR/portal-overrides.properties" ]; then
  echo "" >> "$SCRIPT_DIR/application.properties"
  echo "# --- Local overrides (from config/portal-overrides.properties) ---" >> "$SCRIPT_DIR/application.properties"
  cat "$SCRIPT_DIR/portal-overrides.properties" >> "$SCRIPT_DIR/application.properties"
  echo "Applied overrides from config/portal-overrides.properties"
fi

echo "Generated: config/application.properties"
