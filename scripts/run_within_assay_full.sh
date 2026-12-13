#!/bin/bash
# Phase I: the GAT on all 95 assays under ProteinGym's own within-assay splits.
#
# Why this run exists. Every 95-assay number so far is leave-one-group-out,
# which is our own regime and which nobody else reports. ProteinGym publishes
# per-assay Spearman for eleven supervised models on the contiguous, modulo and
# random folds, for exactly these 95 assays, and those files are already on
# disk under data/proteingym_repo/benchmarks/. Running the same splits puts our
# model on that leaderboard instead of standing alone.
#
# It also completes the leakage ladder for our own model. Table 1 currently
# shows random -> contiguous for ridge only, so the claim that leakage inflates
# scores rests on the baseline rather than on the thing we built.
#
# Cost. Leave-one-group-out trains 65 models, one per held-out group, and took
# 62 h. A within-assay regime trains 5, one per fold, so each regime is roughly
# 5 h and a whole arm about 15 h.
#
# Contiguous runs first in both arms: it is the honest within-assay split and
# the one the leaderboard comparison needs, so a run cut short still delivers
# the headline. The graph arm runs before the edge-free arm for the same reason.
#
# NOTE ON THE TAG. --tag=fullCV, not --tag=full. The script writes
# results_<tag>.json fresh each run, so reusing "full" would destroy the
# leave-one-group-out results from Phase H. Those are also copied to
# derived/results/_backup/.

set -u
cd "$(dirname "$0")/.." || exit 1

PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
FULL="scripts/selected_assays_full.txt"
GRP="scripts/protein_groups_full.tsv"
ORDER="fold_contiguous_5,fold_modulo_5,fold_random_5"

PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$PROGRESS"; }
step() {
    local name="$1"; shift
    note "START  $name"; local t0=$SECONDS
    if "$@" > "derived/logs/${name}.log" 2>&1; then
        note "OK     $name  ($(( (SECONDS-t0)/3600 ))h $(( ((SECONDS-t0)%3600)/60 ))m)"
    else
        note "FAILED $name -- see derived/logs/${name}.log"
    fi
}

note ""
note "--- Phase I: 95 assays, within-assay splits, for the published comparison ---"

step I1_gat_full_withinassay \
    $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
    "$GRP" derived/results --tag=fullCV --regimes=$ORDER

step I2_noedge_full_withinassay \
    $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
    "$GRP" derived/results --no-structure --tag=fullCV --regimes=$ORDER

note "=== Phase I complete ==="
note "compare against: data/proteingym_repo/benchmarks/DMS_supervised/substitutions/Spearman/"
