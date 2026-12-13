#!/usr/bin/env python3
"""
Sequence-only ridge regression baseline, evaluated under every split scheme.

This is the baseline the proposal promised, and it does double duty. Running
the same model under random / modulo / contiguous splits turns the structural
leakage measurement into a performance number: whatever Spearman the random
split buys over the contiguous one is leakage, not skill, because the model
is identical in all three runs.

Features are deliberately structure-free, so this is the thing the GAT has to
beat in order to justify the graph at all:
    [ ESM-2 embedding at the mutated residue  (1280) ,
      one-hot wild-type amino acid               (20) ,
      one-hot alternate amino acid              (20) ]

Four evaluation regimes:
  random / modulo / contiguous  -- 5-fold within each assay, ProteinGym's folds
  leave-one-group-out           -- hold out an entire homology group (see
                                   07_protein_groups.py) and train on the rest.
                                   Holding out a single ASSAY is not enough:
                                   RASK_HUMAN has two assays, so dropping one
                                   leaves the identical protein in training,
                                   and HRAS/KRAS are 86% identical paralogs.
                                   This is the only regime that tests
                                   generalization to an unseen protein.

Usage:
    python 06_ridge_baseline.py <selected_assays.txt> <cv_fold_dir> \
                                <embedding_dir> <protein_groups.tsv> <out_dir>
"""
import csv
import os
import sys

import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv.field_size_limit(10_000_000)

AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"
AA_INDEX = {a: i for i, a in enumerate(AMINO_ACIDS)}

FOLD_COLUMNS = ["fold_random_5", "fold_modulo_5", "fold_contiguous_5"]
REGIME_LABELS = {
    "fold_random_5": "Random",
    "fold_modulo_5": "Modulo",
    "fold_contiguous_5": "Contiguous",
    "lopo": "Leave-one-group-out",
}
REGIME_COLORS = {
    "fold_random_5": "#2a78d6",
    "fold_modulo_5": "#eb6834",
    "fold_contiguous_5": "#1baf7a",
    "lopo": "#6250d6",
}
ALPHAS = [1.0, 10.0, 100.0, 1000.0, 10000.0]
# At 95 assays a leave-one-group-out training matrix is ~540k x 1320 floats
# (2.9 GB), and StandardScaler doubles that. Subsample instead: ridge on 150k
# variants is statistically indistinguishable here and fits comfortably.
MAX_LOGO_TRAIN = 150_000

INK, INK_SOFT, GRID = "#0b0b0b", "#52514e", "#d9d8d4"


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


def read_index(path):
    mapping = {}
    with open(path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            dms_id, key, seq_len = line.rstrip("\n").split("\t")
            mapping[dms_id] = (key, int(seq_len))
    return mapping


def featurise(fold_path, embedding):
    """Build X, y, fold assignments and positions for one assay."""
    rows = []
    with open(fold_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            token = row["mutant"].split(":")[0].strip()
            try:
                pos = int(token[1:-1])
            except (ValueError, IndexError):
                continue
            wt, alt = token[0], token[-1]
            if wt not in AA_INDEX or alt not in AA_INDEX:
                continue
            if not (1 <= pos <= embedding.shape[0]):
                continue
            rows.append((pos, wt, alt, float(row["DMS_score"]),
                         {c: int(row[c]) for c in FOLD_COLUMNS}))

    n = len(rows)
    X = np.zeros((n, embedding.shape[1] + 40), dtype=np.float32)
    y = np.zeros(n, dtype=np.float32)
    folds = {c: np.zeros(n, dtype=np.int32) for c in FOLD_COLUMNS}

    for i, (pos, wt, alt, score, fold_map) in enumerate(rows):
        X[i, :embedding.shape[1]] = embedding[pos - 1]
        X[i, embedding.shape[1] + AA_INDEX[wt]] = 1.0
        X[i, embedding.shape[1] + 20 + AA_INDEX[alt]] = 1.0
        y[i] = score
        for c in FOLD_COLUMNS:
            folds[c][i] = fold_map[c]
    return X, y, folds


def fit_and_score(X_train, y_train, X_test, y_test):
    """Standardise on train only, pick alpha on a held-out slice of train."""
    scaler = StandardScaler().fit(X_train)
    Xtr = scaler.transform(X_train)
    Xte = scaler.transform(X_test)

    mu, sigma = y_train.mean(), y_train.std()
    sigma = sigma if sigma > 0 else 1.0
    ytr = (y_train - mu) / sigma

    # Small internal split for alpha selection, so test data never informs it.
    rng = np.random.default_rng(0)
    order = rng.permutation(len(ytr))
    cut = max(1, int(0.8 * len(order)))
    inner_tr, inner_va = order[:cut], order[cut:]

    best_alpha, best_score = ALPHAS[0], -np.inf
    for alpha in ALPHAS:
        model = Ridge(alpha=alpha).fit(Xtr[inner_tr], ytr[inner_tr])
        pred = model.predict(Xtr[inner_va])
        if len(inner_va) > 2 and np.std(pred) > 0:
            rho = spearmanr(pred, ytr[inner_va]).correlation
            if np.isfinite(rho) and rho > best_score:
                best_alpha, best_score = alpha, rho

    model = Ridge(alpha=best_alpha).fit(Xtr, ytr)
    pred = model.predict(Xte)
    if np.std(pred) == 0 or np.std(y_test) == 0:
        return float("nan")
    rho = spearmanr(pred, y_test).correlation
    return float(rho) if np.isfinite(rho) else float("nan")


def main(selected_path, fold_dir, embedding_dir, groups_path, out_dir):
    selected = read_selected(selected_path)
    index = read_index(os.path.join(embedding_dir, "index.tsv"))
    os.makedirs(out_dir, exist_ok=True)

    group_of = {}
    with open(groups_path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            dms_id, _stem, _depth, group = line.rstrip("\n").split("\t")
            group_of[dms_id] = group
    n_groups = len(set(group_of.values()))
    print(f"{len(group_of)} assays in {n_groups} homology groups")

    print("Loading features ...")
    data = {}
    for dms_id, _stem, category in selected:
        key, _ = index[dms_id]
        embedding = np.load(os.path.join(embedding_dir, f"{key}.npy"))
        X, y, folds = featurise(os.path.join(fold_dir, dms_id + ".csv"), embedding)
        data[dms_id] = (X, y, folds, category.strip().lower())
        print(f"  {dms_id[:44]:44} X={X.shape}")

    results = {regime: {} for regime in list(FOLD_COLUMNS) + ["lopo"]}

    # ---- within-assay cross-validation ----
    for regime in FOLD_COLUMNS:
        print(f"\n=== {REGIME_LABELS[regime]} (5-fold within assay) ===")
        for dms_id, (X, y, folds, _cat) in data.items():
            assign = folds[regime]
            scores = []
            for fold_id in np.unique(assign):
                test_mask = assign == fold_id
                if test_mask.sum() < 10 or (~test_mask).sum() < 50:
                    continue
                scores.append(fit_and_score(X[~test_mask], y[~test_mask],
                                            X[test_mask], y[test_mask]))
            scores = [s for s in scores if np.isfinite(s)]
            rho = float(np.mean(scores)) if scores else float("nan")
            results[regime][dms_id] = rho
            print(f"  {dms_id[:44]:44} rho={rho: .3f}")

    # ---- leave-one-group-out ----
    print(f"\n=== {REGIME_LABELS['lopo']} ({n_groups} groups) ===")
    for group in sorted(set(group_of.values())):
        members = [d for d in data if group_of[d] == group]
        X_tr_parts, y_tr_parts = [], []
        for dms_id, (X, y, _f, _c) in data.items():
            if group_of[dms_id] == group:
                continue
            # Standardise each training assay so scales are comparable.
            sigma = y.std() if y.std() > 0 else 1.0
            X_tr_parts.append(X)
            y_tr_parts.append((y - y.mean()) / sigma)
        X_tr = np.concatenate(X_tr_parts)
        y_tr = np.concatenate(y_tr_parts)
        if len(y_tr) > MAX_LOGO_TRAIN:
            keep = np.random.default_rng(0).choice(
                len(y_tr), MAX_LOGO_TRAIN, replace=False)
            X_tr, y_tr = X_tr[keep], y_tr[keep]
        for held_out in members:
            X_te, y_te, _f, _c = data[held_out]
            rho = fit_and_score(X_tr, y_tr, X_te, y_te)
            results["lopo"][held_out] = rho
            tag = f" [group of {len(members)}]" if len(members) > 1 else ""
            print(f"  {held_out[:44]:44} rho={rho: .3f}  "
                  f"(train n={len(y_tr):,}){tag}")

    # ---- summary ----
    print(f"\n=== Mean Spearman across the {len(rows)} assays ===")
    print(f"{'regime':26} {'mean rho':>9}  {'low':>7} {'medium':>7} {'high':>7}")
    summary = {}
    for regime in list(FOLD_COLUMNS) + ["lopo"]:
        values = [v for v in results[regime].values() if np.isfinite(v)]
        by_depth = {}
        for depth in ("low", "medium", "high"):
            sel = [results[regime][d] for d, (_X, _y, _f, c) in data.items()
                   if c == depth and np.isfinite(results[regime][d])]
            by_depth[depth] = float(np.mean(sel)) if sel else float("nan")
        summary[regime] = (float(np.mean(values)), by_depth)
        print(f"{REGIME_LABELS[regime]:26} {np.mean(values):>9.3f}  "
              f"{by_depth['low']:>7.3f} {by_depth['medium']:>7.3f} {by_depth['high']:>7.3f}")

    inflation = summary["fold_random_5"][0] - summary["fold_contiguous_5"][0]
    print(f"\nRandom minus contiguous: {inflation:+.3f} Spearman -- this gap is leakage, "
          f"not model skill.")

    # ---- figure ----
    regimes = list(FOLD_COLUMNS) + ["lopo"]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    xs = np.arange(len(regimes))
    values = [summary[r][0] for r in regimes]
    bars = ax.bar(xs, values, width=0.56,
                  color=[REGIME_COLORS[r] for r in regimes], linewidth=0)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.012,
                f"{value:.3f}", ha="center", va="bottom", fontsize=9, color=INK)
    style_axes(ax)
    ax.set_xticks(xs)
    ax.set_xticklabels([REGIME_LABELS[r].replace("Leave-one-group-out", "Leave-one-\ngroup-out")
                        for r in regimes], fontsize=8.5, color=INK)
    ax.set_ylabel("mean Spearman $\\rho$", fontsize=8.5, color=INK_SOFT)
    ax.set_ylim(0, max(values) * 1.25)
    ax.set_title("Sequence-only ridge baseline under four evaluation regimes",
                 fontsize=10, color=INK, pad=22, loc="left")
    ax.text(0, 1.015, "identical model and features throughout; only the train/test "
                      "split changes",
            transform=ax.transAxes, fontsize=7.5, color=INK_SOFT, ha="left", va="bottom")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(out_dir, f"fig_baseline_by_split.{ext}"), dpi=200,
                    bbox_inches="tight", facecolor="#fcfcfb")
    plt.close(fig)

    out_csv = os.path.join(out_dir, "ridge_baseline_results.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["DMS_id", "MSA_depth"] + [REGIME_LABELS[r] for r in regimes])
        for dms_id, (_X, _y, _f, category) in data.items():
            writer.writerow([dms_id, category] + [f"{results[r][dms_id]:.4f}" for r in regimes])
    print(f"\nWrote {out_csv}")
    print(f"Figure written to {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:6])
