"""
A controlled test of same-position leakage, at fixed training-set size.

Suggestion (i) of the interim-report peer review (Xiang Fu):

    "Hold out one substitution at each of a few positions for testing and
     create two training sets. One would include the other substitutions at
     those positions, and the other would include an equal number of
     substitutions from elsewhere in the assay in their place. Fit ridge
     regression to each of these training sets and evaluate both models on
     the same test set."

Why this matters more than the split comparison it supplements. Comparing
random against contiguous splits changes two things at once: how much
same-position information the training set carries, AND how hard the test
set is. A contiguous block is one region of one protein and may simply be
harder to predict. So the 0.291 gap is an upper bound on leakage, not a
measurement of it, which is exactly the reviewer's objection.

This design changes one thing. The test set is IDENTICAL for both arms, and
the two training sets are the same size. The only difference is whether the
training rows sit at the test positions or somewhere else in the same assay.
Whatever Spearman separates them is the value of having seen the position,
with difficulty held constant.

    python3 scripts/18_sameposition_control.py        # from the repo root

Writes derived/results/sameposition_control.csv (per assay) and prints the
summary that goes in the report.
"""
import csv
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SELECTED = "scripts/selected_assays_full.txt"
FOLDS = ("data/x_cv_folds_singles_substitutions/"
         "cv_folds_singles_substitutions")
EMB = "derived/embeddings"
OUT = "derived/results/sameposition_control.csv"

DRAWS = 5           # random re-draws of the test positions per assay
MIN_POSITIONS = 40  # need enough test points for a meaningful Spearman


def _ridge():
    spec = importlib.util.spec_from_file_location(
        "ridge_baseline", os.path.join(HERE, "06_ridge_baseline.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_assay(fold_path, embedding, aa_index):
    """X, y and the 1-based residue position of every measured variant."""
    rows = []
    with open(fold_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            token = row["mutant"].split(":")[0].strip()
            try:
                pos = int(token[1:-1])
            except (ValueError, IndexError):
                continue
            wt, alt = token[0], token[-1]
            if wt not in aa_index or alt not in aa_index:
                continue
            if not (1 <= pos <= embedding.shape[0]):
                continue
            rows.append((pos, wt, alt, float(row["DMS_score"])))

    d = embedding.shape[1]
    X = np.zeros((len(rows), d + 40), dtype=np.float32)
    y = np.zeros(len(rows), dtype=np.float32)
    pos = np.zeros(len(rows), dtype=np.int32)
    for i, (p, wt, alt, score) in enumerate(rows):
        X[i, :d] = embedding[p - 1]
        X[i, d + aa_index[wt]] = 1.0
        X[i, d + 20 + aa_index[alt]] = 1.0
        y[i] = score
        pos[i] = p
    return X, y, pos


def one_draw(X, y, pos, rng, fit_and_score):
    """One test set, two equally sized training sets. Returns (same, other)."""
    usable = [p for p in np.unique(pos) if (pos == p).sum() >= 2]
    if len(usable) < MIN_POSITIONS:
        return None
    rng.shuffle(usable)
    half = len(usable) // 2
    test_pos, other_pos = set(usable[:half]), set(usable[half:])

    # one held-out substitution at each test position
    test_idx = []
    for p in test_pos:
        cand = np.flatnonzero(pos == p)
        test_idx.append(cand[rng.randrange(len(cand))])
    test_idx = np.array(sorted(test_idx))

    in_test_pos = np.isin(pos, list(test_pos))
    held = np.zeros(len(pos), dtype=bool)
    held[test_idx] = True

    same_pool = np.flatnonzero(in_test_pos & ~held)       # same positions
    other_pool = np.flatnonzero(~in_test_pos)             # elsewhere
    n = min(len(same_pool), len(other_pool))
    if n < 50:
        return None
    same = rng.sample(list(same_pool), n)
    other = rng.sample(list(other_pool), n)

    a = fit_and_score(X[same], y[same], X[test_idx], y[test_idx])
    b = fit_and_score(X[other], y[other], X[test_idx], y[test_idx])
    if np.isnan(a) or np.isnan(b):
        return None
    return float(a), float(b), n, len(test_idx)


def main():
    import random as _random
    ridge = _ridge()
    selected = ridge.read_selected(SELECTED)
    index = ridge.read_index(os.path.join(EMB, "index.tsv"))

    results = []
    for dms_id, _stem, _category in selected:
        fold_path = os.path.join(FOLDS, dms_id + ".csv")
        if dms_id not in index or not os.path.exists(fold_path):
            continue
        key, _seq_len = index[dms_id]          # index is keyed by DMS_id
        emb_path = os.path.join(EMB, key + ".npy")
        if not os.path.exists(emb_path):
            continue
        embedding = np.load(emb_path)
        X, y, pos = load_assay(fold_path, embedding, ridge.AA_INDEX)

        rng = _random.Random(hash(dms_id) & 0xFFFF)
        draws = [one_draw(X, y, pos, rng, ridge.fit_and_score)
                 for _ in range(DRAWS)]
        draws = [d for d in draws if d]
        if not draws:
            continue
        same = float(np.mean([d[0] for d in draws]))
        other = float(np.mean([d[1] for d in draws]))
        results.append((dms_id, same, other, same - other,
                        int(np.mean([d[2] for d in draws])),
                        int(np.mean([d[3] for d in draws]))))
        print("  %-44s same %.3f  elsewhere %.3f  delta %+.3f"
              % (dms_id[:44], same, other, same - other))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["DMS_id", "rho_train_same_position",
                    "rho_train_elsewhere", "delta", "n_train", "n_test"])
        w.writerows(results)

    d = [r[3] for r in results]
    if not d:
        sys.exit("no assay produced a usable draw")
    from scipy.stats import wilcoxon
    import statistics as st
    import math
    m, sd = st.mean(d), st.stdev(d)
    se = sd / math.sqrt(len(d))
    print("\nControlled same-position test, %d assays, %d draws each"
          % (len(d), DRAWS))
    print("  training on the SAME positions as the test variants: %.4f"
          % st.mean([r[1] for r in results]))
    print("  training on an equal number from ELSEWHERE:          %.4f"
          % st.mean([r[2] for r in results]))
    print("  paired difference %+.4f   95%% CI [%+.4f, %+.4f]   p = %.2g"
          % (m, m - 1.986 * se, m + 1.986 * se, wilcoxon(d).pvalue))
    print("  same-position training wins on %d of %d assays"
          % (sum(x > 0 for x in d), len(d)))
    print("\n  Test set and training-set size are identical across the two")
    print("  arms, so this is the value of having seen the position itself,")
    print("  with test difficulty held constant. Wrote %s" % OUT)


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
