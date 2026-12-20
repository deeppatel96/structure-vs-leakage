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
import csv
import json
import math
import os
import random
import re
import statistics as st
import sys

from scipy.stats import kruskal, spearmanr, ttest_1samp, wilcoxon

RES = "derived/results"
LEAK_LOG = "derived/logs/A5_leakage_full.log"
GROUPS = "scripts/protein_groups_full.tsv"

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


def _groups():
    """DMS_id -> (protein_group, MSA_depth) for the 95 selected assays."""
    out = {}
    with open(GROUPS) as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            out[row["DMS_id"]] = (row["protein_group"], row["MSA_depth"])
    return out


def _cluster_ci(pairs, n_boot=20000, seed=0):
    """95% CI for a mean, resampling whole homology groups with replacement.

    Assays are not independent: 95 of them come from 76 proteins in 65
    homology groups, and two assays on the same protein share its structure,
    its ESM embedding and most of its measured positions. Treating them as 95
    independent draws understates the uncertainty. This resamples the groups.

    `pairs` is [(dms_id, value), ...].
    """
    by_group = {}
    for dms_id, v in pairs:
        by_group.setdefault(_groups()[dms_id][0], []).append(v)
    keys = list(by_group)
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        drawn = [by_group[keys[rng.randrange(len(keys))]] for _ in keys]
        flat = [v for grp in drawn for v in grp]
        means.append(sum(flat) / len(flat))
    means.sort()
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return lo, hi, len(keys)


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


def seed_noise():
    """How much of the within-assay effect could be one lucky training run?

    A Wilcoxon over 95 assays answers "is the graph ahead on more assays than
    chance IN THIS RUN", which is not the same as "would a rerun show this
    again". Phase J trained both arms twice more under fold_modulo_5 at the
    full 95 assays, so the modulo row below is a direct measurement rather
    than an estimate borrowed from the 12-assay LOGO runs.
    """
    GRAPH = ["results_esm_graph_fullCV.json",
             "results_esm_graph_fullCV_seed1.json",
             "results_esm_graph_fullCV_seed2.json"]
    NOEDGE = ["results_esm_noedge_fullCV.json",
              "results_esm_noedge_fullCV_seed1.json",
              "results_esm_noedge_fullCV_seed2.json"]
    REG = "fold_modulo_5"

    print("\n\n5. How much of the within-assay effect is one lucky seed?\n")

    # --- measured directly, 95 assays, three seeds per arm -----------------
    per_seed = []
    for gf, nf in zip(GRAPH, NOEDGE):
        ga = _load(gf)[REG]["per_assay"]
        na = _load(nf)[REG]["per_assay"]
        ids = sorted(set(ga) & set(na))
        per_seed.append((st.mean(ga[a] for a in ids),
                         st.mean(na[a] for a in ids),
                         st.mean(ga[a] - na[a] for a in ids), len(ids)))
    gm = [x[0] for x in per_seed]
    nm = [x[1] for x in per_seed]
    dm = [x[2] for x in per_seed]
    sd_delta = st.stdev(dm)

    print("   modulo, 95 assays, three independent seeds per arm\n")
    print("   %-7s %10s %10s %10s" % ("seed", "graph", "no edges", "delta"))
    for i, (g, n, d, _) in enumerate(per_seed):
        print("   %-7d %10.4f %10.4f %+10.4f" % (i, g, n, d))
    print("   %-7s %10.4f %10.4f %+10.4f" % ("mean", st.mean(gm), st.mean(nm),
                                             st.mean(dm)))
    print("   %-7s %10.4f %10.4f %10.4f" % ("s.d.", st.stdev(gm),
                                            st.stdev(nm), sd_delta))
    print("\n   s.d. of a single-seed modulo delta: %.4f" % sd_delta)
    print("   mean delta / seed s.d.            : %.1fx" %
          (st.mean(dm) / sd_delta))

    # --- the 12-assay LOGO seeds, kept as the only handle on LOGO ----------
    gl = [_load(f)["logo"]["mean"] for f in
          ["results_gat_subset.json", "results_gat_subset_seed1.json",
           "results_esm_graph_subset_seed2.json"]]
    nl = [_load(f)["logo"]["mean"] for f in
          ["results_mlp_nostruct_subset.json",
           "results_mlp_nostruct_subset_seed1.json",
           "results_esm_noedge_subset_seed2.json"]]
    sd_logo = math.sqrt(st.stdev(gl) ** 2 + st.stdev(nl) ** 2)
    print("   same quantity from 12-assay LOGO  : %.4f  (%.1fx larger)"
          % (sd_logo, sd_logo / sd_delta))

    print("\n   %-12s %9s %10s %12s %24s"
          % ("split", "delta", "assay se", "with seed", "95% CI with seed"))
    gc, nc = _load(FULL_CV[0]), _load(FULL_CV[1])
    for regime in ("fold_modulo_5", "fold_contiguous_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        ids = sorted(set(ga) & set(na))
        d = [ga[a] - na[a] for a in ids]
        m, sd, se, _, _, _ = _ci(d)
        # modulo has its own seeds; contiguous has none, so it borrows them
        sd_seed = sd_delta if regime == "fold_modulo_5" else sd_logo
        tot = math.sqrt(se ** 2 + sd_seed ** 2)
        print("   %-12s %+9.4f %10.4f %12.4f   [%+.4f, %+.4f]%s"
              % (regime.replace("fold_", "").replace("_5", ""), m, se, tot,
                 m - 1.96 * tot, m + 1.96 * tot,
                 "" if regime == "fold_modulo_5" else "  (borrowed s.d.)"))

    print("\n   Measured at 95 assays, the modulo effect is about %.0f times"
          % (st.mean(dm) / sd_delta))
    print("   the run-to-run training noise, and the interval no longer")
    print("   touches zero once seed variance is folded in. The earlier")
    print("   'about twice the noise' came from 12-assay LOGO, which")
    print("   overstates the spread by %.0fx: a 95-assay mean averages over"
          % (sd_logo / sd_delta))
    print("   more assays and 5 folds, which damps it. Contiguous still has")
    print("   no seed replicates and borrows the LOGO s.d., so its interval")
    print("   above is the conservative one. Three seeds remains a noisy")
    print("   basis for a s.d. The p = 6e-13 from the per-assay Wilcoxon is")
    print("   a statement about assays within one run either way, and should")
    print("   not be quoted as the strength of the finding.")


def regime_agreement():
    """If per-assay gains were stable, they would agree across regimes.

    random / modulo / contiguous are SEPARATE trainings of both arms, so the
    correlation between their per-assay gains is an independent-replication
    check that costs nothing.
    """
    gc, nc = _load(FULL_CV[0]), _load(FULL_CV[1])
    D = {}
    for regime in ("fold_random_5", "fold_modulo_5", "fold_contiguous_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        D[regime] = {a: ga[a] - na[a] for a in sorted(set(ga) & set(na))}
    print("\n\n6. Do per-assay gains agree across independently trained regimes?\n")
    ks = list(D)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            ids = sorted(set(D[ks[i]]) & set(D[ks[j]]))
            r = spearmanr([D[ks[i]][a] for a in ids], [D[ks[j]][a] for a in ids])
            print("   %-12s vs %-12s  Spearman %+.3f  p = %.2g  (n = %d)"
                  % (ks[i][5:-2], ks[j][5:-2], r.statistic, r.pvalue, len(ids)))
    print("\n   Barely. Which assays the graph helps is largely not reproducible")
    print("   between runs, so the per-assay scatter is mostly run-to-run")
    print("   variation. The MEAN shift survives; the per-assay pattern does not,")
    print("   and nothing should be claimed about which assays benefit.")


def cluster_bootstrap():
    """Every interval in the paper, re-done resampling homology groups.

    Raised by the interim-report peer review (Xiang Fu): "since some assays
    are from the same protein, I would resample entire homology groups to
    create the bootstrap samples and estimate the standard error of the mean
    change." He is right, and it applies to every per-assay interval here.
    """
    print("\n\n7. Intervals resampling homology groups, not assays\n")
    gl, nl = _per_assay([FULL_LOGO[0]]), _per_assay([FULL_LOGO[1]])
    gc, nc = _load(FULL_CV[0]), _load(FULL_CV[1])
    known = _groups()

    rows = []
    for regime in ("fold_random_5", "fold_modulo_5", "fold_contiguous_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        ids = [a for a in sorted(set(ga) & set(na)) if a in known]
        rows.append((regime.replace("fold_", "").replace("_5", ""),
                     [(a, ga[a] - na[a]) for a in ids]))
    ids = [a for a in sorted(set(gl) & set(nl)) if a in known]
    rows.append(("LOGO (95 assays)", [(a, gl[a] - nl[a]) for a in ids]))
    for regime in ("fold_modulo_5", "fold_contiguous_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        both = [a for a in sorted(set(ga) & set(na) & set(gl) & set(nl))
                if a in known]
        rows.append(("%s minus LOGO" % regime.replace("fold_", "").replace("_5", ""),
                     [(a, (ga[a] - na[a]) - (gl[a] - nl[a])) for a in both]))

    print("   %-22s %9s %22s %22s"
          % ("quantity", "mean", "naive 95% CI (assays)", "cluster 95% CI"))
    for label, pairs in rows:
        vals = [v for _, v in pairs]
        m, sd, se, lo, hi, _ = _ci(vals)
        clo, chi, k = _cluster_ci(pairs)
        flag = "" if (chi - clo) >= (hi - lo) else "   (narrower)"
        print("   %-22s %+9.4f   [%+.4f, %+.4f]   [%+.4f, %+.4f]%s"
              % (label, m, lo, hi, clo, chi, flag))
    print("\n   %d assays fall in %d homology groups. Quote the cluster"
          % (len(rows[0][1]), _cluster_ci(rows[0][1])[2]))
    print("   intervals; the naive ones assume 95 independent draws.")
    print("\n   They barely differ, and that is itself the finding: 46 of the 65")
    print("   groups hold a single assay, so only 49 assays share a group with")
    print("   anything (11 pairs, 7 triples, one group of 6). Clustering can")
    print("   only widen an interval through within-group correlation, and")
    print("   there is little of it to exploit. An interval may even come out")
    print("   slightly narrower, which is Monte Carlo noise, not an error.")
    print("   So the dependence the review flagged is real but small here, and")
    print("   it is NOT the reason the headline is fragile -- single-seed")
    print("   training (section 5) is.")


def msa_depth():
    """Does the graph help most where there are fewest homologues?

    The reviewer's suggestion (iv): "perhaps graphs are most useful for
    proteins with very few known homologs."
    """
    known = _groups()
    gc, nc = _load(FULL_CV[0]), _load(FULL_CV[1])
    print("\n\n8. Graph benefit by MSA depth (reviewer's suggestion iv)\n")
    print("   %-12s %26s %28s" % ("", "mean delta by depth", ""))
    print("   %-12s %8s %8s %8s %10s" % ("split", "low", "medium", "high",
                                         "Kruskal p"))
    for regime in ("fold_modulo_5", "fold_contiguous_5", "fold_random_5"):
        ga, na = gc[regime]["per_assay"], nc[regime]["per_assay"]
        buckets = {"low": [], "medium": [], "high": []}
        for a in sorted(set(ga) & set(na)):
            if a in known:
                buckets[known[a][1]].append(ga[a] - na[a])
        p = kruskal(*buckets.values()).pvalue
        print("   %-12s %8.4f %8.4f %8.4f %10.3f"
              % (regime.replace("fold_", "").replace("_5", ""),
                 st.mean(buckets["low"]), st.mean(buckets["medium"]),
                 st.mean(buckets["high"]), p))
    print("\n   n = %s assays at low/medium/high depth."
          % "/".join(str(sum(1 for a in known.values() if a[1] == d))
                     for d in ("low", "medium", "high")))


if __name__ == "__main__":
    if not os.path.isdir(RES):
        sys.exit("run this from the repo root (no %s here)" % RES)
    logo_at_95()
    split_vs_transfer()
    subset_ablations()
    leakage_vs_gain()
    seed_noise()
    regime_agreement()
    cluster_bootstrap()
    msa_depth()
