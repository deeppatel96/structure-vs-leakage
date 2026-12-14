# 3-minute video script

**Deck:** `structure_vs_leakage_video.pptx` — 4 slides, figure-led. The same narration
is in each slide's **presenter notes**, so you can read it off the presenter display
in Zoom and keep the slides themselves clean.

**Length:** ~460 spoken words, about 3:05 at a normal pace. The handout allows
1 + 2N minutes for a team of N, so 3:00 for one person, and says slightly more than
one slide per minute is fine if it keeps the slides uncluttered.

**Requirement met:** self-introduction in the first sentence.

---

## Slide 1 — Random splits grade a model on variants it has already seen · 0:00–0:50

> Hi, I'm Deep Patel. I asked whether 3D protein structure improves variant effect
> prediction — and found you can't answer that until you fix how these models are
> graded.
>
> A deep mutational scanning assay, or DMS, measures about nineteen substitutions at
> every residue. Columns here are residues, rows are substitutions, shaded cells are
> held out for testing.
>
> Under a random split, on top, almost every held-out variant has a sibling at the
> same residue in training — 99.8% across all 95 assays. The model isn't being asked
> to understand the protein, just to interpolate.
>
> Hold out a contiguous stretch instead and that drops to zero. Same data, same
> model: Spearman correlation falls from 0.64 to 0.35.

*Advance on "from 0.64 to 0.35".*

## Slide 2 — The same network, with and without the contact graph · 0:50–1:40

> The design is deliberately plain, because the point of the project is the
> evaluation.
>
> Sequence goes through ESM-2, a frozen protein language model, embedded once per
> protein and shared across its variants — 548,000 forward passes become 76.
>
> Structure goes in as this graph: one node per residue, an edge wherever two
> residues come within 8 angstroms in the AlphaFold model. This is a real one —
> E. coli dihydrofolate reductase. Three GATv2 graph attention layers read it, an MLP
> head predicts fitness, 661,000 parameters in total.
>
> Then I run the identical network with the edges deleted. Nothing else changes, so
> any gap between the two arms is exactly what contact structure is worth.

*Point at the red dashed line on "edges deleted".*

## Slide 3 — Most of the headline score is leakage, not skill · 1:40–2:25

> Here is that pair, scored four ways, with less and less position leakage as you
> move right.
>
> Under a random split it looks excellent — 0.66, which would sit in the top quarter
> of the published ProteinGym leaderboard. Under contiguous splits the same model
> gets 0.43.
>
> The last group is a split I had to build myself, because ProteinGym doesn't provide
> one. I grouped the 76 proteins into 65 homology groups by Smith–Waterman alignment
> and held out a whole group, so the model faces a protein it has genuinely never
> seen. There it gets 0.41.
>
> So about a third of what a random split reports isn't skill.

## Slide 4 — Structure only pays once the leak is closed · 2:25–3:05

> And this is the part I didn't expect. This chart is just the gap between those two
> arms, split by split.
>
> Under a random split the contact graph is worth minus 0.002. Nothing. Under a
> contiguous split the same graph in the same model is worth plus 0.030. Nothing
> about the structural information changed — only the chance to ignore it. Where the
> model can memorise a position's average effect, it never consults the fold.
>
> But across proteins the graph is worth only 0.007, and three different ways of
> wiring structure in all land within 0.02 of using none.
>
> Structure helps interpolation, not transfer — and you cannot see that until the
> leak is closed. Code and results are in the repo. Thank you.

---

## Delivery notes

- **The sentence that has to land:** "the same graph in the same model is worth plus
  0.030", on slide 4. Slow down there — it is the finding.
- **Don't rush slide 1.** The 99.8% is what makes everything after it matter. If the
  audience doesn't feel the leak, slide 4 sounds like a rounding error.
- **Numbers as words:** "point six six", "point four three", "minus point zero zero
  two", "plus point zero three". Say "minus", not "negative" — it's shorter.
- **The amber NEW tags** mark the three contributions: the leakage measurement, the
  matched-pair ablation, and the 65-group homology split. You don't need to read them
  aloud; they're there so a viewer can see what was yours.
- **If you run long:** cut the ProteinGym-leaderboard sentence on slide 3 (−8 s) and
  "and three different ways of wiring structure in all land within 0.02 of using
  none" on slide 4 (−7 s).
- **If you run short:** on slide 4 add — "This is the same mechanism Schreiber and
  colleagues found in regulatory genomics, where sharing genomic loci between train
  and test lets a model falsely appear to perform well."
- **Recording:** Zoom is easiest, per the handout. Face on camera is optional. Use
  presenter view so the notes stay off the shared screen.

---

## Regenerating the figures

The three rendered figures come from `scripts/13_fig_slides.py`, and the two bar
charts read `derived/figures/structure_delta.csv` rather than hard-coded numbers, so
they cannot drift from the report:

```bash
python scripts/13_fig_slides.py derived/graphs derived/figures_slides
```
