# 3-minute video script

**Deck:** `structure_vs_leakage_video.pptx` (3 slides; the same text is in each slide's speaker notes)
**Target:** 3:00. ~420 words at a normal speaking pace (~145 wpm), which leaves room to breathe.
**Requirement met:** self-introduction in the first sentence.

---

## Slide 1 — The problem and the data · 0:00–0:55

> Hi, I'm Deep Patel, and this is my project for Machine Learning for Functional
> Genomics.
>
> I wanted to answer a simple question: does 3D protein structure actually improve
> variant effect prediction? And what I found is that you can't answer it until you
> fix how the models are being graded.
>
> Here's the problem. A deep mutational scanning experiment measures roughly nineteen
> different substitutions at every single residue of a protein. So when you split
> those variants randomly into train and test, you hand the model a sibling of almost
> every test variant — 99.8% of test variants share a residue with training data.
>
> That means the model isn't being asked whether it understands the protein. It's
> being asked to interpolate within positions it has already seen. An identical ridge
> model scores 0.64 under a random split and 0.35 under a contiguous one. That 0.29
> gap is leakage, not skill.

*(pause before advancing)*

## Slide 2 — The method · 0:55–1:50

> So I built the comparison to be as boring as possible, because the point is the
> evaluation, not the architecture.
>
> Sequence goes in through ESM-2, embedded once per protein and shared across all of
> that protein's variants — that turns about 548,000 forward passes into 76. Structure
> goes in as an 8-angstrom contact graph over the AlphaFold model, read by three GATv2
> attention layers. The whole thing is 661,000 parameters.
>
> Then I delete the edges and change nothing else. So the gap between those two arms
> is exactly what contact structure is worth — nothing else differs.
>
> And I score that identical pair under four splits, ordered by how much position
> leakage survives. Random, where almost everything leaks. Modulo, ProteinGym's own
> position-based split, which removes the same-residue leak but still leaves every
> test residue with a trained-on neighbour in space. Contiguous, which holds out whole
> stretches of sequence. And leave-one-group-out across 65 homology groups, which asks
> the model about a protein it has genuinely never seen.

## Slide 3 — The result · 1:50–3:00

> Here's the result, and it's the thing I didn't expect.
>
> Adding the contact graph is worth minus 0.002 Spearman under a random split, and
> plus 0.030 under a contiguous one. Same graph. Same model. Same 95 assays. Nothing
> about the structural information changed between those two bars — only the
> opportunity to avoid using it. When a model can memorize each position's average
> effect, it never consults the fold. Take that shortcut away, and the fold starts to
> pay.
>
> But across proteins the story reverses. Under leave-one-group-out the graph is worth
> only 0.007, and three architecturally different ways of wiring structure in all land
> within 0.02 of using no structure at all.
>
> So structure helps a model interpolate inside a protein it already knows. It doesn't
> help it transfer to a new one. And that is a claim you can only make once the
> leakage is gone — which is really the argument of the whole project. Code and
> results are in the repo. Thank you.

---

## Delivery notes

- **The one sentence that has to land:** "Same graph, same model, same 95 assays" on
  slide 3. Slow down there — it's the whole finding.
- **Don't rush slide 1.** The 99.8% number is what makes the rest matter; if the
  audience doesn't feel the leak, the result on slide 3 sounds like a small delta.
- **Numbers to say aloud as words:** "point six four", "point two nine", "minus point
  zero zero two", "plus point zero three zero". Avoid "negative" — "minus" is shorter.
- **If you run long,** cut the modulo and contiguous descriptions on slide 2 to "two
  intermediate splits" and name only random and leave-one-group-out. Saves ~15 s.
- **If you run short,** add on slide 3: "This is the same mechanism Schreiber and
  colleagues identified in regulatory genomics, where sharing genomic loci between
  train and test lets a model falsely appear to perform well."
