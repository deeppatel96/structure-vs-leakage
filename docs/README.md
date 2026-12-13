# Reading list

Papers this project stands on, in the order worth reading them. PDFs in
`papers/` are the open-access version — a preprint or author manuscript, which
is sometimes paginated differently from the published article, so cite the
published details given here. Three papers are paywalled through Nature or
Science and are linked only. All three are readable through Columbia Libraries
with your UNI.

Course handouts, your own submissions and the feedback you received are in
`course/`.

---

## Start here: what the labels actually are

**Fowler, D. M. & Fields, S.** Deep mutational scanning: a new style of protein
science. *Nature Methods* **11**, 801–807 (2014).
[doi:10.1038/nmeth.3027](https://doi.org/10.1038/nmeth.3027) ·
[PMC4410700](https://pmc.ncbi.nlm.nih.gov/articles/PMC4410700/) · paywalled at
Nature, free author manuscript at PMC

The paper that named the method and still the clearest explanation of it. Read
it for the experimental design: how a variant library is built, what selection
actually does, and why the readout is a ratio of sequencing counts rather than
a direct measurement of function.

Read it with one question in mind, because it drives your whole project: *a DMS
assay measures nearly every substitution at nearly every position.* That
density is what makes the data valuable and what makes a random split
meaningless. Fowler and Fields also discuss the noise sources — bottlenecking,
selection strength, read depth — which is useful background for why ρ ≈ 0.6 on
a within-assay split may be close to the experimental ceiling.

---

## The benchmark you used

**Notin, P. et al.** ProteinGym: large-scale benchmarks for protein fitness
prediction and design. *NeurIPS* **36** (2023). → `papers/Notin2023_ProteinGym.pdf`

Where your 217 assays, the AlphaFold structures and the precomputed CV folds
come from. Read §3 and the appendix on the cross-validation schemes closely:
the `random`, `modulo` and `contiguous` folds you spend the project
interrogating are defined there, and the paper's own framing of why it provides
three of them is worth quoting in your final report.

Note what it does *not* provide: any split that holds out a whole protein. That
gap is where your contribution sits.

---

## The two models you are closest to

**Blaabjerg, L. M. et al.** SSEmb: a joint embedding of protein sequence and
structure enables robust variant effect predictions. *Nature Communications*
**15**, 9646 (2024). → `papers/Blaabjerg2024_SSEmb.pdf`

An MSA transformer joined to a GVP-GNN over structure. Two things to take from
it. First, it is zero-shot — no DMS labels in training — so its numbers are not
directly comparable to yours and you should say so if you cite them side by
side. Second, its headline claim is that structure helps *most when the
alignment is shallow*, which is the hypothesis your MSA-depth stratification
was built to test. Your low-depth bucket shows no such effect.

**Zhong, G. et al.** PreMode predicts mode-of-action of missense variants by
deep graph representation learning of protein sequence and structural context.
*Nature Communications* **16**, 7189 (2025). → `papers/Zhong2025_PreMode.pdf`

The closest published model to yours and the one your reviewer will compare you
to. Read the methods for three specific things:

1. **Mutation injection.** PreMode edits the mutated node *before* message
   passing, so the substitution propagates. You could not afford this and used
   context-then-score instead. This is the single clearest architectural
   difference and you should be able to state it without notes.
2. **The split.** Random 80/20 *within one gene*. That is not a mistake on
   their part — the model is meant to be fine-tuned per gene, so the split
   matches the deployment. It does mean the numbers answer a different question
   from yours.
3. **Their own structure ablation.** AUROC 0.932 → 0.913 without structure.
   Modest. Your null result is less of an outlier against this paper than it
   first appears, and saying so is more honest than claiming you contradict them.

---

## Why your negative result is plausible

**Rao, R., Meier, J., Sercu, T., Ovchinnikov, S. & Rives, A.** Transformer
protein language models are unsupervised structure learners. *ICLR* (2021).
→ `papers/Rao2021_PLMsUnsupervisedStructureLearners.pdf`

The most important paper for interpreting your structure ablation. It shows
that contact maps can be read directly out of a protein language model's
attention, with no structural supervision at any point. If a language model
already encodes residue contacts, then handing the same model an 8 Å contact
graph may be giving it something it has.

Be careful how you use this. It makes the redundancy hypothesis *plausible*,
but your one-hot experiment is what actually tests it, and that test came back
negative — with ESM removed, the graph still did not help. Cite Rao to explain
why redundancy was worth testing, not as evidence that redundancy is the answer.

---

## The methods layer

**Veličković, P. et al.** Graph attention networks. *ICLR* (2018).
[arXiv:1710.10903](https://arxiv.org/abs/1710.10903) →
`papers/Velickovic2018_GraphAttentionNetworks.pdf`

The original attention-over-neighbours formulation. Short, and §2.1 is all you
strictly need.

**Brody, S., Alon, U. & Yahav, E.** How attentive are graph attention networks?
*ICLR* (2022). [arXiv:2105.14491](https://arxiv.org/abs/2105.14491) →
`papers/Brody2022_HowAttentiveAreGATs.pdf`

Read this one properly, because you use GATv2 and should be able to say why.
The argument is that the original GAT computes *static* attention: the ranking
of which neighbours matter is the same for every query node, which is a real
limitation when the whole point is that different residues care about different
parts of their environment. Moving the attention scoring after the nonlinearity
fixes it. The synthetic experiment in §3 makes the failure concrete.

---

## The methodological backbone — read these two together

**Kapoor, S. & Narayanan, A.** Leakage and the reproducibility crisis in
machine-learning-based science. *Patterns* **4**, 100804 (2023).
→ `papers/Kapoor2023_LeakageReproducibilityCrisis.pdf`

The general case for the argument you are making in one domain. They survey 294
papers across 17 fields and find leakage everywhere, and their civil-war case
study has the same shape as your result: correct the leakage and the fancy
model stops beating the simple one. Their taxonomy of leakage types gives you
vocabulary — your same-position leakage is their "non-independence between
train and test samples."

Their model info sheets are worth a look for your final report's limitations
section.

### The same problem in regulatory genomics

These three are why the argument generalises: the non-coding half of functional
genomics hit leakage earlier and already treats chromosome-holdout as standard.
None is in `papers/` (no PDFs redistributed), so follow the links.

**Tahir, M., Khan, S. S., Davie, J., Yamanaka, S. & Ashraf, A.** LOCO-EPI:
Leave-one-chromosome-out as a benchmarking paradigm for deep learning based
prediction of enhancer-promoter interactions.
[arXiv:2504.00306](https://arxiv.org/abs/2504.00306)

Enhancer-promoter models that score well under random splits "drop drastically"
under leave-one-chromosome-out. This is the same shape as your 0.291
random-contiguous gap in a completely different data modality, which is the
strongest evidence that you found a property of the evaluation rather than a
quirk of DMS.

**Rafi, A. M., Kiyota, B., Yachie, N. & de Boer, C. G.** Detecting and avoiding
homology-based data leakage in genome-trained sequence models (hashFrag).
[10.1101/2025.01.22.634321](https://doi.org/10.1101/2025.01.22.634321)

The direct methodological cousin of your Smith-Waterman homology grouping: BLAST
for candidate similar pairs, filter on a threshold, build homology-aware splits.
Worth noting in the report that they use BLAST because pairwise alignment does
not scale -- your 76-protein set is small enough that it does.

**Schreiber, J., Singh, R., Bilmes, J. & Noble, W. S.** A pitfall for machine
learning methods aiming to predict across cell types. *Genome Biology* 21, 282
(2020). [10.1186/s13059-020-02177-y](https://doi.org/10.1186/s13059-020-02177-y)

The closest match of all, mechanically. They find models "falsely appear to
perform well by effectively memorizing the average activity associated with each
locus." Substitute "residue position" for "locus" and that is exactly
same-position leakage. Cited twice in the report for this reason.

---

**Bushuiev, A. et al.** Revealing data leakage in protein interaction
benchmarks. *ICLR 2024 workshop*.
[arXiv:2404.10457](https://arxiv.org/abs/2404.10457) →
`papers/Bushuiev2024_LeakageProteinInteractionBenchmarks.pdf`

The same argument made specifically about proteins, on protein–protein
interaction benchmarks rather than DMS. Useful because it establishes that this
is a known failure mode in protein ML and not something you invented, and
because it proposes structure-aware splitting, which is adjacent to what you
did with homology groups.

Together these two give you the citation you currently lack: your report
asserts that leakage inflates reported performance and then demonstrates it on
your own data, but does not cite anyone who has argued it before. Add both.

---

## Background, linked only

**Lin, Z. et al.** Evolutionary-scale prediction of atomic-level protein
structure with a language model. *Science* **379**, 1123–1130 (2023).
[doi:10.1126/science.ade2574](https://doi.org/10.1126/science.ade2574) ·
[bioRxiv preprint](https://www.biorxiv.org/content/10.1101/2022.07.20.500902)

ESM-2 and ESMFold. You only need the ESM-2 architecture and training setup —
masked language modelling over UniRef, and the model sizes. The ESMFold half
matters indirectly: it is the demonstration that structure is recoverable from
these embeddings alone.

**Cheng, J. et al.** Accurate proteome-wide missense variant effect prediction
with AlphaMissense. *Science* **381**, eadg7492 (2023).
[doi:10.1126/science.adg7492](https://doi.org/10.1126/science.adg7492)

The state of the art for the clinical framing in your introduction. You do not
compare against it and should not pretend to — it is proteome-wide and
pathogenicity-focused rather than fitness regression.

**Jumper, J. et al.** Highly accurate protein structure prediction with
AlphaFold. *Nature* **596**, 583–589 (2021).
[doi:10.1038/s41586-021-03819-2](https://doi.org/10.1038/s41586-021-03819-2) ·
[PMC8371605](https://pmc.ncbi.nlm.nih.gov/articles/PMC8371605/)

Where every structure in your dataset came from. You do not need the
architecture. You do need to know that these are *predictions* with per-residue
confidence (pLDDT), that you never filtered on that confidence, and that
low-confidence regions are often genuinely disordered rather than wrongly
predicted. A reviewer may well ask.

---

## Gaps worth filling

Two things your reference list still does not cover.

**Assay-type heterogeneity.** Your biggest known confound is that
leave-one-group-out pools organismal fitness, activity, binding, expression and
stability. Someone has almost certainly written about comparability across DMS
assay types, and a citation there would strengthen the limitation from an
admission into an informed one.

**MSA depth and Neff/L.** You stratify every result by ProteinGym's
`MSA_Neff_L_category` but have no citation for what Neff/L measures or why it
is the right proxy for alignment quality. Worth one reference.

---

## Precedent for the methods choices (added 2026-12-01)

Papers that justify decisions your report currently makes without citation.
PDFs could not be downloaded for these — all are readable through Columbia
Libraries, and the Livesey & Marsh papers are open access at the PMC links.

### Why you rescale each assay before pooling

**Gray, V. E., Hause, R. J. & Fowler, D. M.** Analysis of large-scale
mutagenesis data to assess the impact of single amino acid substitutions.
*Genetics* **207**, 53–61 (2017). [PMC5586385](https://pmc.ncbi.nlm.nih.gov/articles/PMC5586385/)

Pooled 16 deep mutational scans of 14 proteins, 34,373 mutations. States the
reason plainly: "because the assays used to detect mutational effect differ,
we rescaled the reported mutational effect scores for each data set." This is
the citation for your per-assay z-scoring. You are not inventing a step, you
are following standard practice for pooling DMS data.

**Dunham, A. S. & Beltrao, P.** Exploring amino acid functions in a deep
mutational landscape. *Molecular Systems Biology* **17**, e10305 (2021).
[PMC8297461](https://pmc.ncbi.nlm.nih.gov/articles/PMC8297461/)

Same move at larger scale: 28 studies, 30 proteins, normalised into one
format. Use alongside Gray et al. if you want two.

### Why Spearman, per assay, rather than a pooled correlation

ProteinGym states the reason in its own §3, and you already have the PDF:
"Due to the often non-linear relationship between protein function and
organism fitness, the Spearman's rank correlation coefficient is the most
generally appropriate metric." It also cautions that "computing average
Spearman correlations across proteins can be misleading", because
experimental limitations affect different proteins to different extents.

### Prior measurement of inter-assay agreement — read this one

**Livesey, B. J. & Marsh, J. A.** Updated benchmarking of variant effect
predictors using deep mutational scanning. *Molecular Systems Biology*
**19**, e11474 (2023). [PMC10407742](https://pmc.ncbi.nlm.nih.gov/articles/PMC10407742/)
· doi:10.15252/msb.202211474

**They did the inter-assay analysis before you did.** Their words: "We
calculated the absolute Spearman's correlations between these score sets in
the same protein to gauge the reproducibility of DMS results under different
conditions." What they found:

- above 0.9 between experiments in extremely similar conditions
- below 0.3 for assays under highly varying conditions or alternate metrics
- most alternative assays between 0.4 and 0.6, **median 0.54**

Your numbers on ProteinGym's 95: **0.610** same measurement type, **0.478**
different type, over 22 pairs. Their median of 0.54 sits between the two. That
is independent corroboration on a different dataset, which is a good thing to
be able to say — but it does mean the finding is not novel and must be cited,
not claimed.

They also make the ceiling argument for you, noting their inter-assay
correlations are "similar to the level of correlation between DMS and the top
VEPs in our previous study".

Two further details worth knowing. When a protein has several DMS datasets
they keep only one, chosen by highest median absolute Spearman against all
predictors — a selection you do not make, since you keep all 34. And they
retract an earlier claim that growth-rate assays are more disease-relevant
than expression assays, which is a caution against over-reading your own
assay-type split.

**Livesey, B. J. & Marsh, J. A.** Using deep mutational scanning to benchmark
variant effect predictors and identify disease mutations. *Molecular Systems
Biology* **16**, e9380 (2020). [PMC7336272](https://pmc.ncbi.nlm.nih.gov/articles/PMC7336272/)

The earlier paper, and the origin of the data-circularity argument that is
adjacent to your leakage work.
