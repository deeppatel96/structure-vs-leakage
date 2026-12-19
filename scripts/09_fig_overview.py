#!/usr/bin/env python3
"""
Figure 1: project overview cartoon (a course requirement).

Two panels.

  A  The pipeline. One DMS assay fans into a sequence path (ESM-2 embedding,
     computed once per wild-type protein) and a structure path (AlphaFold ->
     8 A Calpha contact graph); the GAT consumes both and emits a predicted
     fitness change, scored by Spearman rho.

  B  The four evaluation regimes, drawn on the same toy 20-residue protein so
     the leakage argument is visible rather than asserted: random scatters
     folds across positions, modulo takes every fifth, contiguous takes a
     block, and leave-one-group-out holds out whole proteins.

Usage:
    python 09_fig_overview.py <out_dir>
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

# Same palette as the other figures, so the report reads as one document.
BLUE = "#2a78d6"
ORANGE = "#eb6834"
GREEN = "#1baf7a"
DEEP = "#104281"
PALE = "#86b6ef"
INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#d9d8d4"
SURFACE = "#fcfcfb"
HOLDOUT = "#c9c8c4"


# inches of panel-A height per data unit, for the canvas set in main()
UNIT_IN = 0.427


def box(ax, x, y, w, h, label, sub=None, edge=INK_SOFT, face="white", fs=6.2,
        sub_fs=5.6):
    """A labelled box. Title and subtitle are stacked from the box centre,
    with the gap scaled by how many lines each one has, so a two-line title
    never lands on top of its subtitle."""
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, edgecolor=edge, facecolor=face, zorder=3))
    cx, cy = x + w / 2, y + h / 2
    if not sub:
        ax.text(cx, cy, label, ha="center", va="center",
                fontsize=fs, color=INK, zorder=4)
        return
    # One line of fs-point text is fs/72 inches tall; UNIT_IN turns that into
    # data units, so the stacking follows the font rather than a fixed canvas.
    n_lab, n_sub = label.count("\n") + 1, sub.count("\n") + 1
    lab_h = (fs * 1.25 / 72.0 / UNIT_IN) * n_lab
    sub_h = (sub_fs * 1.30 / 72.0 / UNIT_IN) * n_sub
    top = cy + (lab_h + sub_h) / 2
    ax.text(cx, top - lab_h / 2, label, ha="center", va="center",
            fontsize=fs, color=INK, zorder=4, linespacing=1.25)
    ax.text(cx, top - lab_h - sub_h / 2, sub, ha="center", va="center",
            fontsize=sub_fs, color=INK_SOFT, zorder=4, linespacing=1.3)


def arrow(ax, x0, y0, x1, y1, color=INK_SOFT, rad=0.0):
    ax.add_patch(FancyArrowPatch(
        (x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9,
        linewidth=1.0, color=color, zorder=2,
        connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


def panel_a(ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.35)
    ax.axis("off")

    # --- the assay: a title, a positions x substitutions grid, a caption ---
    ax.add_patch(FancyBboxPatch(
        (0.08, 0.72), 1.62, 1.18, boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, edgecolor=DEEP, facecolor="white", zorder=3))
    ax.text(0.89, 1.79, "DMS assay", ha="center", va="center",
            fontsize=6.2, color=INK, zorder=4)
    ax.text(0.89, 1.645, "95 assays, 548k variants", ha="center", va="center",
            fontsize=5.6, color=INK_SOFT, zorder=4)
    for i in range(9):
        for j in range(4):
            ax.add_patch(plt.Rectangle(
                (0.33 + i * 0.113, 1.02 + j * 0.055), 0.095, 0.045,
                facecolor=[PALE, BLUE, DEEP, PALE, BLUE][(i * 3 + j) % 5],
                edgecolor="none", zorder=4))
    ax.text(0.89, 0.875, "positions $\\times$ substitutions", ha="center",
            va="center", fontsize=5.2, color=INK_SOFT, zorder=4)

    # --- two representation paths ---
    box(ax, 2.05, 1.72, 1.72, 0.58, "Wild-type sequence",
        "one per protein (76)", edge=BLUE)
    box(ax, 2.05, 0.30, 1.72, 0.58, "AlphaFold structure",
        "validated vs. target seq", edge=GREEN)

    box(ax, 4.15, 1.72, 1.62, 0.58, "ESM-2 650M",
        "$L \\times 1280$ per residue", edge=BLUE)

    # Graph box with a node-link cartoon inside it, so nothing floats loose.
    ax.add_patch(FancyBboxPatch(
        (4.15, 0.18), 1.62, 0.84, boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, edgecolor=GREEN, facecolor="white", zorder=3))
    ax.text(4.96, 0.895, "8 Å contact graph", ha="center", va="center",
            fontsize=6.2, color=INK, zorder=4)
    ax.text(4.96, 0.690, "mean degree 9.0", ha="center", va="center",
            fontsize=5.6, color=INK_SOFT, zorder=4)
    pts = [(4.72, 0.39), (4.96, 0.54), (5.20, 0.37), (5.09, 0.22), (4.83, 0.23)]
    for a in range(len(pts)):
        for b in range(a + 1, len(pts)):
            if abs(a - b) in (1, 2) or (a, b) == (0, 4):
                ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]],
                        color=GREEN, linewidth=0.7, alpha=0.6, zorder=4)
    for (px, py) in pts:
        ax.add_patch(Circle((px, py), 0.048, facecolor=GREEN,
                            edgecolor="white", linewidth=0.7, zorder=5))

    arrow(ax, 1.72, 1.55, 2.03, 1.95)
    arrow(ax, 1.72, 1.10, 2.03, 0.62)
    arrow(ax, 3.79, 2.01, 4.13, 2.01)
    arrow(ax, 3.79, 0.59, 4.13, 0.59)

    # --- model ---
    box(ax, 6.55, 0.78, 1.55, 0.88, "GAT",
        "3 $\\times$ GATv2\ncontext-then-score", edge=INK_SOFT, face=SURFACE)
    arrow(ax, 5.79, 1.93, 6.53, 1.42)
    arrow(ax, 5.79, 0.62, 6.53, 1.02)

    # --- output ---
    box(ax, 8.42, 0.78, 1.50, 0.88, "Predicted\n$\\Delta$fitness",
        "scored by Spearman $\\rho$", edge=ORANGE)
    arrow(ax, 8.12, 1.22, 8.40, 1.22)

    # the ablation, as an annotation on the model rather than a second box
    ax.annotate("ablation: drop every edge\n(same parameters, no 3D context)",
                xy=(7.33, 0.78), xytext=(7.33, 0.22),
                ha="center", va="center", fontsize=5.4, color=ORANGE,
                arrowprops=dict(arrowstyle="-|>", color=ORANGE,
                                linewidth=0.9, mutation_scale=8))


def panel_b(ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.08)
    ax.axis("off")

    n = 20
    w, gap = 0.258, 0.042
    x0 = 1.52

    regimes = [
        ("Random", [2, 0, 3, 1, 4, 1, 0, 3, 2, 4, 3, 1, 4, 0, 2, 4, 1, 2, 0, 3],
         "99.8% of test variants share a\nresidue with training data"),
        ("Modulo", [i % 5 for i in range(n)],
         "no shared residues, but every test residue\nstill sits within 8 Å of a trained-on one"),
        ("Contiguous", [i // 4 for i in range(n)],
         "spatial leakage falls to 0.59"),
    ]

    for r, (name, assign, note) in enumerate(regimes):
        y = 1.60 - r * 0.46
        ax.text(1.42, y + 0.105, name, ha="right", va="center",
                fontsize=5.4, color=INK)
        for i, f in enumerate(assign):
            held = (f == 0)
            ax.add_patch(plt.Rectangle(
                (x0 + i * (w + gap), y), w, 0.21,
                facecolor=(ORANGE if held else PALE),
                edgecolor="white", linewidth=0.6, zorder=3))
        ax.text(x0 + n * (w + gap) + 0.12, y + 0.105, note,
                ha="left", va="center", fontsize=5.4, color=INK_SOFT)

    ax.text(1.42, 0.33, "Leave-one-\ngroup-out", ha="right", va="center",
            fontsize=5.4, color=INK)
    groups = [(0, 4), (4, 7), (7, 12), (12, 16), (16, 20)]
    for gi, (a, b) in enumerate(groups):
        held = (gi == 1)
        for i in range(a, b):
            ax.add_patch(plt.Rectangle(
                (x0 + i * (w + gap), 0.23), w, 0.21,
                facecolor=(ORANGE if held else PALE),
                edgecolor="white", linewidth=0.6, zorder=3))
        ax.plot([x0 + a * (w + gap), x0 + (b - 1) * (w + gap) + w],
                [0.165, 0.165], color=GRID, linewidth=1.4, zorder=2)
    ax.text(x0 + n * (w + gap) + 0.12, 0.33,
            "whole homology groups held out\n(65 groups over 76 proteins)",
            ha="left", va="center", fontsize=5.4, color=INK_SOFT)

    ax.text(x0, 1.92, "one toy 20-residue protein; "
            "orange = held out, blue = trained on",
            ha="left", va="center", fontsize=5.2, color=INK_SOFT)


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 2.20), facecolor=SURFACE)
    gs = fig.add_gridspec(2, 1, height_ratios=[2.35, 2.05], hspace=0.10,
                          left=0.010, right=0.992, top=0.925, bottom=0.015)

    ax_a = fig.add_subplot(gs[0]); ax_a.set_facecolor(SURFACE)
    ax_b = fig.add_subplot(gs[1]); ax_b.set_facecolor(SURFACE)
    panel_a(ax_a)
    panel_b(ax_b)

    fig.text(0.010, 0.962, "A", fontsize=7.2, color=INK, fontweight="bold")
    fig.text(0.042, 0.962, "Pipeline: one DMS assay, two representations, "
             "one score", fontsize=6.0, color=INK_SOFT)
    fig.text(0.010, 0.487, "B", fontsize=7.2, color=INK, fontweight="bold")
    fig.text(0.042, 0.487, "Evaluation regimes, and what each one leaks",
             fontsize=6.0, color=INK_SOFT)

    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_overview.{ext}"), dpi=200,
                    facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    print(f"Figure written to {out_dir}/fig_overview.pdf")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
