#!/bin/bash
# Re-sync MySQL → ClickHouse (drop + copy + derived tables).
# Called by init.sh on first start; can also be run manually after study import.
#
# Usage (inside the importer container):
#   bash /workdir/sync-databases.sh
#
# Source: cBioPortal/cbioportal-docker-compose, addon/clickhouse/sync-databases.sh
# (rc-7.0-clickhouse-only branch)

set -eo pipefail

# Set up a working directory
cd /workdir

# Drop tables in clickhouse
./drop_tables_in_clickhouse_database.sh sling.properties

# Copy tables from mysql to clickhouse
./copy_mysql_database_tables_to_clickhouse.sh sling.properties

# Create derived tables
./create_derived_tables_in_clickhouse_database.sh sling.properties /workdir/sql/*.sql
