#!/usr/bin/env python3
"""
Report Figure 2: the two kinds of train/test leakage, as a chart.

This replaces the three-row table the report used to carry, and adds the one
thing the table could not show without a second table -- what is left of the
8 A neighbour leak once the backbone and one helical turn are deleted, which
is the difference between "modulo leaks completely" and "modulo leaks 0.70".

Every number is parsed out of derived/logs/K1_leakage_seqsep.log, written by
scripts/17_leakage_seqsep.py, so the figure cannot drift from the analysis.

Usage:
    python3 scripts/20_fig_leakage_report.py [out_dir]
"""
import os
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "derived", "logs", "K1_leakage_seqsep.log")

# Okabe-Ito, colourblind-safe; same assignments as fig_leaderboard.
ORANGE = "#d55e00"
BLUE = "#0072b2"
SKY = "#56b4e9"
INK = "#0b0b0b"
INK_SOFT = "#4a4845"
GRID = "#d8d6d1"

REGIMES = ["random", "modulo", "contiguous"]


def parse_log(path):
    """-> {regime: (same_position, neighbour_k0, neighbour_k4)}"""
    text = open(path, encoding="utf-8").read()

    def row(tag):
        m = re.search(r"^%s\b.*?([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[\d.]+\s*$"
                      % re.escape(tag), text, re.M)
        if not m:
            raise SystemExit("could not find the %r row in %s" % (tag, path))
        return [float(g) for g in m.groups()]

    k0 = row("k = 0")
    k4 = row("k = 4")
    m = re.search(r"same-position leakage.*?random\s+([\d.]+)\s+"
                  r"modulo\s+([\d.]+)\s+contiguous\s+([\d.]+)", text)
    if not m:
        raise SystemExit("could not find the same-position line in %s" % path)
    same = [float(g) for g in m.groups()]
    return {r: (same[i], k0[i], k4[i]) for i, r in enumerate(REGIMES)}


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "derived", "figures")
    vals = parse_log(LOG)

    series = [
        ("shares a residue with train",      ORANGE, 0),
        ("within 8 Å of train",         BLUE,   1),
        ("within 8 Å, backbone deleted", SKY,   2),
    ]

    fig, ax = plt.subplots(figsize=(7.2, 1.46))
    h = 0.21                      # bar height; the 0.02 gaps are the spacers
    base = np.arange(len(REGIMES))[::-1]   # random at the top
    for k, (label, color, idx) in enumerate(series):
        y = base + (1 - k) * (h + 0.045)
        v = [vals[r][idx] for r in REGIMES]
        ax.barh(y, v, height=h, color=color, linewidth=0, label=label,
                zorder=3)
        for yi, vi in zip(y, v):
            # a zero bar draws nothing, so its label carries the series
            # colour -- otherwise the row reads as missing, not as 0.000
            ax.text(vi + 0.012, yi, "%.3f" % vi, va="center", ha="left",
                    fontsize=6.9, zorder=4,
                    color=color if vi < 0.0005 else INK_SOFT)

    ax.set_yticks(base)
    ax.set_yticklabels([r for r in REGIMES], fontsize=9, color=INK)
    ax.set_xlim(0, 1.13)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(labelsize=8, colors=INK_SOFT, length=3)
    ax.set_facecolor("white")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.xaxis.grid(True, color=GRID, lw=0.6, alpha=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3,
              frameon=False, fontsize=8.2, labelcolor=INK_SOFT,
              handlelength=1.0, handleheight=0.9, columnspacing=1.5,
              borderpad=0.0, handletextpad=0.5)

    path = os.path.join(out_dir, "fig_leakage_report.pdf")
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.replace(".pdf", ".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote %s" % path)


if __name__ == "__main__":
    main()
