#!/usr/bin/env python3
"""
Phase I: place our GAT against ProteinGym's published supervised baselines.

Every 95-assay number we had before this was leave-one-group-out, which nobody
else reports -- so there was no external comparison in the interim report. Phase I
re-ran both arms under ProteinGym's own within-assay CV schemes, which *are* on
the published leaderboard, on the identical 95 assays.

Two outputs:
  leaderboard.csv       tidy: method x regime x {plain mean, type-balanced mean}
  fig_leaderboard.pdf   panel A, where we land; panel B, the structure effect
                        growing as position leakage is removed

Averaging: ProteinGym averages within coarse_selection_type and then across the
five types, so the 50 OrganismalFitness assays do not dominate. We report that
convention *and* the plain mean, because our own earlier numbers were plain means
and the two differ by about 0.045.

Usage:
    python 12_leaderboard.py [out_dir]
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "derived", "results")
PUBLISHED = os.path.join(
    ROOT, "data", "proteingym_repo", "benchmarks",
    "DMS_supervised", "substitutions", "Spearman",
)
REFERENCE = os.path.join(
    ROOT, "data", "proteingym_repo", "reference_files", "DMS_substitutions.csv"
)

REGIMES = ["fold_random_5", "fold_modulo_5", "fold_contiguous_5"]
REGIME_LABEL = {
    "fold_random_5": "random",
    "fold_modulo_5": "modulo",
    "fold_contiguous_5": "contiguous",
}
OURS = {
    "Ours: ESM-2 + graph": "results_esm_graph_fullCV.json",
    "Ours: ESM-2, no edges": "results_esm_noedge_fullCV.json",
}
TYPE_ORDER = ["OrganismalFitness", "Stability", "Activity", "Expression", "Binding"]

# Okabe-Ito, colourblind-safe. Ours is orange so it reads against the grey field.
ORANGE = "#d55e00"
BLUE = "#0072b2"
SKY = "#56b4e9"
GREY = "#9a9894"
INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#d9d8d4"


def type_balanced(series, types):
    """ProteinGym's convention: mean within each function type, then across types."""
    df = pd.DataFrame({"rho": series, "type": types}).dropna()
    if df.empty:
        return np.nan
    return df.groupby("type")["rho"].mean().mean()


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "derived", "figures")
    os.makedirs(out_dir, exist_ok=True)

    ref = pd.read_csv(REFERENCE).set_index("DMS_id")["coarse_selection_type"]

    ours_raw = {}
    for label, fname in OURS.items():
        with open(os.path.join(RESULTS, fname)) as fh:
            ours_raw[label] = json.load(fh)

    rows = []
    for regime in REGIMES:
        pub = pd.read_csv(os.path.join(PUBLISHED,
                          f"DMS_substitutions_Spearman_DMS_level_{regime}.csv"))
        pub = pub.set_index("DMS_id")

        our_ids = list(ours_raw["Ours: ESM-2 + graph"][regime]["per_assay"])
        missing = [i for i in our_ids if i not in pub.index]
        if missing:
            raise SystemExit(f"{regime}: {len(missing)} of our assays absent from "
                             f"the published table, e.g. {missing[:3]}")
        sub = pub.loc[our_ids]
        types = ref.reindex(our_ids)
        if types.isna().any():
            raise SystemExit(f"{regime}: no selection type for "
                             f"{list(types[types.isna()].index[:3])}")

        for method in sub.columns:
            vals = pd.to_numeric(sub[method], errors="coerce")
            rows.append({
                "regime": REGIME_LABEL[regime], "method": method, "source": "published",
                "n": int(vals.notna().sum()),
                "plain_mean": vals.mean(),
                "balanced_mean": type_balanced(vals.values, types.values),
            })

        for label in OURS:
            per = ours_raw[label][regime]["per_assay"]
            vals = pd.Series([per[i] for i in our_ids], index=our_ids)
            rows.append({
                "regime": REGIME_LABEL[regime], "method": label, "source": "ours",
                "n": len(vals),
                "plain_mean": vals.mean(),
                "balanced_mean": type_balanced(vals.values, types.values),
            })

    tidy = pd.DataFrame(rows)
    csv_path = os.path.join(out_dir, "leaderboard.csv")
    tidy.to_csv(csv_path, index=False)

    # --- the structure effect, by regime, under both averaging conventions ---
    delta = []
    for regime in REGIMES:
        g = tidy[(tidy.regime == REGIME_LABEL[regime]) & (tidy.method == "Ours: ESM-2 + graph")].iloc[0]
        n = tidy[(tidy.regime == REGIME_LABEL[regime]) & (tidy.method == "Ours: ESM-2, no edges")].iloc[0]
        delta.append({
            "regime": REGIME_LABEL[regime],
            "graph": g.plain_mean, "noedge": n.plain_mean,
            "delta_plain": g.plain_mean - n.plain_mean,
            "delta_balanced": g.balanced_mean - n.balanced_mean,
        })

    # Phase H leave-one-group-out, for the full ladder. Plain mean only: LOGO has
    # no published counterpart, so the balanced convention buys nothing here.
    try:
        gl = json.load(open(os.path.join(RESULTS, "results_esm_graph_full.json")))["logo"]["mean"]
        nl = json.load(open(os.path.join(RESULTS, "results_esm_noedge_full.json")))["logo"]["mean"]
        delta.append({"regime": "LOGO", "graph": gl, "noedge": nl,
                      "delta_plain": gl - nl, "delta_balanced": np.nan})
    except (FileNotFoundError, KeyError) as exc:
        print(f"  (no LOGO results: {exc})")

    dd = pd.DataFrame(delta)
    dd.to_csv(os.path.join(out_dir, "structure_delta.csv"), index=False)

    print(f"\n=== Structure effect by split regime ({len(tidy[tidy.source=='ours'].regime.unique())} within-assay regimes) ===")
    print(dd.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    print("\n=== Where we land (type-balanced, ProteinGym convention) ===")
    for regime in ["random", "modulo", "contiguous"]:
        block = tidy[tidy.regime == regime].sort_values("balanced_mean", ascending=False)
        rank = list(block.method).index("Ours: ESM-2 + graph") + 1
        print(f"\n--- {regime}: ours ranks {rank}/{len(block)}")
        for _, r in block.iterrows():
            star = "  <<<" if r.source == "ours" else ""
            print(f"   {r.balanced_mean:.3f}  {r.method}{star}")

    _figure(tidy, dd, out_dir)
    print(f"\nwrote {csv_path}")


def _figure(tidy, dd, out_dir):
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(11.0, 4.4), gridspec_kw={"width_ratios": [1.65, 1.0]}
    )

    # Panel A: contiguous, the honest split, type-balanced.
    block = tidy[tidy.regime == "contiguous"].sort_values("balanced_mean")
    colors = [ORANGE if s == "ours" else GREY for s in block.source]
    y = np.arange(len(block))
    ax1.barh(y, block.balanced_mean, color=colors, height=0.72)
    ax1.set_yticks(y)
    ax1.set_yticklabels(block.method, fontsize=8.5, color=INK)
    for tick, src in zip(ax1.get_yticklabels(), block.source):
        if src == "ours":
            tick.set_color(ORANGE)
            tick.set_fontweight("bold")
    for yi, v in zip(y, block.balanced_mean):
        ax1.text(v + 0.008, yi, f"{v:.3f}", va="center", fontsize=8, color=INK_SOFT)
    ax1.set_xlim(0, max(block.balanced_mean) * 1.17)
    ax1.set_xlabel("Spearman ρ, type-balanced", fontsize=9, color=INK_SOFT)
    ax1.set_title("A  Contiguous split, 95 shared assays",
                  fontsize=10.5, color=INK, loc="left", pad=9)

    # Panel B: the structure effect growing as leakage is removed.
    order = ["random", "modulo", "contiguous"]
    sub = dd[dd.regime.isin(order)].set_index("regime").loc[order]
    x = np.arange(len(order))
    # Same averaging convention as panel A, so the two panels are comparable.
    vals = sub.delta_balanced.values
    ax2.bar(x, vals, color=[SKY, BLUE, ORANGE], width=0.6)
    span = max(vals) - min(min(vals), 0)
    for xi, v in zip(x, vals):
        off = 0.028 * span
        ax2.text(xi, v + (off if v >= 0 else -off), f"{v:+.3f}", ha="center",
                 va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK_SOFT)
    ax2.axhline(0, color=INK_SOFT, lw=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(order, fontsize=9, color=INK)
    ax2.set_ylim(min(min(vals), 0) - 0.17 * span, max(vals) + 0.17 * span)
    ax2.set_ylabel("Δ Spearman ρ from contact edges", fontsize=9, color=INK_SOFT)
    ax2.set_xlabel("position leakage: high → none", fontsize=8.5, color=INK_SOFT)
    ax2.set_title("B  Structure only pays once\n     leakage is removed",
                  fontsize=10.5, color=INK, loc="left", pad=9)

    for ax in (ax1, ax2):
        ax.set_facecolor("white")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=INK_SOFT, length=3)
    ax1.xaxis.grid(True, color=GRID, lw=0.6, alpha=0.7)
    ax2.yaxis.grid(True, color=GRID, lw=0.6, alpha=0.7)
    ax1.set_axisbelow(True)
    ax2.set_axisbelow(True)

    fig.tight_layout(w_pad=2.4)
    path = os.path.join(out_dir, "fig_leaderboard.pdf")
    fig.savefig(path, bbox_inches="tight")
    fig.savefig(path.replace(".pdf", ".png"), dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
