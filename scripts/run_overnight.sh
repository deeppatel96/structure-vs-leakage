#!/bin/bash
# Overnight pipeline. Ordered so the highest-confidence work finishes first and
# every phase is independent -- a failure is logged and the next phase still
# runs. Everything writes incrementally, so partial results are usable.
#
#   Phase A  scale the validated pipeline from 12 to all 95 eligible assays
#   Phase B  GAT + structure-free ablation on the 12-assay subset
#   Phase C  GAT + ablation on all 95, honest splits first
#
# Logs: derived/logs/<step>.log     Progress: derived/logs/PROGRESS.txt

set -u
cd "$(dirname "$0")/.." || exit 1

PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
REF="data/proteingym_repo/reference_files/DMS_substitutions.csv"
STRUCT="data/x_ProteinGym_AF2_structures/ProteinGym_AF2_structures"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
SUB="scripts/selected_assays.txt"
FULL="scripts/selected_assays_full.txt"
GRP="scripts/protein_groups.tsv"
GRP_FULL="scripts/protein_groups_full.tsv"

mkdir -p derived/logs derived/figures_full derived/results

PROGRESS=derived/logs/PROGRESS.txt
: > "$PROGRESS"

note() {
    echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"
}

step() {
    local name="$1"; shift
    note "START  $name"
    local t0=$SECONDS
    if "$@" > "derived/logs/${name}.log" 2>&1; then
        note "OK     $name  ($(( (SECONDS - t0) / 60 ))m $(( (SECONDS - t0) % 60 ))s)"
    else
        note "FAILED $name  (exit $?) -- see derived/logs/${name}.log"
    fi
}

note "=== overnight run begins ==="
note "95-assay set: $(wc -l < "$FULL") assays"

# ---------------------------------------------------------------- Phase A
note ""
note "--- Phase A: scale pipeline to 95 assays ---"

step A1_validate_full      $PY scripts/02_validate_structures.py "$FULL" "$REF" "$STRUCT" "$FOLDS"
step A2_embeddings_full    $PY scripts/03_extract_embeddings.py "$FULL" "$REF" derived/embeddings
step A3_graphs_full        $PY scripts/04_build_graphs.py "$FULL" "$REF" "$STRUCT" derived/graphs 8.0
step A4_groups_full        $PY scripts/07_protein_groups.py "$FULL" "$REF" "$GRP_FULL" 0.30
step A5_leakage_full       $PY scripts/05_eda_splits.py "$FULL" "$REF" "$FOLDS" derived/graphs derived/figures_full
step A6_ridge_full         $PY scripts/06_ridge_baseline.py "$FULL" "$FOLDS" derived/embeddings "$GRP_FULL" derived/figures_full

# ---------------------------------------------------------------- Phase B
note ""
note "--- Phase B: GAT + ablation, 12-assay subset ---"

step B1_gat_subset         $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings derived/graphs "$GRP" derived/results --tag=subset
step B2_nostruct_subset    $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings derived/graphs "$GRP" derived/results --no-structure --tag=subset

# ---------------------------------------------------------------- Phase C
note ""
note "--- Phase C: GAT + ablation, all 95 assays (honest splits first) ---"

ORDER="fold_contiguous_5,logo,fold_modulo_5,fold_random_5"

step C1_gat_full           $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs "$GRP_FULL" derived/results --tag=full --regimes=$ORDER
step C2_nostruct_full      $PY scripts/08_gat_model.py "$FULL" "$FOLDS" derived/embeddings derived/graphs "$GRP_FULL" derived/results --no-structure --tag=full --regimes=$ORDER

note ""
note "=== overnight run complete ==="
note "results:  derived/results/*.json"
note "figures:  derived/figures_full/"
