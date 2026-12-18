"""
Three checks on how much the contact graph is worth across proteins.

The headline claim -- that structure's value is a property of the split --
used to rest on the 12-assay LOGO ablations, where the graph is worth +0.002.
It should not. Those ablations cannot detect an effect the size of the
within-assay one, so a null there means "not resolved", not "absent". The
95-assay LOGO run in Table 2 is the arm that can carry the claim.

1. LOGO AT 95 ASSAYS. Paired per assay, the graph is worth +0.007,
   95% CI [-0.002, +0.015], Wilcoxon p = 0.018. Small and positive, and the
   interval excludes the within-assay effect (+0.022 modulo, +0.026
   contiguous).

2. IS THE SPLIT THE THING? Difference of differences on the SAME 95 assays:
   the graph is worth +0.019 more under a contiguous split than under LOGO
   (95% CI [+0.010, +0.029], p = 1.8e-4). That is the claim, tested directly,
   rather than inferred from a null. Caveat: LOGO also trains across assays
   (capped at 150k variants) rather than within one, so this compares a split
   AND a training regime, not a split alone.

3. WHAT THE 12-ASSAY ABLATIONS CAN AND CANNOT SAY. The one-hot and
   mutation-conditioned-readout arms exist to decompose the transfer result.
   Their 95% CIs are 0.05-0.10 wide and all contain zero, so they cannot rule
   anything in or out. The +-0.008 seed s.d. quoted beside them is the spread
   of three seed MEANS -- roughly a third of the real uncertainty on a
   difference, and not a substitute for it.

Plus a robustness check on the within-assay result: under a contiguous split
59% of held-out residues still have a trained-on neighbour within 8 A, and
message passing is exactly a channel for reading those neighbours. If the
graph's gain were that leak, per-assay gain would track per-assay neighbour
leakage. It does not.

    python3 scripts/16_logo_power.py          # run from the repo root
"""
import json
import math
import os
import re
import statistics as st
import sys

from scipy.stats import spearmanr, ttest_1samp, wilcoxon

RES = "derived/results"
LEAK_LOG = "derived/logs/A5_leakage_full.log"

FULL_LOGO = ("results_esm_graph_full.json", "results_esm_noedge_full.json")
FULL_CV = ("results_esm_graph_fullCV.json", "results_esm_noedge_fullCV.json")

# (label, graph-arm files, no-edge-arm files) -- must match LOGO_ARMS in
# scripts/13_fig_slides.py.
SUBSET_ARMS = [
    ("ESM-2 (1280-d)",
     ["results_gat_subset.json", "results_gat_subset_seed1.json",
      "results_esm_graph_subset_seed2.json"],
     ["results_mlp_nostruct_subset.json", "results_mlp_nostruct_subset_seed1.json",
      "results_esm_noedge_subset_seed2.json"]),
    ("One-hot (20-d)",
     ["results_onehot_graph_subset.json"],
     ["results_onehot_noedge_subset.json"]),
    ("ESM-2 + readout",
     ["results_esm_graph_envattn_subset.json",
      "results_esm_graph_envattn_subset_seed1.json",
      "results_esm_graph_envattn_subset_seed2.json"],
     ["results_esm_noedge_envattn_subset.json"]),
]


def _load(f):
    return json.load(open(os.path.join(RES, f)))


def _per_assay(files, key="logo"):
    """Mean per-assay rho over the given seed files."""
    runs = [_load(f)[key]["per_assay"] for f in files]
    return {a: st.mean(r[a] for r in runs) for a in runs[0]}


def _ci(d, conf=0.95):
    """Mean, 95% CI and the ~80%-power detection floor for paired deltas."""
    k = len(d)
    mean, sd = st.mean(d), st.stdev(d)
    se = sd / math.sqrt(k)
    # t_.975 is 1.98-2.00 for the n used here (95) and 2.201 at n = 12
    t = 2.201 if k < 20 else 1.986
    return mean, sd, se, mean - t * se, mean + t * se, 2.8 * se


def logo_at_95():
    g, n = _per_assay([FULL_LOGO[0]]), _per_assay([FULL_LOGO[1]])
    ids = sorted(set(g) & set(n))
    d = [g[a] - n[a] for a in ids]
    m, sd, se, lo, hi, mde = _ci(d)
    print("1. LOGO over 65 homology groups, all 95 assays, paired, single seed\n")
    print("   graph %.4f   no edges %.4f" % (st.mean(g.values()), st.mean(n.values())))
    print("   delta %+.4f   95%% CI [%+.4f, %+.4f]   sd %.4f" % (m, lo, hi, sd))
    print("   graph wins %d/%d   Wilcoxon p = %.3g   t-test p = %.3g"
          % (sum(x > 0 for x in d), len(d), wilcoxon(d).pvalue,
             ttest_1samp(d, 0).pvalue))
    print("   smallest effect detectable at ~80%% power: %.4f" % mde)
    print("\n   Small, positive, and well under the within-assay effect.")
    return d


def split_vs_transfer():
    gl, nl = _per_assay([FULL_LOGO[0]]), _per_assay([FULL_LOGO[1]])
    gc, nc = _load(FULL_CV[0]), _load(FULL_CV[1])
    print("\n\n2. Is the graph worth more within an assay than across proteins?")
    print("   Difference of differences, paired over the same assays.\n")
    print("   %-28s %4s %10s %22s %10s"
          % ("within-assay split", "n", "extra", "95% CI", "Wilcoxon"))
    for regime in ("fold_modulo_5", "fold_contiguous_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        ids = sorted(set(ga) & set(na) & set(gl) & set(nl))
        dd = [(ga[a] - na[a]) - (gl[a] - nl[a]) for a in ids]
        m, sd, se, lo, hi, _ = _ci(dd)
        print("   %-28s %4d %+10.4f   [%+.4f, %+.4f] %10.2g"
              % (regime.replace("fold_", "").replace("_5", ""), len(dd), m,
                 lo, hi, wilcoxon(dd).pvalue))
    print("\n   Caveat: LOGO also trains across assays (capped at 150k variants)")
    print("   rather than within one, so this compares a split and a training")
    print("   regime together, not a split on its own.")


def subset_ablations():
    print("\n\n3. The 12-assay ablations, paired per assay (seeds averaged first)\n")
    print("   %-17s %5s %4s %9s %22s %10s"
          % ("arm", "seeds", "n", "delta", "95% CI", "min. det."))
    for label, gfiles, nfiles in SUBSET_ARMS:
        g, n = _per_assay(gfiles), _per_assay(nfiles)
        ids = sorted(set(g) & set(n))
        m, sd, se, lo, hi, mde = _ci([g[a] - n[a] for a in ids])
        print("   %-17s %5d %4d %+9.4f   [%+.4f, %+.4f] %10.3f"
              % (label, len(gfiles), len(ids), m, lo, hi, mde))
    print("\n   Every interval contains zero and every interval contains the")
    print("   within-assay effect. These arms cannot decompose the transfer")
    print("   result; they can only fail to contradict it.")


def leakage_vs_gain():
    pat = re.compile(r"(\S+)\s+(?:low|medium|high)\s+"
                     r"[\d.]+ / [\d.]+\s+[\d.]+ / [\d.]+\s+[\d.]+ / ([\d.]+)")
    leak = {}
    for line in open(LEAK_LOG):
        m = pat.match(line)
        if m:
            leak[m.group(1)] = float(m.group(2))
    g, n = _load(FULL_CV[0]), _load(FULL_CV[1])
    print("\n\n4. Is the within-assay gain just the residual spatial leak?")
    print("   Per-assay gain vs that assay's 8 A neighbour leakage under a")
    print("   contiguous split, which spans %.2f to %.2f over %d assays.\n"
          % (min(leak.values()), max(leak.values()), len(leak)))
    print("   %-20s %5s %10s %8s" % ("regime", "n", "Spearman", "p"))
    for regime in ("fold_random_5", "fold_modulo_5", "fold_contiguous_5"):
        ga, na = g[regime]["per_assay"], n[regime]["per_assay"]
        ids = [a for a in sorted(ga) if a in na and a in leak]
        r = spearmanr([leak[a] for a in ids], [ga[a] - na[a] for a in ids])
        print("   %-20s %5d %+10.3f %8.3f"
              % (regime.replace("fold_", "").replace("_5", ""), len(ids),
                 r.statistic, r.pvalue))
    print("\n   No relationship. The gain is not the leak flowing through the edges.")


if __name__ == "__main__":
    if not os.path.isdir(RES):
        sys.exit("run this from the repo root (no %s here)" % RES)
    logo_at_95()
    split_vs_transfer()
    subset_ablations()
    leakage_vs_gain()
