# TODO

Actionable work. Learning resources live in `NOTES.md`, the reading list in
`docs/README.md`.

---

## Analysis worth doing

### Inter-assay agreement — quantifies the confound, gives you a ceiling
Status: **analysis done in conversation 2026-12-01, not yet written up or saved
as code.**

Finding: two independent DMS assays of the *same protein* agree at median
Spearman **0.610** when they measure the same kind of thing, and **0.478** when
they measure different kinds. Worst cross-type cases: KCNE1 **0.054** over
2,312 shared variants, HXK4 abundance vs activity **0.213** over 8,255. Based
on 22 assay pairs across the 15 proteins that have more than one assay.

**Corrected 2026-12-01 — the ceiling framing does not hold.** I first claimed
this set a ceiling on the model. Checking against the per-assay results kills
that: broken down by assay type the model scores 0.478 activity, 0.396
expression, 0.393 organismal fitness, 0.337 binding. Expression and organismal
fitness are the same to three decimals. Median spread between two assays of the
same protein is only 0.088. If pooling incompatible types were broadly costing
performance, expression assays would be visibly harder. They are not. Do not
write the ceiling claim into the report.

What survives is narrower and better:

1. **Specific proteins where the labels contradict each other.** KCNE1 is the
   cleanest: its two assays agree at 0.054, and the model scores 0.450 on one
   and 0.080 on the other. One prediction per variant cannot satisfy both. RASK
   is the same shape, 0.440 against 0.093. This is an ill-posed target, not
   model failure.
2. **A benchmark-design criticism.** When two measurements of the same variants
   agree at 0.054, "variant effect" is not one quantity, yet ProteinGym
   averages Spearman across 95 such targets into one number. This is the same
   species of argument as the leakage critique and belongs beside it.

Expect stratifying by assay type to move the headline number very little. Do it
to close the objection, not because it will change the answer.

**Precedent found 2026-12-01: Livesey & Marsh 2023 did this first.** They
report a median of 0.54 between alternative assays of the same protein, above
0.9 for near-identical conditions and below 0.3 for differing ones. Your 0.610
and 0.478 straddle their median, so this is corroboration on a new dataset,
not a new finding. It must be cited that way. See `docs/README.md`.

**Follow-up checks run 2026-12-01, not yet saved as code.** Two questions came
up about whether the low correlations are real or an artefact of the metric.

*Are any pairs anti-correlated?* No. All 22 are positive, minimum +0.054.
Opposition between assays is not what is happening, because ProteinGym already
orients every assay so higher means fitter.

*Is the abundance/function mismatch symmetric?* No, and the direction varies by
protein. Using ProteinGym's own `DMS_score_bin`:

| protein | low abundance → low function | low function → low abundance |
|---|---|---|
| KCNE1 | 62.4% (base 48.7%) | 29.0% (base 22.7%) |
| HXK4  | 65.9% (base 50.2%) | 41.0% (base 31.2%) |
| PTEN  | 36.7% (base 26.0%) | 70.8% (base 50.3%) |

For KCNE1 and HXK4, losing the protein reliably kills function but most
function loss happens at normal abundance — active-site mutations. PTEN runs
the other way, because it is a destabilisation-driven gene. So abundance damage
is roughly a subset of function damage, which drags correlation toward zero
rather than negative.

Note for the write-up: Spearman is computed on ranks and is therefore
completely unaffected by z-scoring. The z-scoring exists for training, not
evaluation. Say so explicitly, the two are easy to conflate.

To do:
- [ ] Write it as `scripts/11_assay_agreement.py` so it is reproducible,
      including the binary-label breakdown above
- [ ] Figure: scatter of two assays on one protein (HXK4 is the clearest), plus
      a strip plot of all 22 pair correlations split by same/different type
- [ ] Paragraph in the final report, in Limitations or its own short subsection
- [ ] Add to the explainer artifact

### Still open from the interim report
- [ ] Separate assay types in the cross-protein regime and re-run. Biggest
      scientific gap and the first thing a reviewer will ask about.
- [ ] Mutation propagation at full data volume, on GPU with the course cloud
      credits. The capped run is uninterpretable (control also dropped 0.318 →
      0.292).
- [ ] Vary the 8 Å contact cutoff. Mean degree 9.02 is sparser than SSEmb and
      PreMode use, and is a plausible untested reason structure does nothing.

---

### Check how you average across assays — possible methods bug
ProteinGym does **not** take a plain mean of per-assay Spearman. Its appendix:
"we first average all the assays for a particular function type together,
resulting in five average values (one each for Activity, Binding,
Expression…)", then averages those. You take a plain mean over 95 assays, and
50 of those are organismal fitness, so your headline numbers are weighted
toward one assay type in a way the benchmark's own convention avoids.

- [ ] Recompute the headline numbers ProteinGym's way and see whether 0.409 vs
      0.383 survives. If it does, report both and say which convention you used.
      If it does not, that is important and you need to know before the final report.

## Final report

Limit is 2N+3 = **5 pages** for a solo project, references excluded. As of
2026-12-13 the draft is 5 body pages + 1 page of references, with Phase I
numbers throughout.

- [x] Replace the GAT section with the 95-assay results. Superseded by Phase I,
      which is a bigger result than planned: the structure effect is $-0.002$
      under random splits and $+0.030$ under contiguous. Tables 1 and 2 merged
      into one showing ridge, both GAT arms and the structure delta across all
      four regimes.
- [x] Add the leakage citations: Kapoor & Narayanan, Bushuiev et al., plus the
      three regulatory-genomics ones (Tahir/LOCO-EPI, Rafi/hashFrag, Schreiber).
      Every bibliography entry is now actually cited in the text.
- [x] Cut to 5 pages. Body ends on page 5, references on page 6, no overfull
      boxes. Achieved by merging two tables, replacing the leakage figure with a
      3-row table, and tightening prose — margins are 0.85in, which is as far as
      they should go.
- [x] **Public GitHub repo link.** https://github.com/deeppatel96/structure-vs-leakage
      — in the report as a title footnote. No `\pending{}` markers left.
- [ ] Note the compute asymmetry — 62 h with the graph against 12.7 h without
      on LOGO; within-assay it was 37.4 h against 1.1 h. Not yet in the report.
- [ ] Processed data to a Drive folder and link it.
- [ ] Rewrite the prose in your own voice. **Still the most important item** —
      the course handout warns that AI-written prose is recognisable, and the
      instructor says he can spot it.

## Video

1 + 2N = **3 minutes**, so roughly 3 slides. Not Beamer, not the report.

- [ ] One slide: the problem and the data
- [ ] One slide: the method
- [ ] One slide: the result
- [ ] Record. Introduce yourself at the start.

---

## Understanding (carried over from NOTES.md)

- [ ] Visualise the graph attention network — what the attention weights
      actually land on for a real residue
- [ ] Visualise model output for a new missense variant end to end

---

## Reading list gaps

Two citations `docs/README.md` flags as missing:

- [ ] **Assay-type comparability.** Something on how DMS assay types differ.
      The inter-assay numbers above are your own evidence, but a citation would
      place them.
- [ ] **Neff/L.** Every result is stratified by `MSA_Neff_L_category` with no
      reference for what effective sequence number measures.

Also in `NOTES.md` but not yet in `docs/README.md`:

- [ ] Livesey & Marsh review of DMS and variant-effect predictors — covers the
      data-circularity problem, directly relevant to the leakage argument
- [x] Rafi et al., hashFrag — added to `docs/README.md` and cited in the report,
      alongside LOCO-EPI and Schreiber et al.
- [ ] One sentence in Methods acknowledging that pairwise Smith–Waterman is
      fine at 76 proteins but does not scale, and that CD-HIT or MMseqs2 is
      what you would use at scale
