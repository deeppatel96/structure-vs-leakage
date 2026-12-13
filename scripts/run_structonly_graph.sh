#!/bin/bash
# The remaining cell of the 2x2: one-hot residue identity WITH the spatial
# graph. This is the diagnostic for the redundancy hypothesis -- if the graph
# adds nothing even when ESM is absent, the problem is the graph, not
# redundancy with ESM.
set -u
cd "$(dirname "$0")/.." || exit 1
PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }
note "START  F_onehot_graph"
t0=$SECONDS
"$HOME/miniforge3/envs/ml4fg/bin/python" -I -u scripts/08_gat_model.py \
    scripts/selected_assays.txt \
    data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions \
    derived/embeddings derived/graphs scripts/protein_groups.tsv \
    derived/results --structure-only --tag=subset --regimes=logo \
    > derived/logs/F_onehot_graph.log 2>&1
[ $? -eq 0 ] && note "OK     F_onehot_graph ($(( (SECONDS-t0)/60 ))m)" || note "FAILED F_onehot_graph"
