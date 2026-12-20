# Video script — *Structure vs. leakage in variant effect prediction*

Deep Patel · CS4762 Machine Learning for Functional Genomics

**3 logical slides · 10 physical build slides · 374 spoken words (~3:24 at the measured 110 wpm, ~3:00 at 125).** The budget is 1 + 2N minutes for N = 1 student, so 3:00.

Each physical slide adds one element and carries only its own line in the presenter notes, so what you read while recording is the words for what is on screen. Advance with the right arrow; every advance is a build, never a new topic.

This file is generated from the deck's own notes. Edit narration in `video/build_deck.js`, rebuild, then regenerate — don't edit here.

---

## Cover — *Structure vs. leakage in variant effect prediction*

Hi, I'm Deep Patel and I asked this question: Across ProteinGym's ninety-five deep mutational scanning assays, how much of our reported accuracy survives a split that doesn't leak?

[~12 s]

## Slide 1 of 3 — Random splits grade on variants already seen

### Build 1/3 — *Random*

To demonstrate the problem I'm showing a single real assay where rows are the variant residues, columns are the protein loci, and outlined cells are the held-out test set. Under ProteinGym's random fold, which PreMode also uses, every test variant has a sibling at the same residue in training.

[~27 s]

### Build 2/3 — *Modulo*

ProteinGym's fix is to split by position, and same-residue leakage drops to zero. But every held-out residue still has a trained-on neighbour within eight ångströms so a model that includes structure has total leakage.

[~20 s]

### Build 3/3 — *Whole protein, and the controlled test*

Hold out the whole protein and both forms of leakage go to zero. But that's one assay, so I ran a controlled version where the only thing that changed was whether the training rows came from those same residues. It inflates Spearman by point-184, on almost all the assays.

[~27 s. The strongest number in the talk]

## Slide 2 of 3 — The same network, with and without the contact graph

### Build 1/2 — *the whole pipeline*

I deliberately made the model minimal, because I'm testing the evaluation, not the architecture. Here, ESM-2 encodes what evolution tolerates at each position; structure comes in as one node per residue, with an edge wherever two alpha carbons sit within eight ångströms.

[~25 s]

### Build 2/2 — *the ablation cut*

Then I delete the edges and change nothing else, so whatever gap opens up is what structure is worth. Unlike PreMode, I hold out positions and homology groups rather than splitting at random.

[~20 s. Point at the ablation slash. The SSEmb card stands unspoken]

## Slide 3 of 3 — What structure is worth, and where it stops

### Build 1/4 — *random*

In this chart we draw one dot per assay of the difference in Spearman with and without the contact graph. Under a random split, structure is worth nothing.

[~11 s]

### Build 2/4 — *modulo*

But close the same-position leak and the distribution shifts slightly right, winning on eighty-three percent of assays instead of sixty-two.

[~12 s]

### Build 3/4 — *contiguous, and the leaderboard line*

And with a contiguous block held out, even more. Nothing about the protein changed — only the model's chance to ignore it. Re-scoring ProteinGym's leaderboard this way, one-hot falls from seventh to last.

[~20 s. Slow down here]

### Build 4/4 — *across whole proteins, and the close*

But hold out a whole protein family and the gain nearly vanishes, plus point-o-07. So this suggests that structure only helps inside a protein you've already trained on. In terms of future work, this would benefit from more random seeds and work on understanding exactly why it shrinks. What does hold up though, is the measurement. Thank you.

[~23 s]

---

## Delivery notes

- **Introduce yourself in the first four words.** The handout asks for it
  explicitly, and it is already the opening of the cover slide. Hold the cover
  for the one sentence only -- it is the one slide with nothing to look at.
- **Slide 1 is the argument** — three clicks through the hold-out explorer,
  every one on a real assay. Don't rush build 2: the modulo step (same-residue
  leakage 0%, 8 Å leakage 100%) is the most important beat in the talk.
- **Say "modulo" specifically** when you say spatial leakage is total. Under
  contiguous it is 59%, not ~100%.
- **The leakage numbers on screen in slide 1 are one assay**, recomputed from
  that protein's real folds, so they will not match the 95-assay means in the
  report. Say "on this assay" at least once. The only 95-assay claim on the
  slide is the controlled test in the amber pill.
- **Point at the ablation slash** on slide 2 build 2 — the clay stroke cutting
  the structure arrow is the whole experiment in one mark. The SSEmb card next
  to it is deliberately unspoken; let it sit there.
- Slow down on slide 3 build 3; the one-hot result is the part an audience
  remembers.
- **Slide 3 build 4 is the one real topic change in the talk** — the per-assay
  strips give way to the leave-one-group-out bars. Nothing on screen announces
  it, so mark the turn out loud: that is the move from interpolation to
  transfer, and it is the last idea in the talk. Pause before "But hold out a
  whole protein family."

## If you run long

Cut, in this order:

1. Slide 3 build 3, the one-hot sentence — the amber footer line says it.
2. Slide 1 build 1, "which PreMode also uses" — the explorer caption used to
   carry it and the point returns on slide 2.
3. Slide 3 build 4, the single-seed caveat — only if you must; it is the
   honest hedge on the closing number, and the figure caption repeats it.

Everything structural is already cut. The deck went from five logical slides
and 505 words to three and ~345, which is what the handout allows: 1 + 2N
minutes and the same number of slides, for N = 1.

## If you run short

Add on slide 3 build 3: *"Rank correlation between the random and contiguous
leaderboards is 0.10 — fifty-four places of movement across thirteen methods."*
Or on slide 1 build 3: *"The same-position gain is worth more than everything
the contact graph adds."*

## Where each claim comes from

| Claim | Source |
|---|---|
| 217 → 201 → 95 assays | funnel in `scripts/01_select_assays.py` |
| 547,826 single variants · 76 proteins · median 4,960 | `DMS_substitutions.csv` over the 95 selected |
| explorer: 87 residues, 1,653 variants, 372 contacts | `derived/graphs/A0A247D711_LISMN.npz` + the CV-fold CSV |
| one-assay leakage 100/100, 0/100, 0/61.1, 0/0 | recomputed by `scripts/14_explorer_shots.py` |
| 95-assay leakage 99.8% / 0% / 100% / 59% | `derived/logs/A5_leakage_full.log` |
| neighbour leakage 70% once backbone contacts go | `scripts/17_leakage_seqsep.py`, k = 4 |
| same-position control +0.184, 94/95 assays | `scripts/18_sameposition_control.py` |
| Δ +0.003 / +0.022 / +0.026, win rates, paired CIs | `derived/results/results_esm_{graph,noedge}_fullCV.json` |
| one-hot 0.602 (7th of 13) → 0.019 | `derived/figures/leaderboard.csv`, `balanced_mean` |
| LOGO at 95 assays +0.007, cluster CI [−0.002, +0.016] | `scripts/16_logo_power.py` over `results_esm_{graph,noedge}_full.json` |
| within-assay shift is ~10x run-to-run noise (3 seeds, 95 assays, modulo) | `scripts/16_logo_power.py`, section 5 |
| 100x cheaper = this design vs my own per-variant prototype | `report/report.tex` S2.2, 9 s/step measurement |
| within-assay minus LOGO +0.019, p = 2e-4 | `scripts/16_logo_power.py`, paired difference of differences |
| 12-assay arms +0.002 / −0.018 / −0.009 and their CIs | `scripts/16_logo_power.py` over `derived/results/*_subset*.json` |
| per-assay gain vs leakage, r = +0.06 (p = 0.54) | `scripts/16_logo_power.py` |

## Rebuild

```sh
python scripts/14_explorer_shots.py                                  # 4 explorer PNGs
python scripts/13_fig_slides.py derived/graphs derived/figures_slides # the rest
node video/build_deck.js                                             # the deck
```
