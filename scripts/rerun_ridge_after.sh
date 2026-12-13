#!/bin/bash
# The full-scale ridge baseline (A6) started before the homology gate was
# tightened from 80 to 120 aligned residues, so it ran against a grouping that
# over-merged three unrelated protein pairs. This waits for the overnight
# driver to finish, then reruns A6 against the corrected groups so every
# reported number comes from the same definition.
set -u
cd "$(dirname "$0")/.." || exit 1

PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }

while pgrep -f "run_overnight.sh" > /dev/null; do
    sleep 60
done

note ""
note "--- Phase D: ridge rerun against corrected homology groups ---"
note "START  D1_ridge_full_corrected"
t0=$SECONDS

"$HOME/miniforge3/envs/ml4fg/bin/python" -I -u scripts/06_ridge_baseline.py \
    scripts/selected_assays_full.txt \
    data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions \
    derived/embeddings \
    scripts/protein_groups_full.tsv \
    derived/figures_full > derived/logs/D1_ridge_full_corrected.log 2>&1

if [ $? -eq 0 ]; then
    note "OK     D1_ridge_full_corrected ($(( (SECONDS-t0)/60 ))m)"
else
    note "FAILED D1_ridge_full_corrected -- see derived/logs/D1_ridge_full_corrected.log"
fi
note "=== all work complete ==="
