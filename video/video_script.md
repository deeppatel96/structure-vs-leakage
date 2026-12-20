# Video script — *Structure vs. leakage in variant effect prediction*

Deep Patel · CS4762 Machine Learning for Functional Genomics

**5 logical slides · 15 physical build slides · 505 spoken words (~3:22 at 150 wpm, ~3:09 at 160).** The budget is 1 + 2N minutes for N = 1 student, so 3:00.

Each physical slide adds one element and carries only its own line in the presenter notes, so what you read while recording is the words for what is on screen. Advance with the right arrow; every advance is a build, never a new topic.

This file is generated from the deck's own notes. Edit narration in `video/build_deck.js`, rebuild, then regenerate — don't edit here.

---

## Cover — *Structure vs. leakage in variant effect prediction*

Hi, I'm Deep Patel. My question is simple: how much of the accuracy we report in variant effect prediction survives a split that doesn't leak?

[~9 s]

## Slide 1 of 5 — Most missense variants have never been measured

### Build 1/2 — *the uncertainty gap*

Here is why we care. Most missense variants have no interpretation — in BRCA1, eighty-nine percent sit in ClinVar marked uncertain. Prediction is how that gap closes.

[~10 s]

### Build 2/2 — *what DMS measures, the data, and the assay types*

Deep mutational scanning measures them directly, about nineteen substitutions at every residue. What you see here is ProteinGym's ninety-five assays with half a million variants across seventy-six proteins, measuring properties like fitness, enzyme activity, expression and more.

[~9 s]

## Slide 2 of 5 — Random splits grade on variants already seen

### Build 1/4 — *Random*

Now to demonstrate the problem I'm showing a single real assay where the rows are the varient residues, the columns are the protein loci and the outlined cells are the held-out test set. Under ProteinGym's random fold, which PreMode also uses within a gene, every test variant has a sibling at the same residue in training leading to 100% leakage from sequential position and structural neighborhood.

[~16 s]

### Build 2/4 — *Modulo*

ProteinGym's fix is to split by position, and you can see same-residue leakage drop to zero. But underneath, every held-out residue still has a trained-on neighbour within eight ångströms. For a model that's built on neighbourhoods, that leak is total.

[~15 s]

### Build 3/4 — *Contiguous*

If we hold out one contiguous stretch instead, and spatial leakage finally comes down quite a bit to sixty-one percent here, at an average of fifty-nine percent across all assays.

[~8 s]

### Build 4/4 — *Whole protein*

Hold out the whole protein and both forms of leakage go to zero. But this is for one assay, so I ran a controlled version of this, where we use the same test variants, the same training-set size, and the only thing changed was whether the training rows came from those same residues. What we discovered was that training on the same position across assays inflates Spearman rank correlation coefficient by point-184, on ninety-four of the ninety-five assays.

[~19 s. The strongest number in the talk]

## Slide 3 of 5 — The same network, with and without the contact graph

### Build 1/3 — *sequence into ESM-2*

For the model, I deliberately made it minimal, because I am testing the evaluation, not the architecture. ESM-2 encodes what evolution tolerates at each position.

[~9 s]

### Build 2/3 — *structure, the contact graph and the network*

Structure comes in here - there's one node per residue and an edge wherever two alpha carbons sit within eight ångströms.

[~7 s]

### Build 3/3 — *the ablation cut*

Then I delete the edges and change nothing else, so whatever gap opens up is what structure is worth. This differs from PreMode in that I hold out positions and homology groups rather than splitting at random. And unlike SSEmb, there's no alignment, just one sequence and eight-ångström contacts rather than twenty nearest neighbours.

[~22 s. Point at the ablation slash, then the two cards]

## Slide 4 of 5 — Structure’s value depends on the split

### Build 1/3 — *random*

So here is the answer: graph against no edges, one dot per assay. Under a random split the graph is worth three thousandths — the dots straddle zero. Structure looks useless.

[~11 s]

### Build 2/3 — *modulo*

But close the same-position leak and the distribution shifts right — plus point-o-22, winning on eighty-three percent of assays instead of sixty-two.

[~8 s]

### Build 3/3 — *contiguous, and the leaderboard line*

And contiguous, plus point-o-26. Nothing about the protein changed — only the model's chance to ignore it. Re-scoring ProteinGym's published numbers, one-hot falls from seventh of thirteen to last.

[~11 s. Slow down here]

## Slide 5 of 5 — Across proteins, that value nearly vanishes

### Build 1/2 — *across whole proteins*

All of that was interpolation — positions held out of a protein the model already knows. For transfer I hold out whole homology groups, and there the graph is worth seven thousandths, nineteen less than within a protein.

[~14 s]

### Build 2/2 — *why it shrinks is still open, and the close*

Why it shrinks I cannot tell you — twelve assays, every interval too wide to decide, and this transfer number is one seed. The within-assay shift does replicate: three seeds put it at ten times the training noise. What holds up is the measurement — the same network, worth less when the protein is new. Thank you.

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
- **The leakage numbers on screen in slide 2 are one assay**, recomputed from
  that protein's real folds, so they will not match the 95-assay means in the
  report. Say "on this assay" at least once. The only 95-assay claim on the
  slide is the controlled test in the amber pill.
- **Point at the ablation slash** on slide 3's last build — the clay stroke
  cutting the structure arrow is the whole experiment in one mark.
- Slow down on slide 4 build 3; the one-hot result is the part an audience
  remembers.
- **Slide 4 to slide 5 is the one real topic change in the talk** — per-assay
  strips give way to the leave-one-group-out bars, and the title changes with
  them. Mark the turn out loud: that is the move from interpolation to
  transfer, and it is the last idea in the talk.

## If you run long

Cut, in this order:

1. Slide 2 build 3 (contiguous) — the figure still changes on screen.
2. Trim the PreMode/SSEmb comparison on slide 3 build 3 to the PreMode half;
   the SSEmb card can stand unspoken.
3. On slide 5 build 2, drop the single-seed sentence -- but only if you must;
   it is the honest caveat on the headline.

The two easiest cuts (the assay-type line and the attention line) are already
taken: both builds were merged into their predecessors.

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
