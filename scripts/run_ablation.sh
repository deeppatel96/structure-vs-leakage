#!/bin/bash
# The structure-free ablation for the 12-assay subset. Settings are identical
# to the completed B1 GAT run (25 epochs, all four regimes, same seeds) so the
# only difference between the two is whether spatial edges exist.
set -u
cd "$(dirname "$0")/.." || exit 1
PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }

note ""
note "--- Phase B2 (retry): structure-free ablation, 12-assay subset ---"
note "START  B2_nostruct_subset"
t0=$SECONDS
"$HOME/miniforge3/envs/ml4fg/bin/python" -I -u scripts/08_gat_model.py \
    scripts/selected_assays.txt \
    data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions \
    derived/embeddings derived/graphs scripts/protein_groups.tsv \
    derived/results --no-structure --tag=subset \
    > derived/logs/B2_nostruct_subset.log 2>&1
rc=$?
if [ $rc -eq 0 ]; then
    note "OK     B2_nostruct_subset ($(( (SECONDS-t0)/60 ))m)"
else
    note "FAILED B2_nostruct_subset (exit $rc)"
fi
note "=== ablation complete: compare results_gat_subset.json vs results_mlp_nostruct_subset.json ==="
