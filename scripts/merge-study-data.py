#!/usr/bin/env python3
"""Merge additional cBioPortal clinical/timeline data into an existing study.

Handles the cBioPortal 4-line header format for clinical files:
  Line 1: #Display names
  Line 2: #Descriptions
  Line 3: #Data types (STRING, NUMBER, etc.)
  Line 4: #Priority flags
  Line 5: Column IDs (PATIENT_ID, SAMPLE_ID, etc.)
  Line 6+: Data rows

For clinical files, columns from the new data are merged horizontally
(joined on PATIENT_ID or SAMPLE_ID). New files (e.g. timelines) are
copied directly.

Usage:
    python3 scripts/merge-study-data.py <study_dir> <new_data_dir> [--dry-run]
"""

import argparse
import csv
import os
import shutil
import sys
from pathlib import Path


def parse_clinical_file(filepath):
    """Parse a cBioPortal clinical file with its 4-line header.

    Returns (headers, col_ids, rows) where:
      - headers: list of 4 header lines (each a list of fields)
      - col_ids: list of column ID strings (line 5)
      - rows: list of dicts keyed by column ID
    """
    with open(filepath, "r") as f:
        reader = csv.reader(f, delimiter="\t")
        lines = list(reader)

    # Find where headers end (lines starting with #) and column IDs begin
    header_lines = []
    for line in lines:
        if line and line[0].startswith("#"):
            header_lines.append(line)
        else:
            break

    n_headers = len(header_lines)
    col_ids = lines[n_headers]
    data_lines = lines[n_headers + 1 :]

    rows = []
    for line in data_lines:
        if not line or (len(line) == 1 and line[0] == ""):
            continue
        row = {}
        for i, col in enumerate(col_ids):
            row[col] = line[i] if i < len(line) else ""
        rows.append(row)

    return header_lines, col_ids, rows


def merge_clinical_files(existing_path, new_path, output_path, key_col):
    """Merge columns from new_path into existing_path, joined on key_col."""
    ex_headers, ex_cols, ex_rows = parse_clinical_file(existing_path)
    new_headers, new_cols, new_rows = parse_clinical_file(new_path)

    # Columns to add (in new but not in existing, excluding the key)
    added_cols = [c for c in new_cols if c not in ex_cols]

    if not added_cols:
        print(f"  No new columns to merge from {new_path}")
        return False

    # Build lookup from new data keyed on key_col
    new_lookup = {}
    for row in new_rows:
        new_lookup[row[key_col]] = row

    # Merge column IDs
    merged_cols = ex_cols + added_cols

    # Merge header lines: extend each existing header line with new columns
    merged_headers = []
    for i, ex_h in enumerate(ex_headers):
        if i < len(new_headers):
            # Find indices of added columns in the new header
            new_h = new_headers[i]
            extra = []
            for col in added_cols:
                col_idx = new_cols.index(col)
                extra.append(new_h[col_idx] if col_idx < len(new_h) else "")
            merged_headers.append(ex_h + extra)
        else:
            # Pad with empty strings if new file has fewer header lines
            merged_headers.append(ex_h + [""] * len(added_cols))

    # Merge data rows
    merged_rows = []
    for row in ex_rows:
        key = row[key_col]
        new_row = new_lookup.get(key, {})
        merged = list(row.get(c, "") for c in ex_cols)
        for col in added_cols:
            merged.append(new_row.get(col, ""))
        merged_rows.append(merged)

    # Check for patients in new data but not in existing
    existing_keys = {row[key_col] for row in ex_rows}
    new_only = [r for r in new_rows if r[key_col] not in existing_keys]
    if new_only:
        print(f"  Warning: {len(new_only)} {key_col}(s) in new data not found in existing study (skipped)")

    # Write merged file
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        for h in merged_headers:
            writer.writerow(h)
        writer.writerow(merged_cols)
        for row in merged_rows:
            writer.writerow(row)

    print(f"  Merged {len(added_cols)} new column(s): {', '.join(added_cols)}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Merge cBioPortal study data")
    parser.add_argument("study_dir", help="Path to the existing study directory")
    parser.add_argument("new_data_dir", help="Path to the new data directory to merge in")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without modifying files")
    args = parser.parse_args()

    study_dir = Path(args.study_dir)
    new_dir = Path(args.new_data_dir)

    if not study_dir.is_dir():
        print(f"Error: study directory not found: {study_dir}", file=sys.stderr)
        sys.exit(1)
    if not new_dir.is_dir():
        print(f"Error: new data directory not found: {new_dir}", file=sys.stderr)
        sys.exit(1)

    # Discover what's in the new data directory by reading meta files
    meta_files = sorted(new_dir.glob("meta_*.txt"))
    merged_count = 0
    copied_count = 0

    for meta_file in meta_files:
        if meta_file.name == "meta_study.txt":
            print(f"Skipping {meta_file.name} (study-level meta, not a data file)")
            continue

        # Parse meta file to get datatype and data_filename
        meta = {}
        with open(meta_file) as f:
            for line in f:
                line = line.strip()
                if ":" in line:
                    key, val = line.split(":", 1)
                    meta[key.strip()] = val.strip()

        datatype = meta.get("datatype", "")
        data_filename = meta.get("data_filename", "")

        if not data_filename:
            print(f"Skipping {meta_file.name} (no data_filename)")
            continue

        new_data_path = new_dir / data_filename

        if not new_data_path.exists():
            print(f"Skipping {meta_file.name} (data file not found: {data_filename})")
            continue

        print(f"\nProcessing: {meta_file.name} -> {data_filename}")

        if datatype == "PATIENT_ATTRIBUTES":
            # Find the existing patient data file
            existing = study_dir / "data_patients.txt"
            if not existing.exists():
                existing = study_dir / "data_clinical_patient.txt"
            if not existing.exists():
                print(f"  Warning: no existing patient file found, copying as-is")
                if not args.dry_run:
                    shutil.copy2(new_data_path, study_dir / data_filename)
                    shutil.copy2(meta_file, study_dir / meta_file.name)
                copied_count += 1
                continue

            print(f"  Merging into {existing.name} (join on PATIENT_ID)")
            if not args.dry_run:
                merge_clinical_files(existing, new_data_path, existing, "PATIENT_ID")
            merged_count += 1

        elif datatype == "SAMPLE_ATTRIBUTES":
            # Find the existing sample data file
            existing = study_dir / "data_samples.txt"
            if not existing.exists():
                existing = study_dir / "data_clinical_sample.txt"
            if not existing.exists():
                print(f"  Warning: no existing sample file found, copying as-is")
                if not args.dry_run:
                    shutil.copy2(new_data_path, study_dir / data_filename)
                    shutil.copy2(meta_file, study_dir / meta_file.name)
                copied_count += 1
                continue

            # Determine join key
            key_col = "SAMPLE_ID"
            print(f"  Merging into {existing.name} (join on {key_col})")
            if not args.dry_run:
                merge_clinical_files(existing, new_data_path, existing, key_col)
            merged_count += 1

        else:
            # Timeline or other data types: copy data + meta files directly
            dest_data = study_dir / data_filename
            dest_meta = study_dir / meta_file.name
            if dest_data.exists():
                print(f"  Warning: {data_filename} already exists in study, overwriting")
            if not args.dry_run:
                shutil.copy2(new_data_path, dest_data)
                shutil.copy2(meta_file, dest_meta)
            print(f"  Copied {data_filename} + {meta_file.name}")
            copied_count += 1

    # Handle case_lists
    new_case_lists = new_dir / "case_lists"
    if new_case_lists.is_dir():
        study_case_lists = study_dir / "case_lists"
        print(f"\nProcessing case_lists/")
        for cl_file in sorted(new_case_lists.glob("*.txt")):
            dest = study_case_lists / cl_file.name
            if dest.exists():
                print(f"  Skipping {cl_file.name} (already exists in study)")
            else:
                if not args.dry_run:
                    shutil.copy2(cl_file, dest)
                print(f"  Copied {cl_file.name}")

    action = "Would merge" if args.dry_run else "Merged"
    print(f"\nDone: {action} {merged_count} clinical file(s), copied {copied_count} new file(s)")


if __name__ == "__main__":
    main()
