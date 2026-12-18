# TODO

Actionable work. Learning resources live in `NOTES.md`, the reading list in
`docs/README.md`. Completed work is in **Done** at the bottom, with enough
detail to answer a question about it without re-deriving anything.

Last reconciled against the repo: **2026-12-13**.

---

## What is actually left

Three things are graded and unfinished: the report prose, the video, and the
Drive link. Everything else on this page is optional strengthening.

### Blocking submission

- [ ] **Rewrite the report prose in your own voice.** The single most important
      item. The course handout warns that AI-generated scientific prose reads
      badly and the instructor says he can spot it. The numbers and structure in
      `report/report.tex` are correct and traceable — treat it as a scaffold,
      not a draft. The header comment in the file says the same thing.
- [ ] **Video.** 1 + 2N = **3 minutes**. Deck and script are built in
      `video/`; only the recording is left.
  - [x] Slide 1: why it matters and the data — the uncertainty gap (BRCA1 89%
        VUS), what deep mutational scanning (DMS) measures, and the
        selection-type strip
  - [x] Slide 2: how the benchmark is graded — four screenshots of the hold-out
        explorer on one real assay (A0A247D711_LISMN), Random → Modulo →
        Contiguous → Whole protein, with live same-position and 8 Å leakage.
        Captioned as one assay, with the 95-assay means on a separate line
  - [x] Slide 3: the method — network architecture, ablation cut, the metric
        (Spearman correlation per assay), and how this differs from PreMode
        and SSEmb
  - [x] Slide 4: what the contact graph is worth, under both kinds of
        hold-out — the 95 per-assay deltas for random / modulo / contiguous
        with win rates and Wilcoxon p, carrying the re-scored leaderboard line
        (one-hot 0.602, 7th of 13 → 0.019), then the figure swaps to the
        leave-one-group-out ablations under the 95-assay transfer result
        (+0.007, 95% CI −0.002 to +0.015, against +0.026 within assays)
  - [x] Built as 16 physical slides, each adding one element, so clicking
        through plays as a build (handout p.9). Footer numbers 1–4, not 1–16.
  - [x] Narration in the presenter notes, not on the slides
  - [x] All 16 slides rendered and visually checked (Keynote → PDF); the four
        explorer PNGs are asserted pixel-identical in size so nothing reflows
        between build steps
  - [ ] Read `video/video_script.md` aloud against a timer. **448 spoken
        words: 2:59 at 150 wpm, 2:48 at 160.** The script lists cuts if you run
        long and one addition if you run short.
  - [ ] Record. Introduce yourself at the start (the script opens with it).
        Use presenter view so the notes stay off the shared screen.

      *`video/video_script.md` is generated — edit narration in
      `video/build_deck.js`, rebuild, then run `scripts/15_video_script.py`.
      Cut when the deck was restructured and recoverable from git history: the
      rank-flip slopegraph (`fig_rankflip`) and the synthetic split cartoon
      (`fig_split`), both removed from `scripts/13_fig_slides.py`. The
      slopegraph's finding survives as the text line on slide 4.*
- [ ] **Processed data to a Drive folder, and link it.** The repo deliberately
      excludes `data/`, `derived/embeddings/` and `derived/graphs/` as bulk or
      regenerable. Reviewers still need a path to them.

### Report content still missing

- [ ] **The inter-assay agreement finding.** Not in `report/report.tex` at all —
      only a passing clause in Limitations about LOGO pooling assay types. The
      numbers and the Livesey & Marsh precedent are in the reference block below
      and already written up in the explainer. Needs a short subsection or a
      Limitations paragraph, **citing Livesey & Marsh as having done it first**.
- [ ] **Compute asymmetry.** 62 h with the graph against 12.7 h without on LOGO;
      37.4 h against 1.1 h within-assay. A 30× cost for +0.03 is worth one
      sentence, and it is the kind of thing a reviewer notices is missing.
- [ ] **Smith–Waterman scaling caveat.** One sentence in Methods: pairwise
      alignment is fine at 76 proteins but does not scale, and CD-HIT or MMseqs2
      is what you would use beyond that. hashFrag uses BLAST for exactly this
      reason, so it ties to a citation you already have.

### Analysis that would strengthen it

Ordered by value per hour.

- [ ] **Re-run the one-hot and mutation-conditioned-readout arms at 95
      assays.** Now the highest-value experiment. On 12 assays their 95% CIs
      are 0.05–0.10 wide and the smallest effect they could catch is 0.045–
      0.061 — several times the effect being decomposed — so they cannot say
      *why* transfer is weak, only fail to contradict it. At 95 assays the
      intervals shrink by roughly a factor of three. `scripts/16_logo_power.py`
      prints the current numbers.
- [ ] **Vary the 8 Å contact cutoff.** Still valuable, and
      its status changed with Phase I. Mean degree 9.02 is sparser than SSEmb
      and PreMode use, and "the graph was too sparse" is the strongest remaining
      objection to the cross-protein null. Critically, you now have a regime —
      contiguous — where the graph demonstrably pays, so a sweep can actually
      register a difference. Under random splits it would have measured nothing.
- [ ] **`scripts/11_assay_agreement.py`.** The inter-assay analysis exists only
      in conversation and in the explainer. Make it reproducible, including the
      binary-label breakdown below. Needed before the finding goes in the report.
- [ ] **Seed replicates for the 95-assay runs.** Currently single-seed. The
      +0.030 deserves better support than one seed. Note the ±0.008 spread no
      longer does any load-bearing work: every difference in the report now
      carries a 95% CI paired over assays, which is the right quantity.
- [ ] **Separate assay types in the cross-protein regime and re-run.** The
      obvious reviewer question. Expect it to move the headline very little —
      see the correction below — so do it to close the objection, not because it
      will change the answer.
- [ ] **Static figure for the inter-assay finding**: scatter of two assays on
      one protein (HXK4 is clearest) plus the 22-pair strip plot. The strip plot
      exists interactively in the explainer but there is no version for the PDF.
- [ ] **Mutation propagation at full data volume**, on GPU with the course cloud
      credits. The capped run is uninterpretable — the control also dropped
      0.318 → 0.292, so the comparison measured data volume, not architecture.

### Reading list gaps

Both still flagged in `docs/README.md` under "Gaps worth filling":

- [ ] **Assay-type comparability.** Something on how DMS assay types differ.
      Your inter-assay numbers are your own evidence, but a citation would place
      them.
- [ ] **Neff/L.** Every result is stratified by `MSA_Neff_L_category` with no
      reference for what effective sequence number measures.

### Understanding (carried from NOTES.md)

- [ ] Visualise the graph attention network — what the attention weights
      actually land on for a real residue
- [ ] Visualise model output for a new missense variant, end to end

---

## Reference: the inter-assay agreement finding

Kept here because the report write-up above still needs these numbers.

Two independent DMS assays of the *same protein* agree at median Spearman
**0.610** when they measure the same kind of thing, and **0.478** when they
measure different kinds. Worst cross-type cases: KCNE1 **0.054** over 2,312
shared variants, HXK4 abundance vs activity **0.213** over 8,255. Based on 22
assay pairs across the 15 proteins that have more than one assay.

**Corrected 2026-12-01 — the ceiling framing does not hold.** The first version
of this claimed it set a ceiling on the model. Checking against per-assay
results kills that: by assay type the model scores 0.478 activity, 0.396
expression, 0.393 organismal fitness, 0.337 binding. Expression and organismal
fitness are identical to three decimals. Median spread between two assays of the
same protein is only 0.088. If pooling incompatible types were broadly costing
performance, expression assays would be visibly harder. They are not. **Do not
write the ceiling claim into the report.**

What survives is narrower and better:

1. **Specific proteins where the labels contradict each other.** KCNE1 is the
   cleanest: its two assays agree at 0.054, and the model scores 0.450 on one
   and 0.080 on the other. One prediction per variant cannot satisfy both. RASK
   is the same shape, 0.440 against 0.093. This is an ill-posed target, not
   model failure.
2. **A benchmark-design criticism.** When two measurements of the same variants
   agree at 0.054, "variant effect" is not one quantity, yet ProteinGym averages
   Spearman across 95 such targets into one number. Same species of argument as
   the leakage critique, and it belongs beside it.

**Precedent: Livesey & Marsh 2023 did this first.** They report a median of 0.54
between alternative assays of the same protein, above 0.9 for near-identical
conditions and below 0.3 for differing ones. Your 0.610 and 0.478 straddle their
median, so this is corroboration on a new dataset, not a new finding. It must be
cited that way.

**Follow-up checks, 2026-12-01.** Two questions about whether the low
correlations are real or an artefact of the metric.

*Are any pairs anti-correlated?* No. All 22 are positive, minimum +0.054.
Opposition between assays is not what is happening — ProteinGym already orients
every assay so higher means fitter.

*Is the abundance/function mismatch symmetric?* No, and the direction varies by
protein. Using ProteinGym's own `DMS_score_bin`:

| protein | low abundance → low function | low function → low abundance |
|---|---|---|
| KCNE1 | 62.4% (base 48.7%) | 29.0% (base 22.7%) |
| HXK4  | 65.9% (base 50.2%) | 41.0% (base 31.2%) |
| PTEN  | 36.7% (base 26.0%) | 70.8% (base 50.3%) |

For KCNE1 and HXK4, losing the protein reliably kills function, but most
function loss happens at normal abundance — active-site mutations. PTEN runs the
other way, being destabilisation-driven. So abundance damage is roughly a subset
of function damage, which drags correlation toward zero rather than negative.

Note for the write-up: Spearman is computed on ranks and is therefore completely
unaffected by z-scoring. The z-scoring exists for training, not evaluation. Say
so explicitly — the two are easy to conflate.

---

## Done

### 2026-12-18 — The cross-protein claim was overstated; corrected

- [x] **Replaced “across proteins, structure contributes nothing” with a
      measurement.** The old claim rested on the 12-assay ablations (+0.002).
      Paired per assay those have a 95% CI of [−0.020, +0.024] — wide enough
      to contain the within-assay effect itself, so they could never have
      distinguished absence from the effect they were testing. The 95-assay
      LOGO run already in Table 2 is the arm that can carry the claim: **+0.007,
      95% CI [−0.002, +0.015]**, Wilcoxon p = 0.018, graph ahead on 59/95.
- [x] **Tested the headline directly instead of inferring it from a null.**
      Difference of differences on the same 95 assays: the graph is worth
      **+0.019 more under a contiguous split than under LOGO** (95% CI
      [+0.010, +0.029], p = 2×10⁻⁴) and +0.016 more under modulo. Caveat
      recorded in Limitations: LOGO also trains across assays, so split and
      training regime move together.
- [x] **Ruled out the circular reading of the within-assay result.** A
      contiguous split still leaves 59% neighbour leakage, and message passing
      is a channel for it — so the graph might be paying by reaching the
      residual leak. If so, per-assay gain would track per-assay leakage. It
      does not: rank correlation +0.06 (p = 0.54) over leakage spanning
      0.25–0.96.
- [x] **`scripts/16_logo_power.py`** prints all of the above, and
      `report.tex`'s provenance header points at it. The LOGO figure now shows
      paired 95% CIs rather than seed s.d., which had overstated precision by
      about 3×, and no delta is coloured as a finding.

### 2026-12-18 — Deck rebuild and a rounding fix

- [x] **Fixed the Table 3 rounding slip (`report/report.tex:324`).** The
      ESM-2 + contacts LOGO mean is 0.31754 over seeds 0.3243 / 0.3203 /
      0.3081, so the table now reads 0.318 and Δ +0.002, matching
      `fig_slide_logo_*.png`. Recomputed with `_logo_mean` from
      `scripts/13_fig_slides.py` against `derived/results/`; the no-edges
      row (0.31559 → 0.316) was already right.

### 2026-12-13 — Phase I and the final report

- [x] **Ran the 95-assay GAT under all three ProteinGym within-assay splits,
      both arms.** This overturned the interim's headline. Structure is worth
      −0.002 under random, +0.027 modulo, +0.030 contiguous, +0.007
      leave-one-group-out. The interim's "structure adds nothing" survives only
      for cross-protein transfer. `scripts/run_within_assay_full.sh`, results in
      `derived/results/results_esm_{graph,noedge}_fullCV.json`.
- [x] **Compared against ProteinGym's published supervised benchmark.** All 95
      assays matched. Eleventh of thirteen on contiguous (0.400 type-balanced
      against Kermut's 0.575), fifth on modulo, fourth on random.
      `scripts/12_leaderboard.py` → `derived/figures/leaderboard.csv` and
      `fig_leaderboard.pdf`.
- [x] **Checked the averaging convention.** This was flagged as a possible
      methods bug: ProteinGym averages within function type before averaging
      across types, while the pipeline took a plain mean over 95 assays, 50 of
      them organismal fitness. Resolved — `12_leaderboard.py` reports both.
      Type-balancing lowers absolute scores by roughly 0.045 but leaves every
      gap intact, and the structure trend gets *stronger*: the random Δ goes
      from +0.003 to −0.002. No bug; report both conventions.
- [x] **Report rewritten around Phase I.** Merged the ridge and GAT tables into
      one spanning all four regimes, replaced the leakage figure with a 3-row
      table, trimmed to the 5-page limit (body ends page 5, references page 6,
      no overfull boxes, no `\pending{}` markers).
- [x] **Leakage citations added**, all actually cited in text: Kapoor &
      Narayanan, Bushuiev et al., plus three from regulatory genomics —
      Tahir/LOCO-EPI, Rafi/hashFrag, Schreiber et al. Schreiber is the strongest:
      same mechanism, different modality, six years earlier.
- [x] **Public GitHub repo.** <https://github.com/deeppatel96/structure-vs-leakage>
      — pushed over SSH, in the report as a title footnote. Excludes `data/`,
      embeddings, graphs, the course folder and `docs/papers/` (published PDFs
      are not ours to redistribute). Scanned clean for the Columbia email and
      home-directory paths before the first commit.
- [x] **Explainer updated** to the split-dependence, with the leaderboard table
      and three new self-test questions.
      <https://claude.ai/artifact/3Xv5JUrQ1LY9utR2a1oaCc>

### Earlier

- [x] **Inter-assay agreement analysis** — run, corrected, and written up in the
      explainer with an interactive 22-pair strip plot and the KCNE1 case. Still
      needs saving as code and adding to the report; both are listed above.
- [x] **Livesey & Marsh** added to `docs/README.md` as the precedent for the
      inter-assay work.
- [x] **Rafi et al., hashFrag** added to `docs/README.md` and cited, alongside
      LOCO-EPI and Schreiber et al.
