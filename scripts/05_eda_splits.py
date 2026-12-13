#!/usr/bin/env python3
"""
Exploratory analysis of the ProteinGym cross-validation splits, plus basic
label/assay distributions.

The headline question: how much information leaks from train to test under each
split? Two kinds of leakage are measured.

  1. Same-position leakage. A test variant at residue 25 is easy if the training
     set already contains 18 other substitutions at residue 25. Random splits
     leak this way almost completely; this is what the proposal feedback warned
     about.

  2. Structural-neighbour leakage. Subtler. The modulo split assigns residue i
     to fold (i mod 5), so residues i and i+1 always land in different folds --
     it removes same-position leakage but leaves every test residue flanked by
     trained-on neighbours that are spatially adjacent in the folded protein.
     A contiguous split, which takes a whole stretch of sequence as the test
     fold, should suppress both.

If (2) holds, the modulo split is not as clean as it first appears for a model
whose whole premise is aggregating over spatial neighbourhoods.

Usage:
    python 05_eda_splits.py <selected_assays.txt> <reference_csv> \
                            <cv_fold_dir> <graph_dir> <out_dir>
"""
import csv
import math
import os
import sys
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv.field_size_limit(10_000_000)

FOLD_COLUMNS = ["fold_random_5", "fold_modulo_5", "fold_contiguous_5"]
FOLD_LABELS = {
    "fold_random_5": "Random",
    "fold_modulo_5": "Modulo",
    "fold_contiguous_5": "Contiguous",
}
# Categorical slots 1-3, validated all-pairs on a light surface.
SPLIT_COLORS = {
    "fold_random_5": "#2a78d6",
    "fold_modulo_5": "#eb6834",
    "fold_contiguous_5": "#1baf7a",
}
# Ordinal blue ramp, light end no lighter than step 250.
DEPTH_COLORS = {"low": "#86b6ef", "medium": "#2a78d6", "high": "#104281"}
DEPTH_ORDER = ["low", "medium", "high"]

INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#d9d8d4"


def style_axes(ax):
    ax.set_facecolor("#fcfcfb")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=INK_SOFT, labelsize=8, length=3, width=0.8)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)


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


def parse_position(mutant):
    token = mutant.split(":")[0].strip()
    try:
        return int(token[1:-1])
    except (ValueError, IndexError):
        return None


def load_assay(fold_path):
    positions, scores, folds = [], [], {c: [] for c in FOLD_COLUMNS}
    with open(fold_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            pos = parse_position(row["mutant"])
            if pos is None:
                continue
            positions.append(pos)
            scores.append(float(row["DMS_score"]))
            for col in FOLD_COLUMNS:
                folds[col].append(int(row[col]))
    return (np.array(positions), np.array(scores),
            {c: np.array(v) for c, v in folds.items()})


def neighbour_sets(graph_path, n_positions):
    """Map residue position (1-based) -> set of spatially adjacent positions."""
    data = np.load(graph_path)
    edge_index = data["edge_index"]
    neighbours = defaultdict(set)
    for src, dst in zip(edge_index[0], edge_index[1]):
        neighbours[int(src) + 1].add(int(dst) + 1)
    return neighbours


def leakage_for_assay(positions, folds, neighbours):
    """Return {split: (same_pos_frac, neighbour_frac)} averaged over folds."""
    result = {}
    for col in FOLD_COLUMNS:
        assign = folds[col]
        same_hits, nbr_hits, total = 0, 0, 0
        for fold_id in np.unique(assign):
            test_mask = assign == fold_id
            train_positions = set(positions[~test_mask].tolist())
            test_positions = positions[test_mask]
            for pos in test_positions:
                total += 1
                if pos in train_positions:
                    same_hits += 1
                if neighbours.get(int(pos), set()) & train_positions:
                    nbr_hits += 1
        result[col] = (same_hits / total, nbr_hits / total) if total else (0.0, 0.0)
    return result


def main(selected_path, ref_path, fold_dir, graph_dir, out_dir):
    selected = read_selected(selected_path)
    reference = load_reference(ref_path)
    os.makedirs(out_dir, exist_ok=True)

    per_assay = {}
    scores_by_assay = {}
    depth_by_assay = {}

    print(f"{'DMS_id':42} {'depth':8} "
          + "  ".join(f"{FOLD_LABELS[c]:>22}" for c in FOLD_COLUMNS))
    print(f"{'':42} {'':8} " + "  ".join(f"{'samepos / neighbour':>22}" for _ in FOLD_COLUMNS))
    print("-" * 130)

    for dms_id, stem, category in selected:
        category = category.strip().lower()
        fold_path = os.path.join(fold_dir, dms_id + ".csv")
        graph_path = os.path.join(graph_dir, stem + ".npz")

        positions, scores, folds = load_assay(fold_path)
        neighbours = neighbour_sets(graph_path, positions.max())
        leak = leakage_for_assay(positions, folds, neighbours)

        per_assay[dms_id] = leak
        scores_by_assay[dms_id] = scores
        depth_by_assay[dms_id] = category

        cells = "  ".join(
            f"{leak[c][0]:>9.3f} / {leak[c][1]:<10.3f}" for c in FOLD_COLUMNS
        )
        print(f"{dms_id[:42]:42} {category:8} {cells}")

    # ---- aggregate ----
    agg = {c: (np.mean([per_assay[a][c][0] for a in per_assay]),
               np.mean([per_assay[a][c][1] for a in per_assay]))
           for c in FOLD_COLUMNS}

    print(f"\n=== Mean across the {len(per_assay)} assays ===")
    print(f"{'split':14} {'same-position':>15} {'structural-neighbour':>22}")
    for c in FOLD_COLUMNS:
        print(f"{FOLD_LABELS[c]:14} {agg[c][0]:>15.3f} {agg[c][1]:>22.3f}")

    # ---- Figure 1: leakage ----
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.2))
    titles = ["Same-position leakage", "Structural-neighbour leakage"]
    sublabels = [
        "test variant shares a residue with training data",
        "test residue is within 8 Å of a trained-on residue",
    ]
    for panel, ax in enumerate(axes):
        values = [agg[c][panel] for c in FOLD_COLUMNS]
        xs = np.arange(len(FOLD_COLUMNS))
        bars = ax.bar(xs, values, width=0.56,
                      color=[SPLIT_COLORS[c] for c in FOLD_COLUMNS],
                      linewidth=0)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.025,
                    f"{value:.2f}", ha="center", va="bottom",
                    fontsize=9, color=INK)
        style_axes(ax)
        ax.set_xticks(xs)
        ax.set_xticklabels([FOLD_LABELS[c] for c in FOLD_COLUMNS], fontsize=9, color=INK)
        ax.set_ylim(0, 1.12)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_title(titles[panel], fontsize=10, color=INK, pad=22, loc="left")
        ax.text(0, 1.015, sublabels[panel], transform=ax.transAxes,
                fontsize=7.5, color=INK_SOFT, ha="left", va="bottom")
        if panel == 0:
            ax.set_ylabel("fraction of test variants", fontsize=8.5, color=INK_SOFT)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_leakage.{ext}"), dpi=200,
                    bbox_inches="tight", facecolor="#fcfcfb")
    plt.close(fig)

    # ---- Figure 2: fitness distributions, small multiples ----
    order = sorted(selected, key=lambda s: (DEPTH_ORDER.index(s[2].strip().lower()), s[0]))
    ncols = 4 if len(order) <= 16 else 6
    nrows = int(math.ceil(len(order) / ncols))
    fig, axes = plt.subplots(nrows, ncols,
                             figsize=(2.6 * ncols, 2.05 * nrows), squeeze=False)
    for ax in axes.ravel()[len(order):]:
        ax.set_visible(False)
    for ax, (dms_id, _stem, category) in zip(axes.ravel(), order):
        category = category.strip().lower()
        scores = scores_by_assay[dms_id]
        counts, _, _ = ax.hist(scores, bins=40, color=DEPTH_COLORS[category], linewidth=0)
        style_axes(ax)
        ax.grid(False)
        # Headroom so the annotation never sits on top of a tall bar.
        ax.set_ylim(0, counts.max() * 1.28)
        short = dms_id.replace("_HUMAN", "").replace("_YEAST", "")[:26]
        ax.set_title(short, fontsize=7.5, color=INK, loc="left", pad=4)
        ax.text(0.98, 0.92, f"{category}  n={len(scores):,}",
                transform=ax.transAxes, fontsize=6.5, color=INK_SOFT, ha="right")
        ax.set_yticks([])
    handles = [plt.Rectangle((0, 0), 1, 1, color=DEPTH_COLORS[d]) for d in DEPTH_ORDER]
    fig.legend(handles, [d.capitalize() for d in DEPTH_ORDER],
               title="MSA depth (N$_{eff}$/L)", loc="lower center", ncol=3,
               frameon=False, fontsize=8.5, title_fontsize=8.5,
               bbox_to_anchor=(0.5, -0.015))
    fig.suptitle("DMS fitness score distributions", fontsize=11, color=INK, x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0.04, 1, 0.97])
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_fitness_distributions.{ext}"), dpi=200,
                    bbox_inches="tight", facecolor="#fcfcfb")
    plt.close(fig)

    print(f"\nFigures written to {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:6])
