#!/bin/bash
# The comparison the report is missing: the GAT on all 95 assays, LOGO only.
# Every GAT number so far is on the 12-assay subset, while the corrected ridge
# baseline scores 0.383 on 95 -- so without this the model cannot be compared
# to its own baseline. LOGO only, because that is the regime that matters and
# the four-regime sweep took 559 min on 12 assays.
set -u
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }
step() {
    local name="$1"; shift
    note "START  $name"; local t0=$SECONDS
    if "$@" > "derived/logs/${name}.log" 2>&1; then
        note "OK     $name  ($(( (SECONDS-t0)/60 ))m)"
    else
        note "FAILED $name -- see derived/logs/${name}.log"
    fi
}
note ""
note "--- Phase H: 95-assay GAT, LOGO only ---"
step H1_gat_full_logo $PY scripts/08_gat_model.py scripts/selected_assays_full.txt \
    "$FOLDS" derived/embeddings derived/graphs scripts/protein_groups_full.tsv \
    derived/results --tag=full --regimes=logo
step H2_noedge_full_logo $PY scripts/08_gat_model.py scripts/selected_assays_full.txt \
    "$FOLDS" derived/embeddings derived/graphs scripts/protein_groups_full.tsv \
    derived/results --no-structure --tag=full --regimes=logo
note "=== Phase H complete ==="
