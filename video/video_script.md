# 3-minute video script

**Deck:** `structure_vs_leakage_video.pptx` — 4 slides, figure-led. This script is
also in each slide's **presenter notes**, so you can read it off the presenter
display in Zoom and keep the slides themselves clean.

**Length:** 482 spoken words — about 3:12 at 150 wpm, 3:00 at 160. That is at the
limit, so two optional cuts are marked below. Time yourself once before recording.

**Requirement met:** self-introduction in the first sentence.

---

## Slide 1 — Random splits grade a model on variants it has already seen · ~42 s

> Hi, I'm Deep Patel. I asked whether 3D protein structure improves variant effect
> prediction — and found you can't answer that until you fix how these models are
> graded.
>
> A deep mutational scanning assay — DMS — measures about nineteen substitutions at
> every residue. Columns are residues, rows are substitutions, shaded cells are held
> out.
>
> Under a random split, almost every held-out variant has a sibling at the same
> residue in training: 99.8% across all 95 assays. Hold out a contiguous stretch
> instead and that drops to zero. Same data, same model — Spearman correlation falls
> from 0.64 to 0.35.

*Advance on "from 0.64 to 0.35".*

## Slide 2 — The same network, with and without the contact graph · ~75 s

This is the long slide, and deliberately so: it is where you show you understand
what each component is for, not just that you wired them together.

> The design is deliberately minimal — what I'm testing is the evaluation, not the
> architecture.
>
> ESM-2 is a protein language model trained on millions of unlabelled sequences. Its
> per-residue embedding already encodes which amino acids evolution tolerates at each
> position — it does an alignment's job without needing one. I freeze it and embed
> each protein once, shared across all its variants, so 548,000 forward passes become
> 76.
>
> The graph is where structure enters. Nodes are residues; an edge joins any two
> whose alpha carbons sit within 8 angstroms. Each edge carries the distance and the
> sequence separation, so a backbone neighbour and a long-range contact at equal
> distance look different. The GATv2 layers attend over those edges, so each residue
> learns which of its contacts matter instead of averaging them. The head scores a
> variant from three things: the context at its residue, a summary of the whole
> protein, and the substitution itself.
>
> On the right, how this differs from the two closest published models. Then I delete
> the edges and change nothing else — that gap is what structure is worth.

*Point at the red dashed line on "delete the edges".*

**What each clause is doing, so you can defend it if asked:**

| Component | Its job | Why that choice |
|---|---|---|
| ESM-2 650M, frozen | per-residue representation of what evolution tolerates at each position | replaces the MSA. Frozen because the question is what structure adds *on top of* sequence — fine-tuning it would confound the ablation |
| 8 Å Cα contact graph | encodes which residues are physically near each other | a residue's micro-environment constrains substitutions regardless of alignment depth. Mean degree 9.02, against k = 20 in SSEmb |
| Edge features (21-dim) | 16 Gaussian RBFs of distance, two sequence-separation terms, Cβ unit vector | without the separation terms the model can't distinguish a backbone neighbour from a long-range contact at the same distance — that distinction is what makes it 3D and not 1D |
| 3 × GATv2 | attention over neighbours → a structural context vector per residue | attention lets a residue weight its contacts rather than mean-pool them. GATv2 over GAT because GAT's attention is static in the query |
| MLP head | scores from (context at the mutated residue, pooled protein summary, substitution identity) | the substitution has to enter somewhere; here it enters at scoring time, not before message passing |
| Embed once per protein | context computed once, reused by all that protein's variants | ~100× cheaper. Injecting the mutation first measured 9 s per optimiser step on an M1 Pro |

## Slide 3 — Most of the headline score is leakage, not skill · ~33 s

> Here is that pair, scored four ways, with less position leakage as you move right.
>
> A random split looks excellent — 0.66. Contiguous splits give 0.43.
>
> The last group is a split I built myself, because ProteinGym has none: I grouped
> the 76 proteins into 65 homology groups by Smith–Waterman alignment and held out a
> whole group, so the model meets a protein it has never seen. There it gets 0.41.
>
> About a third of the random-split score isn't skill.

## Slide 4 — Structure only pays once the leak is closed · ~46 s

> This is the part I didn't expect — just the gap between those two arms, split by
> split.
>
> Under a random split the contact graph is worth minus 0.002. Nothing. Under a
> contiguous split the same graph in the same model is worth plus 0.030. Nothing
> about the structure changed, only the chance to ignore it: where a model can
> memorise a position's average effect, it never consults the fold.
>
> But across proteins the graph is worth only 0.007, and three different ways of
> wiring structure in all land within 0.02 of using none.
>
> Structure helps interpolation, not transfer — and you can't see that until the leak
> is closed. Code and results are in the repo. Thank you.

---

## Delivery notes

- **The sentence that has to land:** "the same graph in the same model is worth plus
  0.030", on slide 4. Slow down there — it is the finding.
- **Don't rush slide 1.** The 99.8% is what makes everything after it matter.
- **Numbers as words:** "point six six", "point four three", "minus point zero zero
  two", "plus point zero three". Say "minus", not "negative" — it's shorter.
- **The amber NEW tags** mark the three contributions: the leakage measurement, the
  matched-pair ablation, and the 65-group homology split. Don't read them aloud.

### If you run long (≈15 s available)

- Slide 2: drop "so a backbone neighbour and a long-range contact at equal distance
  look different" (−14 words).
- Slide 4: drop "and three different ways of wiring structure in all land within 0.02
  of using none" (−16 words).

### If you run short

- Slide 3: add "that 0.66 would sit in the top quarter of the published ProteinGym
  leaderboard".
- Slide 4: add "This is the same mechanism Schreiber and colleagues found in
  regulatory genomics, where sharing genomic loci between train and test lets a model
  falsely appear to perform well."

### The comparison, in full — for peer review and questions

The three bullets on slide 2 are the compressed version. If someone asks:

**PreMode** (Zhong et al., *Nat Commun* 16, 7189, 2025) is the closest published
model: also a supervised graph attention network with ESM node features over
AlphaFold structures.

1. **Mutation injection.** PreMode edits the mutated node *before* message passing,
   so the substitution propagates through the graph. That needs one graph replica per
   variant. I compute context once per protein and score afterwards — roughly two
   orders of magnitude cheaper. The cost is that the substitution cannot propagate,
   and I test that cost directly with a neighbour-readout ablation that lets the
   substitution decide how its environment is read. It lands within 0.02 of the
   edge-free model.
2. **The split.** PreMode splits randomly 80/20 *within one gene*. That isn't an
   error — the model is meant to be fine-tuned per gene, so the split matches the
   deployment. It does mean its numbers answer a different question from mine.
3. **Its own structure ablation is modest:** AUROC 0.932 → 0.913 without structure.

**SSEmb** (Blaabjerg et al., *Nat Commun* 15, 9646, 2024) couples an MSA transformer
to a GVP-GNN.

4. **Zero-shot**, with no DMS labels in training, so its numbers are not directly
   comparable to mine and shouldn't be quoted side by side.
5. Its headline claim is that **structure helps most when the alignment is shallow** —
   which is exactly what my MSA-depth stratification was built to test. My low-depth
   bucket shows no such effect.
6. **Graph density:** k = 20 nearest neighbours, against my 8 Å cutoff at mean degree
   9.02.

**What this model deliberately omits**, and why the gap to both is unsurprising: no
MSA features, no side-chain geometry, no SE(3) equivariance, no pLDDT weighting, no
co-evolution edges, no pretraining. 661,505 parameters. The minimalism is the point —
it isolates what a plain contact graph adds *given* ESM-2.

---

## Recording

Zoom is easiest, per the handout. Face on camera is optional. Use presenter view so
the notes stay off the shared screen.

## Regenerating the figures

`scripts/13_fig_slides.py` makes the three rendered figures; the two bar charts read
`derived/figures/structure_delta.csv` rather than hard-coded numbers, so they cannot
drift from the report.

```bash
python scripts/13_fig_slides.py derived/graphs derived/figures_slides
node video/build_deck.js
```
