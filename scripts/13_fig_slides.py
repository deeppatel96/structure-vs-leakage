#!/usr/bin/env python3
"""
Figures for the 3-minute video slides.

These are deliberately not the report figures. A slide figure has to read in
about three seconds from across a room, so these are larger, sparser, and
carry their own one-line annotation.

Several are written once per build step, so the deck can reveal them a piece
at a time. Within a set the axes are fixed, so nothing moves between steps.

Outputs (into <out_dir>):
    fig_slide_datastrip.png     what the 95 assays measure            (slide 1)
    fig_slide_graph.png         a real 8 A C-alpha contact graph      (slide 3)
    fig_slide_paired_{1,2,3}.png  the 95 per-assay deltas, one regime per step
                                  (slide 4)
    fig_slide_logo_{1,2}.png      the leave-one-group-out ablation    (slide 5)

Slide 2's four hold-out-explorer panels come from scripts/14_explorer_shots.py.

Every number is read from derived/ -- leaderboard.csv, structure_delta.csv and
the result JSONs -- so a slide cannot drift from the report.

Usage:
    python 13_fig_slides.py <graph_dir> <out_dir>
"""
import math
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



# --------------------------------------------------------------------------
# Results figures. Every number below is read from derived/, never typed in,
# so a slide cannot drift from the report.
# --------------------------------------------------------------------------

REGIME_LABEL = {
    "random": "Random",
    "modulo": "Modulo",
    "contiguous": "Contiguous",
    "LOGO": "Unseen protein",
}

FOLD_KEY = {
    "random": "fold_random_5",
    "modulo": "fold_modulo_5",
    "contiguous": "fold_contiguous_5",
}


def _bare(ax):
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, labelcolor=MUTED)
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, color="#E8EDF2", linewidth=1)
    ax.xaxis.grid(False)


def _load(path):
    import json
    with open(path) as fh:
        return json.load(fh)


# --------------------------------------------------------------------------
# Slide 1: what the 95 assays are
# --------------------------------------------------------------------------

def fig_datastrip(selected_path, reference_csv, out_path):
    """One slim stacked bar: what kind of experiment the 95 assays are."""
    import csv as _csv
    import re as _re
    from collections import Counter

    _csv.field_size_limit(10_000_000)
    ids = []
    with open(selected_path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                ids.append(line.rstrip("\n").split("\t")[0])

    ref = {}
    with open(reference_csv, encoding="utf-8") as fh:
        for r in _csv.DictReader(fh):
            ref[r["DMS_id"]] = r

    kinds = Counter(ref[i]["coarse_selection_type"].strip() for i in ids)
    items = sorted(kinds.items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in items)

    shades = [TEAL, "#3E8FAC", "#6FAEC4", "#A3CBD9", "#C9DCE6"]
    fig, ax = plt.subplots(figsize=(7.6, 0.44), dpi=400)
    left, small = 0.0, []
    for (label, v), col in zip(items, shades):
        ax.barh(0, v, left=left, height=0.56, color=col, linewidth=0)
        pretty = _re.sub(r"(?<=[a-z])(?=[A-Z])", " ",
                         label.replace("_", " ")).capitalize()
        if v / total > 0.085:
            ax.text(left + v / 2, 0, f"{pretty}  {v}", ha="center",
                    va="center", fontsize=6.0, color="white",
                    fontweight="bold")
        else:
            # Too narrow for a label inside -- collected and printed once,
            # right-aligned underneath, so the strip needs no sidecar text.
            small.append(f"{pretty.lower()} {v}")
        left += v
    if small:
        ax.text(total, -0.42, "plus " + "  \u00b7  ".join(small), ha="right",
                va="top", fontsize=5.4, color="#8A97A6")

    ax.set_xlim(0, total)
    ax.set_ylim(-0.95, 0.33)
    ax.axis("off")
    fig.subplots_adjust(left=0.004, right=0.996, top=0.98, bottom=0.02)
    fig.savefig(out_path, dpi=300, transparent=True)
    plt.close(fig)
    print("wrote", out_path, dict(items))
    return dict(items)


# --------------------------------------------------------------------------
# Slide 3: the published leaderboard, reshuffled by the split
# --------------------------------------------------------------------------

def fig_paired(graph_json, noedge_json, out_path, delta_csv=None,
               step=3):
    """95 per-assay deltas per regime: is the gain bigger than the noise?"""
    import statistics
    from scipy.stats import wilcoxon

    g, n = _load(graph_json), _load(noedge_json)
    order = ["random", "modulo", "contiguous"]
    rng = np.random.default_rng(1)

    balanced = {}
    if delta_csv:
        import csv as _csv
        with open(delta_csv) as fh:
            for r in _csv.DictReader(fh):
                if r["delta_balanced"]:
                    balanced[r["regime"]] = float(r["delta_balanced"])

    # fix the x range across every build step from the full data, or the axis
    # would rescale between steps and the dots would appear to jump
    alld = []
    for reg in order:
        k = FOLD_KEY[reg]
        pg, pn = g[k]["per_assay"], n[k]["per_assay"]
        alld += [pg[a] - pn[a] for a in sorted(set(pg) & set(pn))]
    lo, hi = min(alld), max(alld)
    pad = 0.055 * (hi - lo)

    fig, axes = plt.subplots(3, 1, figsize=(10.6, 4.9), dpi=300, sharex=True)
    axes[0].set_xlim(lo - pad, hi + pad)
    stats = {}
    for row, (ax, reg) in enumerate(zip(axes, order), 1):
        shown = row <= step
        k = FOLD_KEY[reg]
        pg, pn = g[k]["per_assay"], n[k]["per_assay"]
        keys = sorted(set(pg) & set(pn))
        d = np.array([pg[a] - pn[a] for a in keys])
        mean = float(d.mean())
        wins = int((d > 0).sum())
        _, p = wilcoxon(d)
        # 95% CI on the paired mean. The Wilcoxon p is computed for the
        # printout only -- it describes assays within ONE training run, so it
        # is not the number to put on a slide.
        se = float(d.std(ddof=1)) / math.sqrt(len(d))
        ci = (mean - 1.986 * se, mean + 1.986 * se)
        stats[reg] = (mean, wins, len(d), p)

        pct = 100 * wins / len(d)
        if not shown:
            # Keep the row's frame on screen rather than leaving a hole: the
            # axes are pinned across builds, so an empty row reads as a bug.
            ax.axvline(0, color="#EDF1F5", lw=1.3, zorder=1)
            ax.text(-0.012, 0.5, REGIME_LABEL[reg], transform=ax.transAxes,
                    ha="right", va="center", fontsize=13.5, color="#C9D3DD",
                    fontweight="bold")
        if shown:
            y = rng.normal(0, 0.085, len(d))
            ax.axvline(0, color="#C3CEDA", lw=1.3, zorder=1)
            ax.scatter(d[d <= 0], y[d <= 0], s=26, color=CLAY, alpha=0.55,
                       linewidths=0, zorder=2)
            ax.scatter(d[d > 0], y[d > 0], s=26, color=TEAL, alpha=0.55,
                       linewidths=0, zorder=2)
            ax.plot([mean, mean], [-0.42, 0.42], color=NAVY, lw=2.6, zorder=4,
                    solid_capstyle="round")
            ax.text(mean, 0.60, f"{mean:+.3f}", ha="center", va="bottom",
                    fontsize=12.5, fontweight="bold", color=NAVY)

            ax.text(-0.012, 0.5, REGIME_LABEL[reg], transform=ax.transAxes,
                    ha="right", va="center", fontsize=13.5, color=NAVY,
                    fontweight="bold")
            ax.text(1.013, 0.66, f"graph wins {wins}/{len(d)}",
                    transform=ax.transAxes, ha="left", va="center",
                    fontsize=10.5, color=INK)
            ax.text(1.013, 0.34, f"{pct:.0f}%", transform=ax.transAxes,
                    ha="left", va="center", fontsize=15, fontweight="bold",
                    color=TEAL if pct >= 75 else MUTED)
            ax.text(1.013, 0.03,
                    f"95% CI {ci[0]:+.3f} to {ci[1]:+.3f}",
                    transform=ax.transAxes, ha="left", va="center",
                    fontsize=9, color=MUTED)
            if reg == "random" and reg in balanced:
                # A plain-mean CI that clears zero by a thousandth invites the
                # wrong reading. Say that the sign flips with the convention.
                ax.text(1.013, -0.22,
                        f"{balanced[reg]:+.3f} type-balanced:\n"
                        "the sign flips with\nthe averaging convention",
                        transform=ax.transAxes, ha="left", va="top",
                        fontsize=8, color="#8A97A6", linespacing=1.25,
                        style="italic")

        ax.set_ylim(-0.75, 0.95)
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0, labelcolor=MUTED, labelsize=11)

    axes[-1].set_xlabel(
        "per-assay change in Spearman from adding the contact graph   "
        "(one dot = one assay, plain mean)",
        fontsize=10.5, color=MUTED, labelpad=8)

    if balanced and step >= 3:
        note = "type-balanced means, as in the report:  " + "   ".join(
            f"{REGIME_LABEL[r].lower()} {balanced[r]:+.3f}" for r in order
            if r in balanced)
        fig.text(0.088, 0.012, note, fontsize=9, color=MUTED, ha="left")

    fig.subplots_adjust(left=0.125, right=0.815, top=0.965, bottom=0.175,
                        hspace=0.18)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    for r, (m, w, nn, p) in stats.items():
        print(f"wrote {out_path} | {r}: mean {m:+.4f} wins {w}/{nn} p={p:.2e}")
    return stats


# --------------------------------------------------------------------------
# Slide 5: across unseen proteins, and why the null is not a boring null
# --------------------------------------------------------------------------

LOGO_ARMS = [
    ("ESM-2 (1280-d)\nnode features",
     ["results_gat_subset.json",
      "results_gat_subset_seed1.json",
      "results_esm_graph_subset_seed2.json"],
     ["results_mlp_nostruct_subset.json",
      "results_mlp_nostruct_subset_seed1.json",
      "results_esm_noedge_subset_seed2.json"],
     None),
    ("One-hot (20-d)\nnode features",
     ["results_onehot_graph_subset.json"],
     ["results_onehot_noedge_subset.json"],
     "graph is the only\ncontext there is"),
    ("ESM-2 + mutation-\nconditioned readout",
     ["results_esm_graph_envattn_subset.json",
      "results_esm_graph_envattn_subset_seed1.json",
      "results_esm_graph_envattn_subset_seed2.json"],
     ["results_esm_noedge_envattn_subset.json"],
     "built to use\nthe graph"),
]


def _logo_mean(results_dir, files):
    import statistics
    vals = [_load(os.path.join(results_dir, f))["logo"]["mean"] for f in files]
    sd = statistics.stdev(vals) if len(vals) > 2 else None
    return float(np.mean(vals)), sd, len(vals)


def _logo_ci(results_dir, gfiles, nfiles):
    """95% CI on the graph-minus-no-edges difference, paired per assay.

    This is the uncertainty that matters for the delta. The seed s.d. the
    arms used to carry is the spread of three seed MEANS -- about a third as
    wide -- and showing it beside a difference overstates the precision by
    that factor. scripts/16_logo_power.py prints the same numbers.
    """
    import statistics
    def per_assay(files):
        runs = [_load(os.path.join(results_dir, f))["logo"]["per_assay"]
                for f in files]
        return {a: float(np.mean([r[a] for r in runs])) for a in runs[0]}
    g, n = per_assay(gfiles), per_assay(nfiles)
    d = [g[a] - n[a] for a in sorted(set(g) & set(n))]
    half = 2.201 * statistics.stdev(d) / math.sqrt(len(d))   # t_.975, df = 11
    m = float(np.mean(d))
    return m, m - half, m + half


def fig_logo(results_dir, out_path, step=2):
    """Leave-one-group-out: no detectable transfer benefit, on 12 assays."""
    labels, gm, nm, cis, notes = [], [], [], [], []
    for label, gfiles, nfiles, note in LOGO_ARMS:
        a, _, _ = _logo_mean(results_dir, gfiles)
        b, _, _ = _logo_mean(results_dir, nfiles)
        labels.append(label)
        gm.append(a); nm.append(b)
        cis.append(_logo_ci(results_dir, gfiles, nfiles))
        notes.append(note)

    y = np.arange(len(labels))[::-1].astype(float)
    h = 0.3
    fig, ax = plt.subplots(figsize=(9.4, 4.3), dpi=300)

    ax.barh(y + h / 2 + 0.015, gm, h, color=TEAL,
            label="with 8 Å contact graph", zorder=3)
    ax.barh(y - h / 2 - 0.015, nm, h, color=PALE, label="no edges", zorder=3)

    for yi, a, b, (dm, lo, hi), note in zip(y, gm, nm, cis, notes):
        ax.text(a + 0.012, yi + h / 2 + 0.015, f"{a:.3f}", va="center",
                fontsize=11, color=INK)
        ax.text(b + 0.012, yi - h / 2 - 0.015, f"{b:.3f}", va="center",
                fontsize=11, color=INK)
        d = a - b
        # all three deltas are indistinguishable from zero, so none of them
        # gets the alarm colour -- that would read as a finding
        ax.text(0.405, yi + 0.07, f"{d:+.3f}", va="center", ha="left",
                fontsize=15, fontweight="bold", color=MUTED)
        # every interval spans zero, and all three span the within-assay
        # effect too -- say so rather than let the point estimate stand alone
        ax.text(0.405, yi - 0.19, f"95% CI\n{lo:+.3f} to {hi:+.3f}",
                va="center", ha="left", fontsize=8.5, color=MUTED,
                linespacing=1.3)
        if note and step >= 2:
            ax.text(0.575, yi, note, va="center", ha="left", fontsize=9.5,
                    color=MUTED, linespacing=1.35, style="italic")

    ax.text(0.405, y[0] + 0.34, "what the\ngraph adds", va="bottom",
            ha="left", fontsize=10, color=MUTED, linespacing=1.3)

    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=11.5, color=NAVY, linespacing=1.4)
    ax.set_xlim(0, 0.76)
    ax.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax.tick_params(length=0, labelcolor=MUTED, labelsize=10.5)
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color="#EEF2F6", linewidth=1)
    ax.yaxis.grid(False)
    ax.set_xlabel("Spearman correlation, leave-one-group-out over 65 homology "
                  "groups\nintervals are 95% CIs on the difference, paired "
                  "over the 12 assays",
                  fontsize=10, color=MUTED, labelpad=8, linespacing=1.5)
    leg = ax.legend(frameon=False, fontsize=11, loc="lower left",
                    bbox_to_anchor=(0.0, 1.005), ncol=2, handlelength=1.3)
    for t in leg.get_texts():
        t.set_color(INK)

    fig.subplots_adjust(left=0.205, right=0.995, top=0.875, bottom=0.205)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    for lab, a, b, (dm, lo, hi) in zip(labels, gm, nm, cis):
        print(f"wrote {out_path} | {lab.splitlines()[0]}: "
              f"{a:.4f} vs {b:.4f} -> {a - b:+.4f} "
              f"[{lo:+.4f}, {hi:+.4f}]")


if __name__ == "__main__":
    graph_dir = sys.argv[1] if len(sys.argv) > 1 else "derived/graphs"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "derived/figures_slides"
    os.makedirs(out_dir, exist_ok=True)

    FIG = "derived/figures"
    RES = "derived/results"
    out = lambda n: os.path.join(out_dir, n)

    # slide 1
    fig_datastrip("scripts/selected_assays_full.txt",
                  "data/proteingym_repo/reference_files/DMS_substitutions.csv",
                  out("fig_slide_datastrip.png"))
    # slide 3 -- the model
    fig_graph(graph_dir, out("fig_slide_graph.png"))
    # slide 4 -- three build steps
    for k in (1, 2, 3):
        fig_paired(os.path.join(RES, "results_esm_graph_fullCV.json"),
                   os.path.join(RES, "results_esm_noedge_fullCV.json"),
                   out("fig_slide_paired_%d.png" % k),
                   delta_csv=os.path.join(FIG, "structure_delta.csv"), step=k)
    # slide 5 -- two build steps (LOGO)
    for k in (1, 2):
        fig_logo(RES, out("fig_slide_logo_%d.png" % k), step=k)
