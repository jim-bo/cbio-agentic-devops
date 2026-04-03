#!/usr/bin/env bash
# Update local oncotree data from the public oncotree.info API.
#
# Usage:
#   ./scripts/update-oncotree.sh                    # update latest + all known versions
#   ./scripts/update-oncotree.sh oncotree_2019_12_01  # update a specific version only
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="${SCRIPT_DIR}/../data/oncotree"
API_BASE="https://oncotree.info/api"

mkdir -p "$DATA_DIR"

# Use Chrome user-agent to avoid download blocks on some CDNs/APIs.
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

fetch_version() {
    local version="$1"
    local outfile="$DATA_DIR/tumorTypes_${version}.json"
    echo "Fetching ${version}..."
    if curl -sf -H "User-Agent: ${UA}" "${API_BASE}/tumorTypes?version=${version}" | python3 -m json.tool > "${outfile}.tmp"; then
        mv "${outfile}.tmp" "$outfile"
        local count
        count=$(python3 -c "import json; print(len(json.load(open('${outfile}'))))")
        echo "  Saved ${outfile} (${count} tumor types)"
    else
        rm -f "${outfile}.tmp"
        echo "  FAILED to fetch ${version}" >&2
        return 1
    fi
}

# Always update versions list
echo "Fetching versions list..."
curl -sf -H "User-Agent: ${UA}" "${API_BASE}/versions" | python3 -m json.tool > "$DATA_DIR/versions.json"

# Always update latest
echo "Fetching latest tumor types..."
curl -sf -H "User-Agent: ${UA}" "${API_BASE}/tumorTypes" | python3 -m json.tool > "$DATA_DIR/tumorTypes.json"
count=$(python3 -c "import json; print(len(json.load(open('${DATA_DIR}/tumorTypes.json'))))")
echo "  Saved tumorTypes.json (${count} tumor types)"

if [ $# -gt 0 ]; then
    # Fetch specific version(s)
    for version in "$@"; do
        fetch_version "$version"
    done
else
    # Fetch all versions that OncoKB might reference
    # Add versions here as needed
    for version in oncotree_2019_12_01 oncotree_latest_stable; do
        fetch_version "$version"
    done
fi

echo "Done. Files in ${DATA_DIR}:"
ls -lh "$DATA_DIR"/*.json
