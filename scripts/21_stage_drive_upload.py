#!/usr/bin/env python3
"""
Stage the processed data for the Google Drive folder the course requires.

The handout asks for processed data in a Drive folder, linked from the report.
"Processed" means what this project produced: ESM-2 embeddings, contact graphs,
homology groups, per-assay results. It does not mean the ProteinGym v1.3
downloads under data/, which are public, 1.7 GB, and cited by version in the
report -- those are deliberately excluded.

Everything is copied, never moved, so the project tree is untouched. The README
written into the staging directory is generated here rather than kept as a
separate file, so its counts and sizes cannot go stale.

Usage:
    python3 scripts/21_stage_drive_upload.py [dest] [--force]

    dest     where to build the upload tree
             (default: ~/Desktop/structure-vs-leakage-data)
    --force  overwrite a staging directory that already has something in it
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (source, destination, what it is).  Directories are copied whole.
ITEMS = [
    ("derived/embeddings",                   "embeddings",
     "ESM-2 650M per-residue matrices, one .npy per protein, plus index.tsv"),
    ("derived/graphs",                       "graphs",
     "8 A C-alpha contact graphs, one .npz per protein"),
    ("derived/results",                      "results",
     "per-assay Spearman for every arm, regime and seed"),
    ("derived/logs",                         "logs",
     "run logs; every headline number can be traced to one of these"),
    ("derived/figures",                      "figures/subset_12",
     "12-assay figures and their source CSVs"),
    ("derived/figures_full",                 "figures/full_95",
     "95-assay figures and their source CSVs"),
    ("derived/figures_slides",               "figures/slides",
     "figures built for the video, not the report"),
    ("scripts/protein_groups_full.tsv",      "groups/protein_groups_full.tsv",
     "the 65 Smith-Waterman homology groups over all 95 assays"),
    ("scripts/protein_groups.tsv",           "groups/protein_groups.tsv",
     "the same grouping restricted to the 12-assay subset"),
    ("scripts/selected_assays_full.txt",     "groups/selected_assays_full.txt",
     "the 95 assays that passed the filters, with MSA-depth category"),
    ("scripts/selected_assays.txt",          "groups/selected_assays.txt",
     "the 12-assay subset used for the architectural ablations"),
]

# Never ship these, wherever they turn up.
SKIP = {"_backup", "__pycache__", ".DS_Store"}


def _skip(_dirname, names):
    return [n for n in names if n in SKIP]


def tree_stats(path):
    """-> (file count, total bytes), following the same SKIP rules."""
    if os.path.isfile(path):
        return 1, os.path.getsize(path)
    n = total = 0
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for f in filenames:
            if f in SKIP:
                continue
            n += 1
            total += os.path.getsize(os.path.join(dirpath, f))
    return n, total


def human(n_bytes):
    for unit in ("B", "K", "M", "G"):
        if n_bytes < 1024 or unit == "G":
            return "%.0f%s" % (n_bytes, unit) if unit in ("B", "K") \
                else "%.1f%s" % (n_bytes, unit)
        n_bytes /= 1024.0


README = """\
Honest evaluation of structure-aware variant effect prediction
Processed data accompanying the report
==============================================================

Deep Patel, CS4762 Machine Learning for Functional Genomics, Columbia.

Code, figure sources and the report itself:
    https://github.com/deeppatel96/structure-vs-leakage

This folder holds only data this project *produced*. The inputs it was built
from are ProteinGym v1.3, downloaded unmodified from
https://proteingym.org and not copied here -- the substitution assays, the
AlphaFold structures and the precomputed CV folds together run to about 1.7 GB
and are public.

Scope: 95 deep mutational scanning assays over 76 proteins and 547,826 single
missense variants, grouped into 65 homology groups.


WHAT IS HERE
------------
{inventory}

Total: {total_files} files, {total_size}.


FILE FORMATS
------------
embeddings/index.tsv
    DMS_id <tab> embedding_key <tab> seq_len. The .npy files are named by
    embedding_key, NOT by protein -- without this file they cannot be matched
    to an assay. One embedding per protein, reused by all of that protein's
    variants; 95 assays therefore map onto 76 .npy files.

embeddings/<key>.npy
    float32, shape (L, 1280). Row i is the ESM-2 650M representation of
    residue i of the wild-type sequence, taken from the final layer.

graphs/<stem>.npz
    ca          (L, 3)  float32   C-alpha coordinates
    edge_index  (2, E)  int64     directed edges, source row then target row
    edge_attr   (E, 21) float32   16 Gaussian RBFs of distance, 2 tanh-squashed
                                  sequence-separation terms, 3-vector unit
                                  C-beta--C-beta direction
    degrees     (L,)    int32     node degree
    valid       (L,)    bool      residues with usable coordinates
    cutoff      scalar  float32   contact threshold in angstroms (8.0)

results/results_<features>_<arm>_<scope>[_seedN].json
    Nested regime -> {{per_assay, mean, by_depth, minutes}}. per_assay maps
    DMS_id to Spearman rho. Regime keys are ProteinGym's own fold columns:
    fold_random_5, fold_modulo_5, fold_contiguous_5.
    In the filenames, "graph" is the contact-graph arm and "noedge" the
    ablation with every edge deleted; "fullCV" is all 95 assays under the
    within-assay CV schemes, "full" is all 95 under leave-one-group-out, and
    "subset" is the 12-assay set used for the architectural ablations.

results/sameposition_control.csv
    The controlled same-position experiment, one row per assay:
    rho_train_same_position, rho_train_elsewhere, delta, n_train, n_test.
    Both arms are trained on identical numbers of rows and scored on the same
    held-out variants; only the location of the training rows differs.

figures/full_95/ridge_baseline_results.csv
    Per-assay ridge Spearman under all four regimes, 95 assays. This is the
    file the report's Table 1 ridge column comes from. The same filename under
    figures/subset_12/ holds the 12-assay version and will not reproduce the
    reported numbers -- check the row count (96 lines vs 13) if in doubt.

figures/*/leaderboard.csv
    regime, method, source, n, plain_mean, balanced_mean. "balanced_mean" is
    ProteinGym's type-balanced average, which is the convention the report
    quotes for anything compared against published baselines.

figures/*/structure_delta.csv
    The contact graph's contribution per regime, both averaging conventions.

groups/protein_groups_full.tsv
    DMS_id, stem, MSA_depth, protein_group. protein_group is the homology
    group from local Smith-Waterman over all 76 proteins, merging pairs above
    30% identity, 50% coverage and 120 aligned residues. All leave-one-group-
    out splits and every bootstrap interval in the report resample these
    groups, not the assays.

logs/K1_leakage_seqsep.log
    Figure 2 of the report is parsed directly out of this file by
    scripts/20_fig_leakage_report.py.


A NOTE ON AVERAGING
-------------------
Two conventions appear throughout, and they differ by about 0.045 Spearman:
the plain mean over the 95 assays, and ProteinGym's type-balanced mean, which
averages within coarse_selection_type first so the 50 OrganismalFitness assays
do not dominate. Every CSV carries both. The report labels which one it is
using at each point; any number taken from here should be labelled too.
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv[1:]
    dest = os.path.abspath(os.path.expanduser(
        args[0] if args else "~/Desktop/structure-vs-leakage-data"))

    if os.path.isdir(dest) and os.listdir(dest) and not force:
        raise SystemExit(
            "%s already has something in it.\nPass --force to overwrite, or "
            "give a different destination." % dest)

    rows, total_files, total_size = [], 0, 0
    for src_rel, dst_rel, what in ITEMS:
        src = os.path.join(ROOT, src_rel)
        if not os.path.exists(src):
            print("  MISSING, skipped: %s" % src_rel, file=sys.stderr)
            continue
        dst = os.path.join(dest, dst_rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src):
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=_skip)
        else:
            shutil.copy2(src, dst)
        n, size = tree_stats(src)
        total_files += n
        total_size += size
        rows.append((dst_rel, n, size, what))
        print("  %-30s %5d %-5s %7s"
              % (dst_rel, n, "file" if n == 1 else "files", human(size)))

    width = max(len(r[0]) for r in rows)
    inventory = "\n".join(
        "%-*s  %4d %-5s %6s\n%s%s"
        % (width, name, n, "file" if n == 1 else "files", human(size),
           " " * (width + 4), what)
        for name, n, size, what in rows)

    with open(os.path.join(dest, "README.txt"), "w", encoding="utf-8") as fh:
        fh.write(README.format(inventory=inventory,
                               total_files=total_files,
                               total_size=human(total_size)))

    print("\nStaged %d files, %s, in" % (total_files, human(total_size)))
    print("  %s" % dest)
    print("\nNext: upload that folder to Drive, set it to "
          "'Anyone with the link can view',\nthen replace "
          "\\pending{Drive link} in report/report.tex with the URL.")


if __name__ == "__main__":
    main()
