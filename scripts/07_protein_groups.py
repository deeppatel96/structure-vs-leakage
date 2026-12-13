#!/usr/bin/env python3
"""
Group the selected assays into homology-aware protein groups.

Leave-one-protein-out is only an honest test of generalization if the held-out
protein has no near-relative left in the training set. Two things break that:

  1. Several assays share one protein (RASK_HUMAN has two). Holding out a
     single assay leaves the identical protein in training.
  2. Some proteins are paralogs of each other. HRAS and KRAS are 83.5%
     identical, so holding one out still leaves an almost-identical sequence
     behind -- the same objection PreMode addressed by removing paralogs of
     the test genes from pretraining.

This computes global pairwise identity over all selected proteins with a real
alignment, then merges anything above the threshold into a single group via
transitive closure. Downstream, the whole group is held out together.

Usage:
    python 07_protein_groups.py <selected_assays.txt> <reference_csv> \
                                <out_tsv> [identity_threshold]
"""
import csv
import sys
from collections import defaultdict

from Bio import Align

csv.field_size_limit(10_000_000)

DEFAULT_THRESHOLD = 0.30     # conventional homology threshold for proteins
MIN_COVERAGE = 0.50          # aligned stretch must span half the shorter protein
MIN_ALIGNED = 120            # ...and be long enough for ~30% identity to mean
                             # anything. Measured on this set, every genuine
                             # merge clears 39% identity over 187+ aligned
                             # residues (HRAS/KRAS, CASP3/CASP7, the kinase
                             # family, influenza NP, HIV env). Every spurious
                             # one sits at 30-34% over 84-90 residues, always a
                             # short protein against a long one -- calmodulin
                             # vs CD19, NUDT15 vs HLA-A, phototropin vs
                             # beta-glucosidase. A gate of 120 separates them
                             # cleanly with a wide margin on both sides.


def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                out.append(tuple(line.split("\t")))
    return out


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["DMS_id"]: r for r in csv.DictReader(fh)}


def make_aligner():
    # Local (Smith-Waterman). A global alignment between proteins of very
    # different lengths forces spurious matches -- an 87-residue protein
    # aligned globally against a 724-residue one scores ~38% identity against
    # an unrelated partner, purely as an artifact.
    aligner = Align.PairwiseAligner()
    aligner.mode = "local"
    aligner.open_gap_score = -11
    aligner.extend_gap_score = -1
    aligner.substitution_matrix = Align.substitution_matrices.load("BLOSUM62")
    return aligner


def identity(aligner, a, b):
    """
    Return (identity, coverage) from the best local alignment.

    identity = identical columns / aligned columns
    coverage = aligned columns / length of the shorter sequence

    Both matter. High identity over a short aligned stretch is a motif hit,
    not homology, so the caller requires both to clear a threshold.
    """
    alignment = aligner.align(a, b)[0]
    sa, sb = alignment[0], alignment[1]
    aligned = sum(1 for x, y in zip(sa, sb) if x != "-" and y != "-")
    matches = sum(1 for x, y in zip(sa, sb) if x == y and x != "-")
    if aligned == 0:
        return 0.0, 0.0
    return matches / aligned, aligned / min(len(a), len(b))


def main(selected_path, ref_path, out_tsv, threshold=DEFAULT_THRESHOLD):
    threshold = float(threshold)
    selected = read_selected(selected_path)
    reference = load_reference(ref_path)

    # One representative sequence per structure stem.
    stems = {}
    for dms_id, stem, _category in selected:
        stems.setdefault(stem, reference[dms_id]["target_seq"].strip().upper())

    names = sorted(stems)
    aligner = make_aligner()

    print(f"Computing local pairwise identity over {len(names)} proteins "
          f"(identity >= {threshold:.0%}, coverage >= {MIN_COVERAGE:.0%}, "
          f"aligned >= {MIN_ALIGNED} residues) ...\n")

    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            frac, cov = identity(aligner, stems[names[i]], stems[names[j]])
            shorter = min(len(stems[names[i]]), len(stems[names[j]]))
            pairs.append((frac, cov, int(round(cov * shorter)), names[i], names[j]))

    pairs.sort(reverse=True)
    print(f"{'protein A':18} {'protein B':18} {'ident':>7} {'cover':>7} {'alnLen':>7}")
    print("-" * 64)
    for frac, cov, aln, a, b in pairs[:8]:
        merge = frac >= threshold and cov >= MIN_COVERAGE and aln >= MIN_ALIGNED
        print(f"  {a:18} {b:18} {frac:6.1%} {cov:6.1%} {aln:>7}"
              + ("  <-- MERGE" if merge else ""))

    # Union-find over the above-threshold pairs.
    parent = {n: n for n in names}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for frac, cov, aln, a, b in pairs:
        if frac >= threshold and cov >= MIN_COVERAGE and aln >= MIN_ALIGNED:
            union(a, b)

    groups = defaultdict(list)
    for name in names:
        groups[find(name)].append(name)

    group_ids = {}
    for idx, (_root, members) in enumerate(sorted(groups.items()), 1):
        label = "+".join(sorted(members))
        for member in members:
            group_ids[member] = label

    print(f"\n{len(names)} proteins -> {len(groups)} homology groups")
    for idx, (_root, members) in enumerate(sorted(groups.items()), 1):
        marker = "  (merged)" if len(members) > 1 else ""
        print(f"  group {idx}: {', '.join(sorted(members))}{marker}")

    with open(out_tsv, "w", encoding="utf-8") as fh:
        fh.write("DMS_id\tstem\tMSA_depth\tprotein_group\n")
        for dms_id, stem, category in selected:
            fh.write(f"{dms_id}\t{stem}\t{category.strip().lower()}\t{group_ids[stem]}\n")

    n_groups = len(groups)
    print(f"\nWrote {out_tsv}")
    print(f"Leave-one-group-out will give {n_groups} test folds "
          f"(was 12 when holding out single assays).")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
