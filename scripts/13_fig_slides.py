#!/usr/bin/env python3
"""
Figures for the 3-minute video slides.

These are deliberately not the report figures. A slide figure has to read in
about three seconds from across a room, so these are larger, sparser, and
carry their own one-line annotation.

Outputs (into <out_dir>):
    fig_slide_split.png     the leakage cartoon: why a random split is easy
    fig_slide_graph.png     a real 8 A C-alpha contact graph, for the
                            architecture diagram on the method slide
    fig_slide_regimes.png   both arms under all four splits
    fig_slide_delta.png     what the contact graph is worth, split by split

The last two read derived/figures/structure_delta.csv, so the slide numbers
cannot drift from the numbers in the report.

Usage:
    python 13_fig_slides.py <graph_dir> <out_dir> [delta_csv]
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

NAVY = "#0F1B2D"
TEAL = "#1C7293"
AMBER = "#E8A33D"
CLAY = "#C6553B"
PALE = "#DCE4EC"
MUTED = "#55657A"
INK = "#3C4A5C"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "savefig.facecolor": "white",
    "axes.facecolor": "white",
})


def fig_split(out_path):
    """Residue x substitution grid, shaded by train/test, under two splits."""
    rng = np.random.default_rng(0)
    n_pos, n_sub = 48, 19

    random_test = rng.random((n_sub, n_pos)) < 0.2
    contiguous_test = np.zeros((n_sub, n_pos), dtype=bool)
    contiguous_test[:, 19:29] = True       # one held-out stretch, ~20%

    panels = [
        (random_test, "Random split",
         "Every held-out variant has siblings\nat the same residue in training",
         "99.8%", CLAY),
        (contiguous_test, "Contiguous split",
         "A whole stretch of the protein is\nheld out, siblings and all",
         "0%", TEAL),
    ]

    fig, axes = plt.subplots(2, 1, figsize=(10.0, 4.3), dpi=300)
    for ax, (mask, title, caption, pct, colour) in zip(axes, panels):
        img = np.zeros(mask.shape + (3,))
        img[...] = np.array([0.863, 0.894, 0.925])          # PALE = train
        rgb = tuple(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
        img[mask] = rgb                                      # test
        ax.imshow(img, aspect="auto", interpolation="nearest")

        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title, loc="left", fontsize=15, fontweight="bold",
                     color=NAVY, pad=8)
        ax.set_ylabel("19 substitutions", fontsize=10, color=MUTED, labelpad=6)

        ax.text(1.03, 0.99, "test variants with a sibling in training",
                transform=ax.transAxes, fontsize=9.5, color=MUTED,
                va="top", ha="left")
        ax.text(1.03, 0.66, pct, transform=ax.transAxes, fontsize=30,
                fontweight="bold", color=colour, va="center", ha="left")
        ax.text(1.03, 0.18, caption, transform=ax.transAxes, fontsize=10.5,
                color=MUTED, va="center", ha="left", linespacing=1.4)

    axes[1].set_xlabel("residue position along the protein",
                       fontsize=10, color=MUTED, labelpad=6)

    fig.text(0.068, 0.012, "shaded = held out for testing",
             fontsize=9.5, color=MUTED, ha="left")
    fig.subplots_adjust(left=0.068, right=0.665, top=0.91, bottom=0.115, hspace=0.62)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote", out_path)


def fig_graph(graph_dir, out_path, name="DYR_ECOLI"):
    """A real 8 A C-alpha contact graph, projected to its two principal axes."""
    d = np.load(os.path.join(graph_dir, name + ".npz"))
    ca = d["ca"].astype(float)
    ei = d["edge_index"]
    cutoff = float(d["cutoff"])

    xy = ca - ca.mean(0)
    _, _, vt = np.linalg.svd(xy, full_matrices=False)
    xy = xy @ vt[:2].T

    fig, ax = plt.subplots(figsize=(4.4, 4.4), dpi=300)
    ax.set_aspect("equal")

    src, dst = ei[0], ei[1]
    keep = src < dst
    segs = np.stack([xy[src[keep]], xy[dst[keep]]], axis=1)
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(segs, colors=TEAL, linewidths=0.45,
                                     alpha=0.35, zorder=1))

    ax.scatter(xy[:, 0], xy[:, 1], s=14, c=NAVY, zorder=2, linewidths=0)

    # highlight one residue and the neighbourhood the attention layers pool over
    focus = int(np.argmax(d["degrees"]))
    dists = np.linalg.norm(ca - ca[focus], axis=1)
    nb = np.where((dists <= cutoff) & (np.arange(len(ca)) != focus))[0]
    ax.scatter(xy[nb, 0], xy[nb, 1], s=34, c=AMBER, zorder=3, linewidths=0)
    ax.scatter(xy[focus, 0], xy[focus, 1], s=120, c=CLAY, zorder=4,
               linewidths=1.4, edgecolors="white")

    span = np.abs(xy).max() * 1.12
    ax.set_xlim(-span, span)
    ax.set_ylim(-span, span)
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(out_path, dpi=300, transparent=True)
    plt.close(fig)
    print("wrote", out_path, f"({len(ca)} residues, {keep.sum()} contacts)")


REGIME_LABEL = {
    "random": "Random",
    "modulo": "Modulo",
    "contiguous": "Contiguous",
    "LOGO": "Unseen protein",
}


def read_deltas(csv_path):
    import csv as _csv
    rows = {}
    with open(csv_path) as fh:
        for r in _csv.DictReader(fh):
            rows[r["regime"]] = r
    return rows


def _bare(ax):
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, labelcolor=MUTED)
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, color="#E8EDF2", linewidth=1)
    ax.xaxis.grid(False)


def fig_regimes(rows, out_path):
    """Both arms, all four splits -- the leakage collapse."""
    order = ["random", "modulo", "contiguous", "LOGO"]
    graph = [float(rows[k]["graph"]) for k in order]
    noedge = [float(rows[k]["noedge"]) for k in order]
    x = np.arange(len(order))
    w = 0.36

    fig, ax = plt.subplots(figsize=(11.6, 4.5), dpi=300)
    b1 = ax.bar(x - w / 2, graph, w, color=TEAL, label="with contact graph", zorder=3)
    b2 = ax.bar(x + w / 2, noedge, w, color=PALE, label="no edges", zorder=3)
    for bars in (b1, b2):
        ax.bar_label(bars, fmt="%.3f", fontsize=11, color=INK, padding=4)

    _bare(ax)
    ax.set_xticks(x)
    ax.set_xticklabels([REGIME_LABEL[k] for k in order], fontsize=15, color=NAVY)
    ax.set_ylim(0, 0.78)
    ax.set_yticks([0, 0.2, 0.4, 0.6])
    ax.set_ylabel("Spearman correlation", fontsize=11.5, color=MUTED, labelpad=8)
    leg = ax.legend(frameon=False, fontsize=12.5, loc="upper right",
                    bbox_to_anchor=(1.0, 1.12), ncol=2, handlelength=1.2)
    for t in leg.get_texts():
        t.set_color(INK)

    ax.annotate("", xy=(3.42, -0.135), xytext=(-0.42, -0.135),
                xycoords=("data", "axes fraction"),
                arrowprops=dict(arrowstyle="-|>", color="#A9B6C4", lw=1.6))
    ax.text(1.5, -0.185, "less position leakage", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=11.5, color=MUTED, style="italic")

    fig.subplots_adjust(left=0.065, right=0.985, top=0.88, bottom=0.185)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote", out_path)


def fig_delta(rows, out_path):
    """What the contact graph is worth, split by split."""
    order = ["random", "modulo", "contiguous", "LOGO"]
    # the balanced delta is ProteinGym's own averaging convention; LOGO has no
    # type-balanced figure, so fall back to the plain mean there
    vals = []
    for k in order:
        b = rows[k]["delta_balanced"]
        vals.append(float(b) if b else float(rows[k]["delta_plain"]))
    colours = [CLAY, TEAL, TEAL, "#A9B6C4"]
    x = np.arange(len(order))

    fig, ax = plt.subplots(figsize=(7.4, 4.4), dpi=300)
    bars = ax.bar(x, vals, 0.58, color=colours, zorder=3)
    for xi, v in zip(x, vals):
        ax.text(xi, v + (0.0016 if v >= 0 else -0.0016), f"{v:+.3f}",
                ha="center", va="bottom" if v >= 0 else "top",
                fontsize=13, fontweight="bold",
                color=CLAY if v < 0 else INK)

    _bare(ax)
    ax.axhline(0, color="#A9B6C4", linewidth=1.2, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels([REGIME_LABEL[k] for k in order], fontsize=12.5, color=NAVY)
    ax.set_ylim(-0.009, 0.039)
    ax.set_yticks([0.0, 0.01, 0.02, 0.03])
    ax.set_ylabel("gain in Spearman from the graph", fontsize=11.5,
                  color=MUTED, labelpad=8)

    fig.subplots_adjust(left=0.135, right=0.985, top=0.95, bottom=0.115)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote", out_path)


if __name__ == "__main__":
    graph_dir = sys.argv[1] if len(sys.argv) > 1 else "derived/graphs"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "derived/figures_slides"
    delta_csv = (sys.argv[3] if len(sys.argv) > 3
                 else "derived/figures/structure_delta.csv")
    os.makedirs(out_dir, exist_ok=True)
    fig_split(os.path.join(out_dir, "fig_slide_split.png"))
    fig_graph(graph_dir, os.path.join(out_dir, "fig_slide_graph.png"))
    rows = read_deltas(delta_csv)
    fig_regimes(rows, os.path.join(out_dir, "fig_slide_regimes.png"))
    fig_delta(rows, os.path.join(out_dir, "fig_slide_delta.png"))
