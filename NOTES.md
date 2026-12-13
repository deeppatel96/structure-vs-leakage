

### To Do:
Moved to `TODO.md`, which now holds all actionable work. This file keeps the
learning resources below.



### Learning resources
Graph attention networks
Start with Aleksa Gordić (The AI Epiphany) — a ~38 min walkthrough of the GAT paper covering graph theory basics, the attention mechanism, multi-head variants, and the relationship to transformers, plus a companion project walkthrough on the Cora dataset. (paper explainer)

The one idea to internalize: nodes assign different importance to different neighbours, with weights computed from the interacting nodes' features — versus GCN, which weights neighbours by degree alone. That's exactly why it suits your problem: not every residue within 8 Å matters equally.

Read the two papers directly — they're short. Veličković et al. 2018, and Brody et al. 2022 on why original GAT attention is "static" and GATv2 fixes it. You're using GATv2, so you should be able to say why.

Deep mutational scanning
The Atlas of Variant Effects Alliance resources page has an "Introduction to Deep Mutational Scanning" animation and a "DMS Basics" video with Kenny Matreyek.

For reading, Livesey & Marsh's review is the best short overview of DMS and predictors, including the data-circularity problem — directly relevant to your leakage argument.

Protein language models
No strong video surfaced. The best hands-on routes are Meta's ESM variant-prediction notebook (Colab-ready) and this ESM-2 650M embedding tutorial — the same model you're using. For concepts, Protein Language Models Explained separates the language model from the structure predictor, a distinction people routinely conflate.

Note ESM3 and ESM C now exist; check whether a tutorial targets ESM-2 before copying code.

Data leakage — read this before you defend your result
This is where your contribution sits, so know the literature.

Detecting and avoiding homology-based data leakage in genome-trained sequence models (Rafi et al.) — the closest precedent. Shows standard splits ignore within-genome homology and inflate performance; introduces hashFrag for homology-aware splits.
Revealing data leakage in protein interaction benchmarks (Bushuiev et al.) — finds sequence-similarity splitting still leaks for protein complexes and argues for splitting by 3D interface similarity. This is the paper nearest your own finding: sequence-level controls don't protect a structure-aware model.
Standard clustering tools for homology-aware splits are CD-HIT, MMseqs2 and HHblits. You used pairwise Smith-Waterman, which is fine at 76 proteins but doesn't scale — worth one sentence acknowledging that.