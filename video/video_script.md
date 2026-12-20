# Video script — *Structure vs. leakage in variant effect prediction*

Deep Patel · CS4762 Machine Learning for Functional Genomics

**4 logical slides · 14 physical build slides · 337 spoken words (~3:04 at the measured 110 wpm, ~2:42 at 125).** The budget is 1 + 2N minutes for N = 1 student, so 3:00.

Each physical slide adds one element and carries only its own line in the presenter notes, so what you read while recording is the words for what is on screen. Advance with the right arrow; every advance is a build, never a new topic.

This file is generated from the deck's own notes. Edit narration in `video/build_deck.js`, rebuild, then regenerate — don't edit here.

---

## Cover — *Structure vs. leakage in variant effect prediction*

I'm Deep Patel. One question: how much reported accuracy in variant effect prediction survives a split that doesn't leak?

[~7 s]

## Slide 1 of 4 — Most missense variants have never been measured

### Build 1/2 — *the uncertainty gap*

Most missense variants have no interpretation. In BRCA1, eighty-nine percent of ClinVar entries are uncertain. Prediction is how that gap closes.

[~8 s]

### Build 2/2 — *what DMS measures, the data, and the assay types*

Deep mutational scanning measures them directly: ProteinGym's ninety-five assays, half a million variants, seventy-six proteins.

[~8 s]

## Slide 2 of 4 — Random splits grade on variants already seen

### Build 1/4 — *Random*

One real assay; outlined cells are the test set. Under ProteinGym's random fold — PreMode's too — every test variant has a sibling at the same residue in training.

[~14 s]

### Build 2/4 — *Modulo*

Split by position instead and that drops to zero. But every held-out residue still has a trained-on neighbour within eight ångströms. For a neighbourhood model, that leak is total.

[~12 s]

### Build 3/4 — *Contiguous*

Hold out one contiguous stretch and spatial leakage finally comes down — fifty-nine percent.

[~7 s]

### Build 4/4 — *Whole protein*

Hold out the whole protein and both leaks close. But is that gap leakage, or just harder test sets? So I ran it controlled — only the training rows moved. Worth 0.184 Spearman, on ninety-four of ninety-five.

[~18 s. The strongest number in the talk]

## Slide 3 of 4 — The same network, with and without the contact graph

### Build 1/3 — *sequence into ESM-2*

The model is deliberately minimal — I am testing the evaluation, not the architecture. ESM-2 encodes what evolution tolerates at each position.

[~9 s]

### Build 2/3 — *structure, the contact graph and the network*

Structure enters here: one node per residue, an edge wherever two alpha carbons sit within eight ångströms.

[~7 s]

### Build 3/3 — *the ablation cut*

Then I delete the edges and change nothing else: whatever gap opens is what structure is worth. Unlike PreMode, I score after message passing, not through it, and never split at random.

[~14 s. Point at the ablation slash, then the cards]

## Slide 4 of 4 — What structure is worth, and where it stops

### Build 1/4 — *random*

One dot per assay: the graph minus the same network with no edges. Under a random split, structure is worth nothing.

[~11 s]

### Build 2/4 — *modulo*

Close the same-position leak and they shift right. Plus 0.022.

[~6 s]

### Build 3/4 — *contiguous, and the leaderboard line*

Contiguous, plus 0.026. Nothing about the protein changed — only the model's chance to ignore it. Re-scored this way, ProteinGym's one-hot baseline drops from seventh of thirteen to last.

[~17 s. Slow down here]

### Build 4/4 — *across whole proteins, and the close*

But hold out a whole protein family and the gain nearly vanishes: plus 0.007. Structure helps — inside a protein you have already trained on. One seed, and why it shrinks is still open. What holds up is the measurement. Thank you.

[~21 s]

---

## Delivery notes

- **Introduce yourself in the first four words.** The handout asks for it
  explicitly, and it is already the opening of the cover slide. Hold the cover
  for the one sentence only — it is the one slide with nothing to look at.
- **Slide 2 is the argument.** Four clicks through the hold-out explorer, every
  one on a real assay. Don't rush builds 1 and 2 — the modulo step
  (same-residue leakage 0%, 8 Å leakage 100%) is the most important beat in the
  talk.
- **Say "modulo" specifically** when you say spatial leakage is total. Under
  contiguous it is 59%, not ~100%.
- **The leakage numbers on screen in slide 2 are one assay**, recomputed from
  that protein's real folds, so they will not match the 95-assay means in the
  report. Say "on this assay" at least once. The only 95-assay claim on the
  slide is the controlled test in the amber pill.
- **Point at the ablation slash** on slide 3's last build — the clay stroke
  cutting the structure arrow is the whole experiment in one mark.
- Slow down on slide 4 build 3; the one-hot result is the part an audience
  remembers.
- **Slide 4 build 4 is the one real topic change in the talk** — the per-assay
  strips give way to the leave-one-group-out bars. Nothing on screen announces
  it, so mark the turn out loud: that is the move from interpolation to
  transfer, and it is the last idea in the talk. Pause before "But hold out a
  whole protein family."

## If you run long

Cut, in this order:

1. Slide 2 build 3 (contiguous) — the figure still changes on screen.
2. Slide 4 build 3, the leaderboard sentence — the footer line carries it.
3. Slide 4 build 4, the single-seed caveat — but only if you must; it is the
   honest hedge on the closing number.

Everything else is already cut. The script ran 505 words at the first
rehearsal, which came in at 3:00 through slide 3 alone; it now runs about 330,
and the measured delivery rate it is budgeted against is ~110 wpm, not 160.

## If you run short

Add on slide 4 build 3: *"Rank correlation between the random and contiguous
leaderboards is 0.10 — fifty-four places of movement across thirteen methods."*
Or restore the twelve-assay caveat on build 4: *"Twelve assays, and every
interval too wide to say why it shrinks."*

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
