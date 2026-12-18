#!/bin/bash
# The two training runs the interim-report peer review asked for.
#
# Both are overnight jobs. Run them in this order: the first is short and
# answers a question the video deck currently gets wrong, the second is long
# and hardens the headline.
#
# 1. MUTATION PROPAGATION AT THE MATCHED CAP (~3-4 h estimated).
#    The reviewer asked: "run the model with full mutation propagation using
#    the same reduced training set and test folds to compare its rho with the
#    0.292 you obtained for the original model."
#
#    The report currently calls this comparison confounded, but the confound
#    it describes is capped-against-uncapped. Capped-against-capped is not
#    confounded, and the control already exists:
#    results_esm_graph_cap250_subset.json, LOGO mean 0.2921, which took only
#    2.1 minutes. Mutation propagation needs one graph replica per variant and
#    measured ~9 s per optimiser step, so budget a few hours at the same cap.
#
#    This is the only run that can decide whether "context-then-score loses
#    nothing" may be claimed at all. The deck asserts it today.
#
# 2. SEED REPLICATES, 95-ASSAY MODULO (~7 h).
#    Every 95-assay number in the paper is single-seed, so the per-assay
#    Wilcoxon describes assays within one training run rather than the
#    reproducibility of the effect. The only seed spread available today comes
#    from 12-assay LOGO and is borrowed. These two extra seeds replace it with
#    a real estimate at 95 assays.
#
#    Modulo is the affordable regime: 187 min for the graph arm and 21 for
#    no-edges, per seed. Contiguous is 965 min per graph seed -- a second
#    night, if there is one. It is commented out at the bottom.
#
# TAGS. --tag=X writes results_<features>_<struct>_X.json, and --seed=N
# appends _seedN. Nothing here collides with an existing file; check with
# `git status derived/results/` afterwards before trusting a run.

set -u
cd "$(dirname "$0")/.." || exit 1

PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
FULL="scripts/selected_assays_full.txt"
SUB="scripts/selected_assays.txt"
GRP_FULL="scripts/protein_groups_full.tsv"
GRP_SUB="scripts/protein_groups.tsv"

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
note "--- Phase J: answering the interim-report peer review ---"

# --- 1. mutation propagation, matched to the existing cap-250 control -------
step J1_mutprop_cap250_subset \
    $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings derived/graphs \
    "$GRP_SUB" derived/results --mutprop --max-train=250 --tag=subset \
    --regimes=logo

# --- 2. seed replicates, 95 assays, modulo only -----------------------------
for S in 1 2; do
    step "J2_gat_modulo_seed${S}" \
        $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
        "$GRP_FULL" derived/results --tag=fullCV --seed=$S \
        --regimes=fold_modulo_5

    step "J3_noedge_modulo_seed${S}" \
        $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
        "$GRP_FULL" derived/results --no-structure --tag=fullCV --seed=$S \
        --regimes=fold_modulo_5
done

note "=== Phase J complete ==="
note "then: python3 scripts/16_logo_power.py   # picks up the new seeds"

# --- optional, a second night: contiguous seed replicates -------------------
# The headline regime, but 965 min per graph seed against 187 for modulo.
#
# for S in 1; do
#     step "J4_gat_contiguous_seed${S}" \
#         $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
#         "$GRP_FULL" derived/results --tag=fullCV --seed=$S \
#         --regimes=fold_contiguous_5
#     step "J5_noedge_contiguous_seed${S}" \
#         $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs \
#         "$GRP_FULL" derived/results --no-structure --tag=fullCV --seed=$S \
#         --regimes=fold_contiguous_5
# done
