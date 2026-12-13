#!/usr/bin/env python3
"""
Figures 2 and 3 for the interim report.

Figure 2 (data): what the 95 selected assays actually look like -- how many
variants each one has, how the fitness scores are distributed, and what kind
of selection assay produced them.

Figure 3 (results): the two preliminary findings as bar charts rather than
tables, since the course guidelines ask for charts.

Usage:
    python 10_fig_interim.py <selected_full.txt> <reference_csv> <fold_dir>
                             <ridge_csv> <out_dir>
"""
import csv
import json
import os
import sys
import re
from collections import Counter

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv.field_size_limit(10_000_000)

BLUE = "#2a78d6"
ORANGE = "#eb6834"
GREEN = "#1baf7a"
DEEP = "#104281"
PALE = "#86b6ef"
INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#d9d8d4"
SURFACE = "#fcfcfb"
DEPTH_COLORS = {"low": PALE, "medium": BLUE, "high": DEEP}
DEPTH_ORDER = ["low", "medium", "high"]


def style(ax, ygrid=True):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
        ax.spines[s].set_linewidth(0.8)
    ax.tick_params(colors=INK_SOFT, labelsize=7.5, length=3, width=0.8)
    if ygrid:
        ax.grid(True, axis="y", color=GRID, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)


def title(ax, text, sub=None):
    ax.set_title(text, fontsize=9, color=INK, loc="left",
                 pad=18 if sub else 6)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=6.6,
                color=INK_SOFT, ha="left", va="bottom")


def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(tuple(line.rstrip("\n").split("\t")))
    return out


def figure_data(selected, reference, fold_dir, out_dir):
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.35), facecolor=SURFACE)

    # --- A: variants per assay, coloured by MSA depth ---
    ax = axes[0]
    counts, depths = [], []
    for dms_id, _stem, cat in selected:
        counts.append(int(reference[dms_id]["DMS_number_single_mutants"]))
        depths.append(cat.strip().lower())
    counts = np.array(counts)
    bins = np.logspace(np.log10(counts.min()), np.log10(counts.max()), 22)
    bottom = np.zeros(len(bins) - 1)
    for d in DEPTH_ORDER:
        h, _ = np.histogram(counts[np.array(depths) == d], bins=bins)
        ax.bar(bins[:-1], h, width=np.diff(bins), bottom=bottom, align="edge",
               color=DEPTH_COLORS[d], linewidth=0, label=d.capitalize())
        bottom += h
    ax.set_xscale("log")
    ticks = [2000, 5000, 10000, 50000]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t//1000}k" for t in ticks], fontsize=7.2)
    ax.minorticks_off()
    ax.set_ylim(0, bottom.max() * 1.55)
    style(ax)
    title(ax, "Assay size", "single mutants per assay (95 assays)")
    ax.set_xlabel("single mutants", fontsize=7.5, color=INK_SOFT)
    ax.set_ylabel("assays", fontsize=7.5, color=INK_SOFT)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(
        integer=True, nbins=5))
    ax.text(0.97, 0.97,
            f"median {int(np.median(counts)):,}\ntotal {counts.sum():,}",
            transform=ax.transAxes, fontsize=6.4, color=INK_SOFT, va="top",
            ha="right")

    # --- B: fitness score distributions, z-scored and pooled by depth ---
    ax = axes[1]
    pooled = {d: [] for d in DEPTH_ORDER}
    for dms_id, _stem, cat in selected:
        path = os.path.join(fold_dir, dms_id + ".csv")
        with open(path, newline="", encoding="utf-8") as fh:
            s = np.array([float(r["DMS_score"]) for r in csv.DictReader(fh)])
        sd = s.std() or 1.0
        pooled[cat.strip().lower()].append((s - s.mean()) / sd)
    for d in DEPTH_ORDER:
        v = np.concatenate(pooled[d])
        ax.hist(v, bins=np.linspace(-4, 3, 70), density=True, histtype="step",
                color=DEPTH_COLORS[d], linewidth=1.4, label=d.capitalize())
    style(ax)
    title(ax, "Fitness scores", "z-scored within assay, pooled by MSA depth")
    ax.set_xlabel("standardised DMS score", fontsize=7.5, color=INK_SOFT)
    ax.set_ylabel("density", fontsize=7.5, color=INK_SOFT)
    ax.set_xlim(-4, 3)
    ax.set_ylim(0, 0.78)
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", handlelength=1.1,
              borderpad=0.2, labelspacing=0.25, title="MSA depth",
              title_fontsize=6.4)
    ax.annotate("loss of function", xy=(-1.75, 0.20), xytext=(-3.90, 0.09),
                fontsize=6.4, color=INK_SOFT, va="center",
                arrowprops=dict(arrowstyle="->", color=INK_SOFT,
                                linewidth=0.8, shrinkA=2, shrinkB=2))

    # --- C: what the assays measure ---
    ax = axes[2]
    kinds = Counter(reference[d]["coarse_selection_type"].strip()
                    for d, _s, _c in selected)
    labels, vals = zip(*sorted(kinds.items(), key=lambda kv: kv[1]))
    ypos = np.arange(len(labels))
    ax.barh(ypos, vals, height=0.6, color=BLUE, linewidth=0)
    for y, v in zip(ypos, vals):
        ax.text(v + 1.0, y, str(v), va="center", fontsize=6.6, color=INK)
    ax.set_yticks(ypos)
    pretty = [re.sub(r"(?<=[a-z])(?=[A-Z])", " ",
                     l.replace("_", " ")).capitalize() for l in labels]
    ax.set_yticklabels(pretty, fontsize=7.0)
    style(ax, ygrid=False)
    ax.grid(True, axis="x", color=GRID, linewidth=0.6, alpha=0.7)
    ax.set_xlim(0, max(vals) * 1.22)
    title(ax, "Selection type", "pooled when proteins are held out")
    ax.set_xlabel("assays", fontsize=7.5, color=INK_SOFT)

    fig.tight_layout(w_pad=2.0)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_data.{ext}"), dpi=200,
                    facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)


def figure_results(ridge_csv, results_dir, out_dir):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), facecolor=SURFACE,
                             gridspec_kw={"width_ratios": [1.0, 1.05]})

    # --- A: ridge baseline across the four regimes ---
    ax = axes[0]
    rows = list(csv.DictReader(open(ridge_csv)))
    regs = ["Random", "Modulo", "Contiguous", "Leave-one-group-out"]
    short = ["Random", "Modulo", "Contiguous", "Leave-one-\ngroup-out"]
    means = [np.nanmean([float(r[g]) for r in rows]) for g in regs]
    cols = [ORANGE, "#f0a071", PALE, BLUE]
    xs = np.arange(len(regs))
    ax.bar(xs, means, width=0.6, color=cols, linewidth=0)
    for x, m in zip(xs, means):
        ax.text(x, m + 0.016, f"{m:.3f}", ha="center", va="bottom",
                fontsize=7.4, color=INK)
    ax.set_xticks(xs)
    ax.set_xticklabels(short, fontsize=7.2, color=INK)
    ax.set_ylim(0, 0.86)
    style(ax)
    title(ax, "Leakage inflates the baseline",
          "same ridge model, 95 assays, only the split changes")
    ax.set_ylabel("Spearman $\\rho$", fontsize=7.5, color=INK_SOFT)
    ax.annotate("", xy=(0, 0.745), xytext=(2, 0.745),
                arrowprops=dict(arrowstyle="<->", color=INK_SOFT, linewidth=0.9))
    ax.text(1.0, 0.765, "0.291 = leakage", ha="center", fontsize=6.8,
            color=INK)

    # --- B: GAT structure decomposition ---
    ax = axes[1]

    def load(stem):
        vals = []
        for suffix in ("", "_seed1", "_seed2"):
            p = os.path.join(results_dir, f"results_{stem}{suffix}.json")
            if os.path.exists(p):
                vals.append(json.load(open(p))["logo"]["mean"])
        return vals

    arms = [
        ("ESM-2\n+ graph", load("gat_subset") + load("esm_graph_subset"), BLUE),
        ("ESM-2\nno edges", load("mlp_nostruct_subset") + load("esm_noedge_subset"), PALE),
        ("One-hot\n+ graph", load("onehot_graph_subset"), GREEN),
        ("One-hot\nno edges", load("onehot_noedge_subset"), "#8fd9bf"),
        ("+ mutation\nreadout", load("esm_graph_envattn_subset"), ORANGE),
    ]
    xs = np.arange(len(arms))
    for x, (lab, vals, c) in zip(xs, arms):
        m = float(np.mean(vals))
        ax.bar(x, m, width=0.6, color=c, linewidth=0)
        if len(vals) > 1:
            sd = float(np.std(vals, ddof=1))
            ax.errorbar(x, m, yerr=sd, color=INK_SOFT, linewidth=0.9,
                        capsize=2.5, capthick=0.9)
            ax.text(x, m + sd + 0.013, f"{m:.3f}", ha="center", va="bottom",
                    fontsize=7.0, color=INK)
        else:
            ax.text(x, m + 0.013, f"{m:.3f}", ha="center", va="bottom",
                    fontsize=7.0, color=INK)
    ax.set_xticks(xs)
    ax.set_xticklabels([a[0] for a in arms], fontsize=6.8, color=INK)
    ax.set_ylim(0, 0.44)
    style(ax)
    title(ax, "Structure adds nothing",
          "graph attention network, 12 assays, held-out proteins")
    ax.set_ylabel("Spearman $\\rho$", fontsize=7.5, color=INK_SOFT)
    ax.axhline(0.092, color=INK_SOFT, linewidth=0.9, linestyle=(0, (4, 3)))
    ax.text(4.45, 0.122, "ridge, same 12 assays", ha="right", fontsize=6.4,
            color=INK_SOFT)

    fig.tight_layout(w_pad=2.2)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_results.{ext}"), dpi=200,
                    facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)


def main(selected_path, ref_path, fold_dir, ridge_csv, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    selected = read_selected(selected_path)
    with open(ref_path, newline="", encoding="utf-8") as fh:
        reference = {r["DMS_id"]: r for r in csv.DictReader(fh)}
    figure_data(selected, reference, fold_dir, out_dir)
    figure_results(ridge_csv, "derived/results", out_dir)
    print(f"Wrote fig_data.pdf and fig_results.pdf to {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:6])
