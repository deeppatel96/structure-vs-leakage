#!/bin/bash
# Seeds 1 and 2 for both arms on the leave-one-group-out regime, which is the
# only number the structure claim rests on. Seed 0 already exists for both, so
# this gives n=3 per arm.
#
# LOGO only, because it is the expensive regime and the only contested one:
# the GAT arm takes ~190 min per seed (message passing over edges), the
# edge-free arm ~5 min.
set -u
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }

note ""
note "--- Phase E: seed replicates, LOGO regime only ---"

# cheap arm first, so the comparison is available early
for seed in 1 2; do
  for mode in nostruct gat; do
    if [ "$mode" = "nostruct" ]; then FLAG="--no-structure"; else FLAG=""; fi
    name="E_${mode}_seed${seed}"
    note "START  $name"
    t0=$SECONDS
    $PY scripts/08_gat_model.py \
        scripts/selected_assays.txt "$FOLDS" \
        derived/embeddings derived/graphs scripts/protein_groups.tsv \
        derived/results $FLAG --tag=subset --seed=$seed --regimes=logo \
        > "derived/logs/${name}.log" 2>&1
    if [ $? -eq 0 ]; then
        note "OK     $name ($(( (SECONDS-t0)/60 ))m)"
    else
        note "FAILED $name"
    fi
  done
done
note "=== seed replicates complete ==="
