# Video script — *Structure vs. leakage in variant effect prediction*

Deep Patel · CS4762 Machine Learning for Functional Genomics

**5 logical slides · 17 physical build slides · 466 spoken words (~3:06 at 150 wpm, ~2:55 at 160).** The budget is 1 + 2N minutes for N = 1 student, so 3:00.

Each physical slide adds one element and carries only its own line in the presenter notes, so what you read while recording is the words for what is on screen. Advance with the right arrow; every advance is a build, never a new topic.

This file is generated from the deck's own notes. Edit narration in `video/build_deck.js`, rebuild, then regenerate — don't edit here.

---

## Cover — *Structure vs. leakage in variant effect prediction*

Hi, I'm Deep Patel. How much reported accuracy in variant effect prediction survives a split that doesn't leak?

[~8 s]

## Slide 1 of 5 — Most missense variants have never been measured

### Build 1/3 — *the uncertainty gap*

Most missense variants have no interpretation — in BRCA1, eighty-nine percent sit in ClinVar as uncertain. Prediction is how that gap closes.

[~10 s]

### Build 2/3 — *what DMS measures, and the data*

Deep mutational scanning measures them directly — nineteen substitutions at every residue. ProteinGym collects ninety-five: half a million variants, seventy-six proteins.

[~12 s]

### Build 3/3 — *what the assays measure*

Mostly organismal fitness and enzyme activity; ninety-five of two hundred seventeen pass my filters.

[~7 s]

## Slide 2 of 5 — Random splits grade on variants already seen

### Build 1/4 — *Random*

One real assay: columns are residues, rows substitutions, outlined cells the test set.

Under ProteinGym's own random fold — the split PreMode uses within a gene — every test variant has a sibling at the same residue in training.

[~13 s]

### Build 2/4 — *Modulo*

ProteinGym's fix is to split by position. Same-residue leakage goes to zero — but every held-out residue still has a trained-on neighbour within eight ångströms. For a model built on that neighbourhood, the leak is total.

[~15 s]

### Build 3/4 — *Contiguous*

Hold out a contiguous stretch and spatial leakage finally drops — sixty-one percent here, fifty-nine across all ninety-five.

[~8 s]

### Build 4/4 — *Whole protein*

Hold out the whole protein and both go to zero. These numbers are one assay. A controlled test says what the leak is worth: with the training data and the test set held fixed, sitting at the test positions is worth 0.184 Spearman — ninety-four of ninety-five assays.

[~20 s. This is the strongest number in the talk]

## Slide 3 of 5 — The same network, with and without the contact graph

### Build 1/4 — *sequence into ESM-2*

The design is deliberately minimal — I'm testing the evaluation, not the architecture. ESM-2 encodes what evolution tolerates at each position.

[~9 s]

### Build 2/4 — *structure into the contact graph*

Structure enters here: nodes are residues, edges join alpha carbons within eight ångströms.

[~6 s]

### Build 3/4 — *GATv2 and head*

Attention lets each residue weigh its contacts rather than average them. Every assay is graded by Spearman correlation.

[~9 s]

### Build 4/4 — *the ablation cut*

Then I delete the edges and change nothing else — that gap is what structure is worth. Scoring after message passing, not through it, made this a hundred times cheaper than my per-variant prototype.

[~12 s. Point at the red dashed line]

## Slide 4 of 5 — Structure’s value depends on the split

### Build 1/3 — *random*

Graph against no edges, one dot per assay. Under a random split the graph is worth three thousandths — the dots straddle zero.

[~10 s]

### Build 2/3 — *modulo*

Close the same-position leak and the distribution shifts right: plus 0.022, winning on eighty-three percent of assays instead of sixty-two.

[~9 s]

### Build 3/3 — *contiguous, and the leaderboard line*

Contiguous, plus 0.026. Nothing about the structure changed — only the chance to ignore it. On ProteinGym's published numbers, one-hot drops from seventh of thirteen to last.

[~13 s. Slow down here]

## Slide 5 of 5 — Across proteins, that value nearly vanishes

### Build 1/2 — *across whole proteins*

All of that was interpolation — positions held out of a protein the model knows. For transfer I hold out whole homology groups. The graph is worth seven thousandths: paired on the same assays, nineteen thousandths less than within an assay.

[~15 s]

### Build 2/2 — *why it shrinks is still open, and the close*

Why it shrinks, I can't say — these ablations run on twelve assays, where every interval is too wide to decide. And all of it is single-seed: the shift is about twice the run-to-run noise. What holds up is the measurement: the same network, worth less when the protein is new. Thank you.

[~19 s]

---

## Delivery notes

- **Introduce yourself in the first four words.** The handout asks for it
  explicitly, and it is already the opening of the cover slide. Hold the cover
  for the one sentence only -- it is the one slide with nothing to look at.
- **Slide 2 is the argument.** Four clicks through the hold-out explorer, every
  one on a real assay. Don't rush builds 1 and 2 — the modulo step
  (same-residue leakage 0%, 8 Å leakage 100%) is the most important beat in the
  talk.
- **Say "modulo" specifically** when you say spatial leakage is total. Under
  contiguous it is 59%, not ~100%.
- **The numbers on screen in slide 2 are one assay.** The grey line underneath
  gives the 95-assay means. That gap is the point of the caption, not a
  discrepancy — the explorer recomputes leakage from one protein's real folds,
  and one protein is not the average.
- Point at the red dashed ablation cut on slide 3's last build.
- Slow down on slide 4 build 3; the one-hot result is the part an audience
  remembers.
- **Slide 4 to slide 5 is the one real topic change in the talk** — per-assay
  strips give way to the leave-one-group-out bars, and the title changes with
  them. Mark the turn out loud: that is the move from interpolation to
  transfer, and it is the last idea in the talk.

## If you run long

Cut, in this order:

1. Slide 3 build 3 (attention and head) — the diagram already carries it.
2. Slide 1 build 3 (what the assays measure).
3. Slide 2 build 3 (contiguous) — the figure still changes on screen.
4. On slide 5 build 2, drop the single-seed sentence -- but only if you must;
   it is the honest caveat on the headline.

## If you run short

Add on slide 4 build 3: *"Rank correlation between the random and contiguous
leaderboards is 0.10 — fifty-four places of movement across thirteen methods."*

## Where each claim comes from

| Claim | Source |
|---|---|
| BRCA1 89.4% VUS (1,759 / 1,967); BRCA2 94.4% | published ClinVar analysis, cited on slide 1 |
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
| single-seed shift is ~2x run-to-run noise | `scripts/16_logo_power.py`, section 5 |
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
