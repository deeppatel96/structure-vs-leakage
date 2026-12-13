#!/usr/bin/env python3
"""
Supervised graph attention network for variant effect prediction, with a
structure-free ablation.

Model
-----
A graph attention network reads the protein once and produces a structural
context embedding for every residue: each node starts from its ESM-2
embedding and attends over its spatial neighbours (Ca-Ca < 8 A) using the
21-dimensional edge features from 04_build_graphs.py. A variant is then scored
by a head that sees three things -- the context at the mutated residue, a
pooled summary of the whole protein, and the identity of the substitution.

Why context-then-score rather than injecting the mutation before message
passing: thousands of variants share one protein, and they differ in exactly
one node. Replicating the graph per variant costs B times the message passing
for B variants, which measured at 3.4 s/step (19 variants/sec) on this
hardware -- far too slow to evaluate four regimes overnight. Computing the
context once per protein and sharing it across its variants is roughly two
orders of magnitude cheaper. The tradeoff is that the substitution cannot
propagate through the graph; what the GNN supplies is the micro-environment,
and the head decides what a given substitution does in that environment. The
ablation below remains an exact test of whether that environment helps.

Ablation
--------
`--no-structure` drops every edge, so attention has nothing to aggregate and
the model reduces to an MLP on each residue's own features. Same parameter
count, same training, same splits: the only difference is whether the 3D
neighbourhood is visible.

Mutation propagation
--------------------
`--mutprop` abandons the shared context and tests the objection the ablation
above cannot answer: context-then-score lets the graph describe *where* a
residue sits, but never what happens when a specific substitution is placed
there, because the mutation enters only at the head. With `--mutprop` the
substitution is added to its own node *before* message passing, so the
perturbation reaches the neighbourhood the way a real one does.

That needs one graph replica per variant. Even with the injection moved after
the 1280 -> 128 projection, so that what gets tiled is the hidden
representation and not the ESM matrix, GATv2 still materialises
heads x hidden floats per edge per replica: measured at ~9 s per optimiser
step, i.e. 10-20 h per seed. `--max-train=N` subsamples training variants per
assay per epoch to bring that down; the comparison arm must be run under the
same cap for the numbers to mean anything.

`--neighbor-readout` is the cheap test of the same claim. The shared context
is kept, but the mutated residue's own contact neighbours are pooled with
attention weights computed *from the substitution*, so the mutation decides
how its structural environment is read rather than being concatenated on
afterwards. Cost is B x degree x hidden -- negligible. It tests the
first-order interaction only, not multi-hop spread of the perturbation.

Usage:
    python 08_gat_model.py <selected.txt> <fold_dir> <embedding_dir> \
        <graph_dir> <groups.tsv> <out_dir> [--regimes=a,b] [--epochs=N]
        [--no-structure] [--structure-only] [--mutprop] [--smoke]
"""
import csv
import json
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
from scipy.stats import spearmanr
from torch_geometric.nn import GATv2Conv

csv.field_size_limit(10_000_000)

AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"
AA_INDEX = {a: i for i, a in enumerate(AMINO_ACIDS)}
FOLD_COLUMNS = ["fold_random_5", "fold_modulo_5", "fold_contiguous_5"]

HIDDEN = 128
HEADS = 4
LAYERS = 3
DROPOUT = 0.1
LR = 1e-3
WEIGHT_DECAY = 1e-5
CHUNK = 512          # variants scored per optimiser step
MUTPROP_CHUNK = 64   # one graph replica per variant, so far fewer per step
MAX_EPOCHS = 25
PATIENCE = 4


# --------------------------------------------------------------------------- IO

def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                out.append(tuple(line.split("\t")))
    return out


def read_index(path):
    mapping = {}
    with open(path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            dms_id, key, _seq_len = line.rstrip("\n").split("\t")
            mapping[dms_id] = key
    return mapping


def read_groups(path):
    mapping = {}
    with open(path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            dms_id, _stem, _depth, group = line.rstrip("\n").split("\t")
            mapping[dms_id] = group
    return mapping


def load_wt_sequences(ref_path):
    """DMS_id -> target sequence, for the structure-only arm."""
    with open(ref_path, newline="", encoding="utf-8") as fh:
        return {r["DMS_id"]: r["target_seq"].strip().upper()
                for r in csv.DictReader(fh)}


def onehot_sequence(seq):
    """(L, 20) one-hot of wild-type residue identity: no ESM, no evolution."""
    x = np.zeros((len(seq), 20), dtype=np.float32)
    for i, aa in enumerate(seq):
        j = AA_INDEX.get(aa)
        if j is not None:
            x[i, j] = 1.0
    return x


def load_variants(fold_path, n_residues):
    pos, alt, score = [], [], []
    folds = {c: [] for c in FOLD_COLUMNS}
    with open(fold_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            token = row["mutant"].split(":")[0].strip()
            try:
                p = int(token[1:-1])
            except (ValueError, IndexError):
                continue
            a = token[-1]
            if a not in AA_INDEX or not (1 <= p <= n_residues):
                continue
            pos.append(p - 1)
            alt.append(AA_INDEX[a])
            score.append(float(row["DMS_score"]))
            for c in FOLD_COLUMNS:
                folds[c].append(int(row[c]))
    return (np.array(pos, dtype=np.int64), np.array(alt, dtype=np.int64),
            np.array(score, dtype=np.float32),
            {c: np.array(v, dtype=np.int64) for c, v in folds.items()})


# ------------------------------------------------------------------------ model

class VariantGAT(nn.Module):
    def __init__(self, esm_dim, edge_dim, hidden=HIDDEN, layers=LAYERS,
                 heads=HEADS, use_structure=True, mutprop=False,
                 env_readout=False):
        super().__init__()
        self.use_structure = use_structure
        self.mutprop = mutprop
        self.env_readout = env_readout
        self.hidden = hidden
        self.esm_proj = nn.Linear(esm_dim, hidden)
        self.in_norm = nn.LayerNorm(hidden)
        self.act = nn.GELU()

        self.convs = nn.ModuleList()
        self.norms = nn.ModuleList()
        for _ in range(layers):
            self.convs.append(
                GATv2Conv(hidden, hidden, heads=heads, concat=False,
                          edge_dim=edge_dim, dropout=DROPOUT,
                          add_self_loops=True, fill_value=0.0)
            )
            self.norms.append(nn.LayerNorm(hidden))

        self.mut_proj = nn.Sequential(nn.Linear(21, hidden), nn.GELU())
        # Only used under --mutprop: the substitution as a node-space vector,
        # added to the mutated residue before any message passing happens.
        self.mut_inject = nn.Linear(21, hidden)
        # Only used under --neighbor-readout: turns the substitution into a
        # query over the mutated residue's contact neighbours.
        self.nbr_query = nn.Linear(21, hidden)
        self.head = nn.Sequential(
            nn.Linear(hidden * (4 if env_readout else 3), hidden),
            nn.GELU(), nn.Dropout(DROPOUT),
            nn.Linear(hidden, hidden // 2), nn.GELU(),
            nn.Linear(hidden // 2, 1),
        )

    def project(self, feats):
        """Node features -> hidden. Shared by both paths, once per protein."""
        return self.in_norm(self.act(self.esm_proj(feats)))

    def context(self, esm, edge_index, edge_attr):
        """One pass over the protein -> (N, hidden) structural context."""
        h = self.project(esm)
        for conv, norm in zip(self.convs, self.norms):
            h = norm(h + torch.relu(conv(h, edge_index, edge_attr)))
        return h

    def score(self, ctx, positions, mut_feats, prot=None):
        node = ctx[positions]                                  # (B, H)
        pooled = ctx.mean(dim=0, keepdim=True).expand(node.shape[0], -1)
        mut = self.mut_proj(mut_feats)                         # (B, H)
        parts = [node, pooled, mut]
        if self.env_readout:
            parts.append(self.environment(ctx, positions, mut_feats, prot))
        return self.head(torch.cat(parts, dim=1)).squeeze(-1)

    def environment(self, ctx, positions, mut_feats, prot):
        """Pool the mutated residue's contact neighbours, queried by the
        substitution.

        The shared context says what the neighbourhood *is*; the query makes
        which part of it matters depend on the substitution being made. That
        is the interaction plain context-then-score cannot represent.
        """
        idx = prot.nbr_idx[positions]                          # (B, D)
        mask = prot.nbr_mask[positions]                        # (B, D)
        nb = ctx[idx]                                          # (B, D, H)

        q = self.nbr_query(mut_feats).unsqueeze(1)             # (B, 1, H)
        logits = (nb * q).sum(-1) / (self.hidden ** 0.5)       # (B, D)
        logits = logits.masked_fill(~mask, float("-inf"))

        # A residue with no contacts would give an all -inf row; keep it at
        # zero rather than letting softmax emit NaN.
        has_nbr = mask.any(dim=1, keepdim=True)
        logits = torch.where(has_nbr, logits, torch.zeros_like(logits))
        w = torch.softmax(logits, dim=1).unsqueeze(-1)         # (B, D, 1)
        return (w * nb).sum(dim=1) * has_nbr.to(nb.dtype)

    def propagate_mutated(self, h0, edge_index, edge_attr, positions, mut_feats):
        """Inject the substitution at its own node, THEN message-pass.

        One replica of the graph per variant, batched block-diagonally, so a
        mutation's effect spreads to its spatial neighbours across the three
        conv layers instead of being concatenated on at the end.
        """
        dev = h0.device
        n, b = h0.shape[0], positions.shape[0]
        rows = torch.arange(b, device=dev)

        h = h0.unsqueeze(0).repeat(b, 1, 1)                    # (B, N, H)
        h[rows, positions] = h[rows, positions] + self.mut_inject(mut_feats)
        h = h.reshape(b * n, -1)

        e = edge_index.shape[1]
        offs = (rows * n).repeat_interleave(e)                 # (B*E,)
        ei = edge_index.repeat(1, b) + offs
        ea = edge_attr.repeat(b, 1)

        for conv, norm in zip(self.convs, self.norms):
            h = norm(h + torch.relu(conv(h, ei, ea)))

        h = h.reshape(b, n, -1)
        node = h[rows, positions]                              # (B, H)
        pooled = h.mean(dim=1)                                 # (B, H)
        mut = self.mut_proj(mut_feats)
        return self.head(torch.cat([node, pooled, mut], dim=1)).squeeze(-1)

    def run_chunk(self, prot, positions, mut_feats):
        """Score one chunk of variants, whichever path this model uses."""
        if self.mutprop:
            return self.propagate_mutated(
                self.project(prot.esm), prot.edge_index, prot.edge_attr,
                positions, mut_feats)
        return self.score(
            self.context(prot.esm, prot.edge_index, prot.edge_attr),
            positions, mut_feats, prot)


# --------------------------------------------------------------------- plumbing

def pick_device():
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class ProteinTensors:
    def __init__(self, embedding, graph, device, use_structure):
        self.n = embedding.shape[0]
        self.esm = torch.from_numpy(embedding).to(device)
        edge_dim = graph["edge_attr"].shape[1]
        if use_structure:
            self.edge_index = torch.from_numpy(graph["edge_index"]).to(device)
            self.edge_attr = torch.from_numpy(graph["edge_attr"]).to(device)
        else:
            self.edge_index = torch.zeros((2, 0), dtype=torch.long, device=device)
            self.edge_attr = torch.zeros((0, edge_dim), dtype=torch.float32,
                                         device=device)
        self.device = device
        self.nbr_idx, self.nbr_mask = self._neighbour_table(device)

    def _neighbour_table(self, device):
        """(N, Dmax) padded contact lists + validity mask, for the readout.

        Built from the same edges the GNN sees, so --no-structure yields an
        all-false mask and the readout contributes nothing -- exactly the
        behaviour the ablation needs.
        """
        ei = self.edge_index.cpu().numpy()
        lists = [[] for _ in range(self.n)]
        for src, dst in zip(ei[0], ei[1]):
            if src != dst:
                lists[int(dst)].append(int(src))
        width = max(1, max((len(l) for l in lists), default=1))

        idx = np.zeros((self.n, width), dtype=np.int64)
        mask = np.zeros((self.n, width), dtype=bool)
        for i, l in enumerate(lists):
            if l:
                idx[i, :len(l)] = l
                mask[i, :len(l)] = True
        return (torch.from_numpy(idx).to(device),
                torch.from_numpy(mask).to(device))


def mut_tensor(alts, device):
    b = alts.shape[0]
    mut = torch.zeros((b, 21), device=device)
    mut[:, 0] = 1.0
    mut[torch.arange(b, device=device), 1 + alts] = 1.0
    return mut


def predict(model, prot, pos, alt, device, chunk=4096):
    """Score every variant of this protein, in chunks."""
    out = []
    if model.mutprop:
        chunk = MUTPROP_CHUNK * 2        # no gradients to retain, so go wider
        for start in range(0, len(pos), chunk):
            p = torch.from_numpy(pos[start:start + chunk]).to(device)
            a = torch.from_numpy(alt[start:start + chunk]).to(device)
            out.append(model.run_chunk(prot, p, mut_tensor(a, device))
                       .cpu().numpy())
        return np.concatenate(out) if out else np.array([])

    # Shared-context path: one GNN pass for the whole protein.
    ctx = model.context(prot.esm, prot.edge_index, prot.edge_attr)
    for start in range(0, len(pos), chunk):
        p = torch.from_numpy(pos[start:start + chunk]).to(device)
        a = torch.from_numpy(alt[start:start + chunk]).to(device)
        out.append(model.score(ctx, p, mut_tensor(a, device), prot)
                   .cpu().numpy())
    return np.concatenate(out) if out else np.array([])


def safe_rho(pred, target):
    if len(pred) < 3 or np.std(pred) == 0 or np.std(target) == 0:
        return float("nan")
    rho = spearmanr(pred, target).correlation
    return float(rho) if np.isfinite(rho) else float("nan")


# --------------------------------------------------------------------- training

def run_one(train_items, test_items, proteins, device, use_structure,
            epochs=MAX_EPOCHS, log=print, seed=0, mutprop=False,
            env_readout=False, max_train=0):
    torch.manual_seed(seed)
    esm_dim = next(iter(proteins.values())).esm.shape[1]
    edge_dim = next(iter(proteins.values())).edge_attr.shape[1]
    model = VariantGAT(esm_dim, edge_dim, use_structure=use_structure,
                       mutprop=mutprop, env_readout=env_readout).to(device)
    step_size = MUTPROP_CHUNK if mutprop else CHUNK
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    loss_fn = nn.MSELoss()
    rng = np.random.default_rng(seed)

    # 10% of each training assay held out for early stopping
    chunks = []
    for dms_id, pos, alt, y in train_items:
        order = rng.permutation(len(pos))
        cut = max(1, int(0.9 * len(order)))
        tr, va = order[:cut], order[cut:]
        chunks.append({"id": dms_id,
                       "tr": (pos[tr], alt[tr], y[tr]),
                       "va": (pos[va], alt[va], y[va])})

    best_rho, best_state, stale = -np.inf, None, 0
    for epoch in range(epochs):
        model.train()
        total, seen = 0.0, 0
        for ci in rng.permutation(len(chunks)):
            entry = chunks[ci]
            prot = proteins[entry["id"]]
            pos, alt, y = entry["tr"]
            perm = rng.permutation(len(pos))
            if max_train:
                # Fresh subsample each epoch, so the model still sees the whole
                # assay over training -- it just sees less of it per pass.
                perm = perm[:max_train]
            for start in range(0, len(perm), step_size):
                sel = perm[start:start + step_size]
                if len(sel) < 4:
                    continue
                p = torch.from_numpy(pos[sel]).to(device)
                a = torch.from_numpy(alt[sel]).to(device)
                t = torch.from_numpy(y[sel]).to(device)
                pred = model.run_chunk(prot, p, mut_tensor(a, device))
                loss = loss_fn(pred, t)
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                total += loss.item() * len(sel)
                seen += len(sel)

        model.eval()
        vp, vt = [], []
        with torch.no_grad():
            for entry in chunks:
                pos, alt, y = entry["va"]
                if len(pos) < 3:
                    continue
                pred = predict(model, proteins[entry["id"]], pos, alt, device)
                # rank within assay, then pool, so assays stay comparable
                vp.append(np.argsort(np.argsort(pred)) / max(len(pred) - 1, 1))
                vt.append(np.argsort(np.argsort(y)) / max(len(y) - 1, 1))
        rho = safe_rho(np.concatenate(vp), np.concatenate(vt)) if vp else float("nan")
        rho = 0.0 if not np.isfinite(rho) else rho
        log(f"      epoch {epoch+1:>2}  loss={total/max(seen,1):.4f}  val_rho={rho:.3f}")

        if rho > best_rho + 1e-4:
            best_rho, stale = rho, 0
            best_state = {k: v.detach().cpu().clone()
                          for k, v in model.state_dict().items()}
        else:
            stale += 1
            if stale >= PATIENCE:
                log(f"      early stop (epoch {epoch+1})")
                break

    if best_state is not None:
        model.load_state_dict(best_state)

    model.eval()
    results = {}
    with torch.no_grad():
        for dms_id, pos, alt, y in test_items:
            if len(pos) < 10:
                continue
            results[dms_id] = safe_rho(
                predict(model, proteins[dms_id], pos, alt, device), y)
    return results


# ----------------------------------------------------------------------- driver

def main(argv):
    positional = [a for a in argv if not a.startswith("--")]
    flags = [a for a in argv if a.startswith("--")]
    if len(positional) < 6:
        sys.exit(__doc__)
    selected_path, fold_dir, emb_dir, graph_dir, groups_path, out_dir = positional[:6]

    use_structure = "--no-structure" not in flags
    structure_only = "--structure-only" in flags
    mutprop = "--mutprop" in flags
    env_readout = "--neighbor-readout" in flags
    max_train = 0
    ref_path = "data/proteingym_repo/reference_files/DMS_substitutions.csv"
    for f in flags:
        if f.startswith("--reference="):
            ref_path = f.split("=", 1)[1]
    smoke = "--smoke" in flags
    epochs = MAX_EPOCHS
    regimes = list(FOLD_COLUMNS) + ["logo"]
    for f in flags:
        if f.startswith("--epochs="):
            epochs = int(f.split("=", 1)[1])
        if f.startswith("--max-train="):
            max_train = int(f.split("=", 1)[1])
        if f.startswith("--regimes="):
            regimes = f.split("=", 1)[1].split(",")
    suffix = ""
    seed = 0
    for f in flags:
        if f.startswith("--tag="):
            suffix = "_" + f.split("=", 1)[1]
        if f.startswith("--seed="):
            seed = int(f.split("=", 1)[1])
    if seed != 0:
        suffix += f"_seed{seed}"

    os.makedirs(out_dir, exist_ok=True)
    selected = read_selected(selected_path)
    if smoke:
        selected, epochs = selected[:3], 2
    index = read_index(os.path.join(emb_dir, "index.tsv"))
    group_of = read_groups(groups_path)

    device = pick_device()
    feat_name = "onehot" if structure_only else "esm"
    struct_name = "graph" if use_structure else "noedge"
    if mutprop:
        struct_name += "_mutprop"
    if env_readout:
        struct_name += "_envattn"
    if max_train:
        struct_name += f"_cap{max_train}"
    tag = f"{feat_name}_{struct_name}" + suffix
    n_feat = 20 if structure_only else 1280
    step_size = MUTPROP_CHUNK if mutprop else CHUNK
    print(f"=== {tag} | device={device} | {len(selected)} assays | "
          f"features={feat_name}({n_feat}d) | edges={use_structure} | "
          f"mutprop={mutprop} | envattn={env_readout} | "
          f"chunk={step_size} | cap={max_train or 'none'} | "
          f"max_epochs={epochs} | seed={seed} ===", flush=True)

    wt_seqs = load_wt_sequences(ref_path) if structure_only else {}

    proteins, variants, depth_of = {}, {}, {}
    for dms_id, stem, category in selected:
        if structure_only:
            # Drop ESM entirely. Nodes carry only which amino acid they are,
            # so anything the model learns about a residue's environment has
            # to come through the graph.
            emb = onehot_sequence(wt_seqs[dms_id])
        else:
            emb = np.load(os.path.join(emb_dir, f"{index[dms_id]}.npy"))
        graph = np.load(os.path.join(graph_dir, f"{stem}.npz"))
        proteins[dms_id] = ProteinTensors(emb, graph, device, use_structure)
        variants[dms_id] = load_variants(os.path.join(fold_dir, dms_id + ".csv"),
                                         emb.shape[0])
        depth_of[dms_id] = category.strip().lower()
    print(f"loaded {len(proteins)} assays, "
          f"{sum(len(v[0]) for v in variants.values()):,} variants\n", flush=True)

    out_path = os.path.join(out_dir, f"results_{tag}.json")
    all_results = {}
    for regime in regimes:
        print(f"--- regime: {regime} ---", flush=True)
        started = time.time()
        per_assay = {}

        if regime in FOLD_COLUMNS:
            for fold_id in range(5):
                train_items, test_items = [], []
                for dms_id, (pos, alt, score, folds) in variants.items():
                    assign = folds[regime]
                    tr, te = assign != fold_id, assign == fold_id
                    if tr.sum() < 50 or te.sum() < 10:
                        continue
                    sd = score[tr].std() or 1.0
                    train_items.append((dms_id, pos[tr], alt[tr],
                                        (score[tr] - score[tr].mean()) / sd))
                    test_items.append((dms_id, pos[te], alt[te], score[te]))
                print(f"    fold {fold_id}: {len(train_items)} assays", flush=True)
                for k, v in run_one(train_items, test_items, proteins, device,
                                    use_structure, epochs, seed=seed,
                                    mutprop=mutprop,
                                    env_readout=env_readout,
                                    max_train=max_train).items():
                    per_assay.setdefault(k, []).append(v)
        else:
            for group in sorted(set(group_of[d] for d in variants)):
                train_items, test_items = [], []
                for dms_id, (pos, alt, score, _f) in variants.items():
                    if group_of[dms_id] == group:
                        test_items.append((dms_id, pos, alt, score))
                    else:
                        sd = score.std() or 1.0
                        train_items.append((dms_id, pos, alt,
                                            (score - score.mean()) / sd))
                if not test_items or not train_items:
                    continue
                print(f"    holdout {group[:46]}: {len(test_items)} assay(s)",
                      flush=True)
                for k, v in run_one(train_items, test_items, proteins, device,
                                    use_structure, epochs, seed=seed,
                                    mutprop=mutprop,
                                    env_readout=env_readout,
                                    max_train=max_train).items():
                    per_assay.setdefault(k, []).append(v)

        summary = {k: float(np.nanmean(v)) for k, v in per_assay.items()}
        finite = [v for v in summary.values() if np.isfinite(v)]
        mean_rho = float(np.mean(finite)) if finite else float("nan")
        by_depth = {}
        for depth in ("low", "medium", "high"):
            sel = [summary[k] for k in summary
                   if depth_of.get(k) == depth and np.isfinite(summary[k])]
            by_depth[depth] = float(np.mean(sel)) if sel else float("nan")

        all_results[regime] = {"per_assay": summary, "mean": mean_rho,
                               "by_depth": by_depth,
                               "minutes": (time.time() - started) / 60}
        print(f"    => mean rho {mean_rho:.3f}  (low {by_depth['low']:.3f} / "
              f"med {by_depth['medium']:.3f} / high {by_depth['high']:.3f})  "
              f"[{(time.time()-started)/60:.1f} min]\n", flush=True)

        with open(out_path, "w") as fh:          # checkpoint after each regime
            json.dump(all_results, fh, indent=2)

    print(f"Wrote {out_path}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
