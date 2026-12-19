#!/usr/bin/env python3
"""
Final-report figure: the per-assay effect of the contact graph, one dot per
assay, at four levels of position leakage.

This is the figure the peer review asked for (its suggestion iii): the mean
delta alone hides whether the gain is a broad shift or a few assays. Each dot
is shaded by the assay's ProteinGym MSA-depth category, which tests the
reviewer's further hypothesis (iv) that structure should matter most where
homologues are scarce.

The interval on each mean is a cluster bootstrap over the 65 Smith-Waterman
homology groups, not over the 95 assays, since assays on one protein are not
independent draws.

Every number is read from derived/results/; nothing here is typed in.

Usage:
    python 19_fig_delta.py [out_dir]          # default derived/figures
"""
import json
import os
import sys
import csv

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = "derived/results"
GROUPS = "scripts/protein_groups_full.tsv"

NAVY = "#0F1B2D"
MUTED = "#55657A"
GRID = "#E8EDF2"
ZERO = "#C3CEDA"
# sequential, one hue, light -> dark: MSA depth is an ordered magnitude
DEPTH = {"low": "#BCD5E4", "medium": "#5892B0", "high": "#124C63"}

ROWS = [
    ("random", "results_esm_graph_fullCV.json", "results_esm_noedge_fullCV.json",
     "fold_random_5", "Random", "position + spatial leakage"),
    ("modulo", "results_esm_graph_fullCV.json", "results_esm_noedge_fullCV.json",
     "fold_modulo_5", "Modulo", "spatial leakage only"),
    ("contiguous", "results_esm_graph_fullCV.json", "results_esm_noedge_fullCV.json",
     "fold_contiguous_5", "Contiguous", "59% spatial leakage"),
    ("logo", "results_esm_graph_full.json", "results_esm_noedge_full.json",
     "logo", "Unseen protein", "no shared protein"),
]


def _load(name):
    with open(os.path.join(RES, name)) as fh:
        return json.load(fh)


def _depths():
    out = {}
    with open(GROUPS) as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            out[r["DMS_id"]] = (r["MSA_depth"], r["protein_group"])
    return out


def _cluster_ci(values, groups, n_boot=20000, seed=0):
    """95% CI for the mean, resampling whole homology groups."""
    by_group = {}
    for v, g in zip(values, groups):
        by_group.setdefault(g, []).append(v)
    keys = list(by_group)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(keys), len(keys))
        pool = [x for i in pick for x in by_group[keys[i]]]
        means[b] = float(np.mean(pool))
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main(out_dir="derived/figures"):
    os.makedirs(out_dir, exist_ok=True)
    meta = _depths()
    rng = np.random.default_rng(1)

    series = []
    for tag, gf, nf, key, label, leak in ROWS:
        g, n = _load(gf)[key]["per_assay"], _load(nf)[key]["per_assay"]
        keys = sorted(set(g) & set(n))
        d = np.array([g[a] - n[a] for a in keys])
        depth = [meta[a][0] for a in keys]
        grp = [meta[a][1] for a in keys]
        lo, hi = _cluster_ci(d, grp)
        series.append((label, leak, d, depth, float(d.mean()), lo, hi,
                       int((d > 0).sum()), len(d)))

    alld = np.concatenate([s[2] for s in series])
    pad = 0.06 * (alld.max() - alld.min())

    fig, axes = plt.subplots(len(series), 1, figsize=(7.4, 3.00), dpi=200,
                             sharex=True)
    axes[0].set_xlim(alld.min() - pad, alld.max() + pad)

    for ax, (label, leak, d, depth, mean, lo, hi, wins, nn) in zip(axes, series):
        ax.axvline(0, color=ZERO, lw=1.1, zorder=1)
        y = rng.normal(0, 0.10, len(d))
        for level in ("low", "medium", "high"):
            m = np.array([x == level for x in depth])
            if m.any():
                ax.scatter(d[m], y[m], s=13, color=DEPTH[level], alpha=0.85,
                           linewidths=0, zorder=2)
        ax.plot([lo, hi], [-0.62, -0.62], color=NAVY, lw=1.4, zorder=4,
                solid_capstyle="butt")
        for x in (lo, hi):
            ax.plot([x, x], [-0.74, -0.50], color=NAVY, lw=1.0, zorder=4)
        ax.plot([mean, mean], [-0.86, -0.38], color=NAVY, lw=2.0, zorder=5)
        ax.text(mean, 0.52, f"{mean:+.3f}", ha="center", va="bottom",
                fontsize=8.5, fontweight="bold", color=NAVY)
        ax.text(-0.015, 0.62, label, transform=ax.transAxes, ha="right",
                va="center", fontsize=9, color=NAVY, fontweight="bold")
        ax.text(-0.015, 0.22, leak,
                transform=ax.transAxes, ha="right", va="center",
                fontsize=6.6, color=MUTED)
        ax.text(1.012, 0.5, f"{wins}/{nn}", transform=ax.transAxes,
                ha="left", va="center", fontsize=8, color=MUTED)
        ax.set_ylim(-1.0, 0.95)
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0, labelcolor=MUTED, labelsize=8)
        ax.xaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)

    axes[-1].set_xlabel(
        "per-assay change in Spearman from adding the 8 \u00c5 contact graph\n"
        "(one dot = one assay; bar = 95% CI, bootstrapped over 65 homology groups)",
        fontsize=7.6, color=MUTED, labelpad=6)

    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=4.5,
                          color=DEPTH[k], label=f"{k} MSA depth")
               for k in ("low", "medium", "high")]
    axes[0].legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.55),
                   ncol=3, frameon=False, fontsize=7.4, handletextpad=0.3,
                   columnspacing=1.1, labelcolor=MUTED)

    fig.subplots_adjust(left=0.235, right=0.945, top=0.905, bottom=0.185,
                        hspace=0.20)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_delta_by_assay.{ext}"),
                    dpi=200, facecolor="white")
    plt.close(fig)
    for label, leak, d, depth, mean, lo, hi, wins, nn in series:
        print(f"{label:16s} mean {mean:+.4f}  cluster CI [{lo:+.4f}, {hi:+.4f}]"
              f"  wins {wins}/{nn}")
    print("wrote", os.path.join(out_dir, "fig_delta_by_assay.pdf"))


if __name__ == "__main__":
    main(*sys.argv[1:])
