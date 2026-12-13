#!/usr/bin/env python3
"""
Survey the ProteinGym substitution benchmark and propose a working subset.

Selection criteria, in order of importance to this project:
  1. An AlphaFold structure must exist (no structure -> no graph).
  2. Target sequence <= 1022 aa, the ESM-2 context limit, so no windowing is
     needed for a first pass.
  3. Spread across MSA_Neff_L_category (low / medium / high). The central
     hypothesis is that structure helps most when evolutionary signal is weak,
     so the low-depth bucket must be well represented.
  4. Enough single mutants to train on, but not so many that one assay
     dominates.

Stdlib + numpy only, so it runs before the conda env is ready.
Usage:
    python3 -I 01_select_assays.py <reference_csv> <structure_dir> <cv_fold_dir>
"""
import csv
import os
import sys
from collections import Counter, defaultdict

MAX_SEQ_LEN = 1022          # ESM-2 positional limit
MIN_SINGLES = 1500          # enough variants for a per-assay supervised fit
TARGET_PER_CATEGORY = 4     # assays to pick from each MSA-depth bucket

csv.field_size_limit(10_000_000)   # target_seq fields are long


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def to_float(value, default=float("nan")):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def main(ref_path, struct_dir, fold_dir, per_category=TARGET_PER_CATEGORY,
         out_name="selected_assays.txt"):
    per_category = int(per_category)
    rows = load_reference(ref_path)
    print(f"Reference rows (DMS assays): {len(rows)}")

    structures = {f[:-4] for f in os.listdir(struct_dir) if f.endswith(".pdb")}
    folds = {f[:-4] for f in os.listdir(fold_dir) if f.endswith(".csv")}
    print(f"AlphaFold structures on disk: {len(structures)}")
    print(f"CV-fold assay files on disk:  {len(folds)}")

    print("\n=== MSA depth category across all assays ===")
    for category, count in Counter(r["MSA_Neff_L_category"] for r in rows).most_common():
        print(f"  {category or '(blank)':10} {count}")

    print("\n=== Assay selection funnel ===")
    stage = list(rows)
    print(f"  all assays                        {len(stage)}")

    stage = [r for r in stage if r["DMS_id"] in folds]
    print(f"  has CV-fold file                  {len(stage)}")

    # pdb_file column may carry a .pdb suffix or a bare stem
    def struct_stem(row):
        raw = (row.get("pdb_file") or "").strip()
        stem = raw[:-4] if raw.endswith(".pdb") else raw
        return stem or row.get("UniProt_ID", "")

    stage = [r for r in stage if struct_stem(r) in structures]
    print(f"  has AlphaFold structure           {len(stage)}")

    stage = [r for r in stage if to_int(r["seq_len"]) <= MAX_SEQ_LEN]
    print(f"  seq_len <= {MAX_SEQ_LEN}                   {len(stage)}")

    stage = [r for r in stage if to_int(r["DMS_number_single_mutants"]) >= MIN_SINGLES]
    print(f"  >= {MIN_SINGLES} single mutants           {len(stage)}")

    used = {struct_stem(r) for r in stage}
    print(f"\n{len(stage)} eligible assays map onto {len(used)} distinct structures")

    by_category = defaultdict(list)
    for r in stage:
        by_category[(r["MSA_Neff_L_category"] or "").strip().lower()].append(r)

    print("\n=== Eligible assays by MSA depth ===")
    for category in ("low", "medium", "high"):
        print(f"  {category:8} {len(by_category.get(category, []))}")

    print("\n=== Proposed working subset ===")
    header = f"{'DMS_id':42} {'len':>5} {'singles':>8} {'Neff/L':>8}  {'depth':7} {'assay'}"
    print(header)
    print("-" * len(header))

    chosen = []
    for category in ("low", "medium", "high"):
        bucket = by_category.get(category, [])
        # Prefer mid-sized assays: sort by distance from 3000 singles.
        bucket.sort(key=lambda r: abs(to_int(r["DMS_number_single_mutants"]) - 3000))
        for r in bucket[:per_category]:
            chosen.append(r)
            print(
                f"{r['DMS_id'][:42]:42} "
                f"{to_int(r['seq_len']):>5} "
                f"{to_int(r['DMS_number_single_mutants']):>8} "
                f"{to_float(r['MSA_Neff_L']):>8.2f}  "
                f"{r['MSA_Neff_L_category']:7} "
                f"{(r.get('coarse_selection_type') or r.get('selection_type') or '')[:28]}"
            )

    total = sum(to_int(r["DMS_number_single_mutants"]) for r in chosen)
    print(f"\nChosen assays: {len(chosen)}   total single mutants: {total:,}")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), out_name)
    with open(out, "w", encoding="utf-8") as fh:
        for r in chosen:
            fh.write(f"{r['DMS_id']}\t{struct_stem(r)}\t{r['MSA_Neff_L_category']}\n")
    print(f"Wrote {out}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:6])
