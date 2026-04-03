#!/usr/bin/env python3
"""
Fetch gene panel definitions from the public cBioPortal API and write them
as cBioPortal-format .txt files ready for ImportGenePanel.

Usage:
    python3 scripts/fetch-gene-panels.py IMPACT341 IMPACT410 IMPACT468
    python3 scripts/fetch-gene-panels.py --all-for-study msk_chord_2024

Output files are written to data/gene-panels/.
"""

import argparse
import json
import sys
import urllib.request
from pathlib import Path

API_BASE = "https://www.cbioportal.org/api"


def fetch_json(url: str) -> object:
    with urllib.request.urlopen(url) as r:
        return json.load(r)


def fetch_panel(panel_id: str) -> dict:
    return fetch_json(f"{API_BASE}/gene-panels/{panel_id}")


def fetch_study_panels(study_id: str) -> list[str]:
    """Return the unique panel IDs referenced by a study's gene panel matrix."""
    try:
        data = fetch_json(f"{API_BASE}/studies/{study_id}/gene-panel-data?projection=SUMMARY")
        return sorted({entry["genePanelId"] for entry in data if entry.get("genePanelId")})
    except Exception as e:
        print(f"ERROR fetching study panels for {study_id}: {e}", file=sys.stderr)
        sys.exit(1)


def write_panel_file(panel: dict, out_dir: Path) -> Path:
    panel_id = panel["genePanelId"]
    description = panel.get("description", f"{panel_id} gene panel")
    genes = "\t".join(g["hugoGeneSymbol"] for g in panel["genes"])

    out_path = out_dir / f"data_gene_panel_{panel_id}.txt"
    out_path.write_text(
        f"stable_id: {panel_id}\n"
        f"description: {description}\n"
        f"gene_list: {genes}\n"
    )
    return out_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("panel_ids", nargs="*", metavar="PANEL_ID", help="One or more panel IDs to fetch")
    parser.add_argument("--all-for-study", metavar="STUDY_ID", help="Fetch all panels referenced by a study")
    parser.add_argument("--out-dir", default="data/gene-panels", help="Output directory (default: data/gene-panels)")
    args = parser.parse_args()

    if not args.panel_ids and not args.all_for_study:
        parser.print_help()
        sys.exit(1)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    panel_ids = list(args.panel_ids)
    if args.all_for_study:
        print(f"Fetching panel IDs for study: {args.all_for_study}")
        panel_ids += fetch_study_panels(args.all_for_study)
        panel_ids = sorted(set(panel_ids))

    for panel_id in panel_ids:
        print(f"Fetching {panel_id} ...", end=" ", flush=True)
        try:
            panel = fetch_panel(panel_id)
            out_path = write_panel_file(panel, out_dir)
            print(f"-> {out_path} ({len(panel['genes'])} genes)")
        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
