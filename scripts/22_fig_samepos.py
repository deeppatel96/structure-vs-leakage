#!/usr/bin/env python3
"""
Report Figure 3: the controlled same-position experiment.

This is the paper's one causal measurement of what the random-split leak is
worth, and until now it had no figure -- only a sentence. Both arms train
ridge on the same number of rows and are scored on the same held-out
variants. The only thing that differs is whether the training rows sit at the
test positions.

One wide panel: the 95 paired differences, with the mean and its 95%
interval, and the two arm means given inline.

It reads from derived/results/sameposition_control.csv, written by
scripts/18_sameposition_control.py, and the interval is recomputed here the
same way that script reports it (normal approximation on the paired
differences over the 95 assays).

Usage:
    python3 scripts/22_fig_samepos.py [out_dir]
"""
import csv
import math
import os
import statistics as st
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "derived", "results", "sameposition_control.csv")

# Okabe-Ito, colourblind-safe; same assignments as the other report figures.
ORANGE = "#d55e00"
BLUE = "#0072b2"
INK = "#0b0b0b"
INK_SOFT = "#4a4845"
GRID = "#d8d6d1"


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "derived", "figures")
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    same = np.array([float(r["rho_train_same_position"]) for r in rows])
    away = np.array([float(r["rho_train_elsewhere"]) for r in rows])
    delta = np.array([float(r["delta"]) for r in rows])
    n = len(delta)
    m = float(delta.mean())
    se = st.stdev(delta) / math.sqrt(n)
    lo, hi = m - 1.986 * se, m + 1.986 * se
    ahead = int((delta > 0).sum())

    # One wide panel. A square paired scatter reads well but costs the page
    # a full inch of height, and the paired differences carry the result on
    # their own: every dot right of zero is an assay that gained.
    fig, ax = plt.subplots(figsize=(7.2, 1.12))

    rng = np.random.default_rng(0)        # jitter only, never the data
    y = rng.uniform(-0.34, 0.34, size=n)
    ax.axvline(0, color=INK_SOFT, lw=0.9, zorder=2)
    ax.scatter(delta, y, s=11, color=BLUE, alpha=0.6, linewidths=0.4,
               edgecolors="white", zorder=3)
    ax.plot([lo, hi], [-0.70, -0.70], color=ORANGE, lw=2.6,
            solid_capstyle="butt", zorder=4)
    ax.plot([m, m], [-0.88, 0.88], color=ORANGE, lw=1.4, zorder=4)
    ax.text(m, 0.96, "mean %+.3f   (95%% CI %+.3f to %+.3f)" % (m, lo, hi),
            fontsize=7.2, color=ORANGE, ha="center", va="bottom")
    # bottom right is the only empty corner: the dot cloud thins out past
    # the mean and the arm means themselves are in the body text
    ax.text(0.996, 0.04, "%d of %d assays gain" % (ahead, n),
            transform=ax.transAxes, fontsize=7.2, color=INK_SOFT,
            ha="right", va="bottom")

    ax.set_ylim(-1.15, 1.55)
    ax.set_yticks([])
    ax.set_xlabel("Spearman \u03c1 gained by training at the test positions, "
                  "one dot per assay",
                  fontsize=7.4, color=INK_SOFT, labelpad=1.5)
    ax.set_facecolor("white")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(labelsize=7.0, colors=INK_SOFT, length=2.5, pad=1.5)
    ax.xaxis.grid(True, color=GRID, lw=0.5, alpha=0.7)
    ax.set_axisbelow(True)

    fig.subplots_adjust(left=0.010, right=0.998, top=0.995, bottom=0.30)
    path = os.path.join(out_dir, "fig_samepos.pdf")
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.replace(".pdf", ".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote %s  (mean %+.4f, CI [%+.4f, %+.4f], %d/%d)"
          % (path, m, lo, hi, ahead, n))


if __name__ == "__main__":
    main()
