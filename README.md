# structure-vs-leakage

**Does 3D protein structure improve variant effect prediction? Only once evaluation
leakage is removed.**

A leakage-controlled benchmark of a graph attention network over protein contact
maps, on 95 deep mutational scanning (DMS) assays from
[ProteinGym](https://proteingym.org) v1.3.

## The result

Adding contact edges to an ESM-2 model buys almost nothing under the random splits
the field usually reports, and a real improvement under splits that remove
position leakage. Same model, same data, same 95 assays — only the split changes.

| split | ESM-2 + graph | ESM-2, no edges | Δ from structure |
|---|---|---|---|
| random | 0.664 | 0.661 | **−0.002** |
| modulo | 0.535 | 0.513 | **+0.027** |
| contiguous | 0.433 | 0.407 | **+0.030** |
| leave-one-protein-group-out | 0.409 | 0.402 | +0.007 |

Mean Spearman ρ across 95 assays. The Δ column uses ProteinGym's type-balanced
convention (average within function type, then across); the first two columns are
plain means. Both conventions are in `derived/figures/leaderboard.csv` — the
balanced numbers run ~0.045 lower across the board but leave every gap intact.

![leaderboard](derived/figures/fig_leaderboard.png)

The reason is mechanical. Under a random split, ~99.8% of test variants have a
different substitution **at the same residue position** sitting in the training
set, so a model can memorise a position's average effect and never consult the
fold. Remove that and the contact graph starts carrying its weight.

| split | test variants sharing a position with train | sharing a structural neighbour |
|---|---|---|
| random | 99.8% | 100.0% |
| modulo | 0.0% | 100.0% |
| contiguous | 0.0% | 59.0% |

### Against the published leaderboard

All 95 assays are shared with ProteinGym's published supervised benchmark, so the
comparison is like-for-like. On the contiguous split this model places 11th of 13
(0.400 type-balanced, against Kermut's 0.575); on modulo, 5th; on random, 4th.

The contribution here is the evaluation argument, not a leaderboard win. A model
that scores below Kermut while showing that the structure signal everyone reports
is mostly an artefact of how the test set was drawn is making a different claim
than a model that climbs the table.

## Why this matters beyond proteins

Same-position leakage is to DMS what same-locus leakage is to regulatory genomics,
and the regulatory half of the field got there first — chromosome-holdout is
already its convention. See
[LOCO-EPI](https://arxiv.org/abs/2504.00306) (enhancer–promoter models "drop
drastically" under leave-one-chromosome-out),
[hashFrag](https://doi.org/10.1101/2025.01.22.634321) (homology-based leakage in
genome-trained sequence models), and
[Schreiber et al. 2020](https://doi.org/10.1186/s13059-020-02177-y), whose
mechanism is the same one as ours in a different modality: a model that sees the
same genomic loci in train and test "may falsely appear to perform well by
effectively memorizing the average activity associated with each locus." Swap
"locus" for "residue position" and that is the sentence this repo is about.

Protein variant effect prediction still reports random splits as headline numbers.

## Reproducing

Needs Python 3.11+, PyTorch, `transformers`, `biotite`, `scikit-learn`, `pandas`,
`matplotlib`. A GPU (CUDA or Apple MPS) matters a lot for steps 3 and 8.

Bulk inputs are not in this repo. Fetch ProteinGym's substitution DMS files and
PDB structures into `data/` first — see `scripts/01_select_assays.py` for the
layout it expects.

```bash
python scripts/01_select_assays.py      # pick the 95 assays
python scripts/02_validate_structures.py # check PDB residues match the DMS mutants
python scripts/03_extract_embeddings.py  # ESM-2 650M, L x 1280 per protein
python scripts/04_build_graphs.py        # 8 A Cb contact graphs
python scripts/05_eda_splits.py          # the leakage audit table above
python scripts/06_ridge_baseline.py      # ridge baseline, all four splits
python scripts/07_protein_groups.py      # homology grouping for LOGO

bash scripts/run_within_assay_full.sh    # the headline runs (~38 h on an M-series GPU)
python scripts/12_leaderboard.py         # the comparison figure and CSV
```

`derived/results/*.json` is committed, so `12_leaderboard.py` and the figure
scripts run without repeating the 38 hours.

**One trap:** `08_gat_model.py` writes `results_<tag>.json` fresh on every
invocation. Reusing a `--tag` across runs silently destroys the previous run's
results. Give each experiment its own tag.

## Method, briefly

- **Features.** ESM-2 650M per-residue embeddings (1280-d), mutation site plus
  its structural neighbourhood.
- **Model.** 3-layer GATv2, 128 hidden, 4 heads, 661,505 parameters. Context is
  encoded over the contact graph, then the mutation is scored.
- **Ablation.** The "no edges" arm is the identical network with the contact graph
  stripped, isolating what structure contributes.
- **Splits.** ProteinGym's `fold_random_5`, `fold_modulo_5`, `fold_contiguous_5`,
  plus a custom leave-one-group-out over 65 homology groups (Smith–Waterman,
  BLOSUM62, Rost 1999 twilight-zone criteria) built from the 76 distinct proteins.
- **Targets.** Z-scored per assay for training; Spearman is rank-based, so the
  z-scoring cannot affect the reported metric.

## Layout

```
scripts/    numbered pipeline, 01 -> 12
derived/
  results/  per-assay Spearman for every run (committed)
  figures/  paper figures (committed)
report/     LaTeX source for the write-up
docs/       reading list with DOIs
```

## Caveats

- 95 assays, not ProteinGym's full 217 — limited to those with a usable structure.
- The structure effect is small in absolute terms (+0.03). The claim is about its
  *dependence on the split*, not that contact graphs are a large win.
- Single seed for the 95-assay runs. The 12-assay ablations were run across three
  seeds (σ ≈ 0.008), which is the basis for calling the random-split Δ noise.

---

CS4762 Machine Learning for Functional Genomics, Columbia University.
