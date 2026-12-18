# Video script — *Structure vs. leakage in variant effect prediction*

Deep Patel · CS4762 Machine Learning for Functional Genomics

**5 logical slides · 17 physical build slides · 447 spoken words (~2:58 at 150 wpm, ~2:47 at 160).** The budget is 1 + 2N minutes for N = 1 student, so 3:00.

Each physical slide adds one element and carries only its own line in the presenter notes, so what you read while recording is the words for what is on screen. Advance with the right arrow; every advance is a build, never a new topic.

This file is generated from the deck's own notes. Edit narration in `video/build_deck.js`, rebuild, then regenerate — don't edit here.

---

## Slide 1 of 5 — Most missense variants have never been measured

### Build 1/3 — *the uncertainty gap*

Hi, I'm Deep Patel. Most missense variants have no interpretation — in BRCA1, eighty-nine percent sit in ClinVar as uncertain. Prediction is how that gap closes.

[~13 s]

1

### Build 2/3 — *what DMS measures, and the data*

Deep mutational scanning measures them directly: about nineteen substitutions at every residue. ProteinGym collects ninety-five such assays — half a million variants, seventy-six proteins.

[~12 s]

2

### Build 3/3 — *what the assays measure*

Mostly organismal fitness and enzyme activity, all with AlphaFold structures.

[~6 s]

3

## Slide 2 of 5 — Random splits grade a model on variants it has already seen

### Build 1/4 — *Random*

One real assay. Columns are residues, rows the substituted amino acid, outlined cells the test set.

Under a random split every test variant has a sibling at the same residue in training — the model has already seen that position mutated.

[~16 s]

4

### Build 2/4 — *Modulo*

ProteinGym's fix is to split by position. Same-residue leakage goes to zero — but every held-out residue still has a trained-on neighbour within eight ångströms. For a model built on that neighbourhood, the leak is total.

[~15 s]

5

### Build 3/4 — *Contiguous*

Hold out a contiguous stretch and spatial leakage finally drops — sixty-one percent here, fifty-nine across all ninety-five assays.

[~8 s]

6

### Build 4/4 — *Whole protein*

Hold out the whole protein and both go to zero. These percentages are one assay; the line underneath gives the 95-assay means.

[~10 s]

7

## Slide 3 of 5 — The same network, with and without the contact graph

### Build 1/4 — *sequence into ESM-2*

The design is deliberately minimal — I'm testing the evaluation, not the architecture. ESM-2's embedding already encodes what evolution tolerates at each position.

[~10 s]

8

### Build 2/4 — *structure into the contact graph*

Structure enters here: nodes are residues, edges join alpha carbons within eight ångströms.

[~6 s]

9

### Build 3/4 — *GATv2 and head*

Attention lets each residue weigh its contacts rather than average them; the head then scores the variant.

[~7 s]

10

### Build 4/4 — *the ablation cut*

Then I delete the edges and change nothing else. That gap is what structure is worth. Top right, how this differs from PreMode and SSEmb.

[~9 s. Point at the red dashed line]

11

## Slide 4 of 5 — Structure only pays once the leak is closed

### Build 1/3 — *random*

My two arms, graph against no edges, one dot per assay. Under a random split the graph is worth three thousandths — the dots straddle zero.

[~10 s]

12

### Build 2/3 — *modulo*

Close the same-position leak and the distribution shifts right: plus 0.022, winning on eighty-three percent of assays instead of sixty-two.

[~9 s]

13

### Build 3/3 — *contiguous, and the leaderboard line*

Contiguous, plus 0.026. Nothing about the structure changed — only the chance to ignore it. And not just my model: on ProteinGym's published numbers a plain one-hot encoding ranks seventh of thirteen under a random split, and last under contiguous.

[~16 s. Slow down here]

14

## Slide 5 of 5 — Across unseen proteins, the graph adds nothing at all

### Build 1/3 — *the three LOGO pairs*

That was interpolation — held-out positions in a protein the model knows. For transfer I hold out whole homology groups. The graph is worth two thousandths.

[~13 s]

15

### Build 2/3 — *two explanations ruled out*

Both easy excuses fail. If ESM-2 already carried the structure, removing it should make the graph pay — instead it costs 0.018. The readout built to use the graph costs 0.009.

[~13 s]

16

### Build 3/3 — *takeaway and repo*

So structure helps a model reach held-out positions in a protein it knows, and doesn't help it transfer. Which way that comes out is a property of the evaluation. Thank you.

[~12 s]

17

---

## Delivery notes

- **Introduce yourself in the first four words.** The handout asks for it
  explicitly, and it is already the opening of build 1.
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
- Slow down on slide 4's last two sentences; the one-hot result is the part an
  audience remembers.

## If you run long

Cut, in this order:

1. Slide 3 build 3 (attention and head) — the diagram already carries it.
2. Slide 1 build 3 (what the assays measure).
3. Slide 2 build 3 (contiguous) — the figure still changes on screen.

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
| Δ +0.003 / +0.022 / +0.026, win rates, Wilcoxon p | `derived/results/results_esm_{graph,noedge}_fullCV.json` |
| one-hot 0.602 (7th of 13) → 0.019 | `derived/figures/leaderboard.csv`, `balanced_mean` |
| LOGO 0.318 / 0.316 / +0.002, −0.018, −0.009 | `derived/results/*` — note `report.tex:324` still rounds this to 0.317 |

## Rebuild

```sh
python scripts/14_explorer_shots.py                                  # 4 explorer PNGs
python scripts/13_fig_slides.py derived/graphs derived/figures_slides # the rest
node video/build_deck.js                                             # the deck
```
