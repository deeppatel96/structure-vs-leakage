#!/bin/bash
# Phase G: does the mutation need to interact with its structural environment?
#
# The 2x2 showed an 8 A contact graph adds +0.001 Spearman over ESM-2 alone on
# leave-one-group-out, and *hurts* when ESM is removed. The obvious objection
# is that context-then-score cannot represent the interaction at all: the graph
# runs on the wild-type protein, so it can say where a residue sits but not
# what happens when a particular substitution is placed there.
#
# Two tests of that objection, at very different cost.
#
#   G1-G3  --neighbor-readout, seeds 0/1/2. Keeps the shared context but pools
#          the mutated residue's contact neighbours with attention weights
#          computed from the substitution. Minutes per seed.
#   G4     the same arm with --no-structure, to confirm any gain comes from the
#          neighbourhood and not from the extra parameters the wider head adds.
#   G5/G6  full mutation propagation (--mutprop), which injects the
#          substitution before message passing and therefore needs one graph
#          replica per variant. Measured at ~9 s/step, so it only runs under a
#          hard --max-train cap -- and the cap starves it of data, which is
#          itself a confound. G5 is the matched control at the same cap, so the
#          pair is interpretable even though neither is comparable to G1-G3.
#
# Cheap arms first: if G1-G3 move the number, G5/G6 stop being load-bearing.

set -u
cd "$(dirname "$0")/.." || exit 1

PY="$HOME/miniforge3/envs/ml4fg/bin/python -I -u"
FOLDS="data/x_cv_folds_singles_substitutions/cv_folds_singles_substitutions"
SUB="scripts/selected_assays.txt"
GRP="scripts/protein_groups.tsv"
CAP=250

PROGRESS=derived/logs/PROGRESS.txt
note() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$PROGRESS"; }

step() {
    local name="$1"; shift
    note "START  $name"
    local t0=$SECONDS
    if "$@" > "derived/logs/${name}.log" 2>&1; then
        note "OK     $name  ($(( (SECONDS - t0) / 60 ))m)"
    else
        note "FAILED $name -- see derived/logs/${name}.log"
    fi
}

note ""
note "--- Phase G: mutation-environment interaction (LOGO only) ---"

for s in 0 1 2; do
    step "G$((s+1))_envattn_seed${s}" \
        $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings \
        derived/graphs "$GRP" derived/results \
        --neighbor-readout --tag=subset --seed=$s --regimes=logo
done

step G4_envattn_noedge \
    $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings \
    derived/graphs "$GRP" derived/results \
    --neighbor-readout --no-structure --tag=subset --regimes=logo

# Matched control at the cap, then the expensive arm. Control first so that if
# the mutprop run has to be killed for time, the pair is still half-populated
# and the cap's own effect on the baseline is known.
step G5_shared_cap${CAP} \
    $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings \
    derived/graphs "$GRP" derived/results \
    --max-train=$CAP --tag=subset --regimes=logo

step G6_mutprop_cap${CAP} \
    $PY scripts/08_gat_model.py "$SUB" "$FOLDS" derived/embeddings \
    derived/graphs "$GRP" derived/results \
    --mutprop --max-train=$CAP --tag=subset --regimes=logo

note "=== Phase G complete ==="
