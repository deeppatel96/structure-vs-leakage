#!/usr/bin/env python3
"""
Build a residue-level spatial graph for each selected protein.

Nodes are residues. Edges connect residue pairs whose alpha carbons fall
within a distance cutoff (8 A by default, as proposed).

Edge features go beyond a bare binary contact, which is what the peer review
asked for. Each edge carries:
  - the Ca-Ca distance expanded over 16 Gaussian radial basis functions, so
    the network sees a smooth notion of "how close" rather than a hard yes/no
  - the signed sequence separation j - i, squashed, which lets the model tell
    a local backbone neighbour apart from a long-range tertiary contact that
    happens to sit at the same distance
  - a unit vector from i to j in the local frame, which carries orientation

Geometry only is taken from the structure; residue identity comes from the
assay's target_seq via the ESM embeddings, so a structure whose side chain
differs at one position (e.g. the P53 Pro72Arg polymorphism) does not corrupt
the node features.

Usage:
    python 04_build_graphs.py <selected_assays.txt> <reference_csv> \
                              <structure_dir> <out_dir> [cutoff_angstrom]
"""
import csv
import os
import sys
import warnings

import numpy as np
from Bio.PDB import PDBParser
from Bio.PDB.PDBExceptions import PDBConstructionWarning

warnings.simplefilter("ignore", PDBConstructionWarning)
csv.field_size_limit(10_000_000)

N_RBF = 16
RBF_MIN, RBF_MAX = 2.0, 8.0


def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                out.append(tuple(line.split("\t")))
    return out


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["DMS_id"]: r for r in csv.DictReader(fh)}


def backbone_coords(pdb_path, n_residues):
    """Return (ca, cb) coordinate arrays indexed 0..n_residues-1."""
    structure = PDBParser(QUIET=True).get_structure("s", pdb_path)
    chain = next(iter(next(iter(structure))))
    ca = np.full((n_residues, 3), np.nan, dtype=np.float32)
    cb = np.full((n_residues, 3), np.nan, dtype=np.float32)
    for residue in chain:
        if residue.id[0] != " " or "CA" not in residue:
            continue
        idx = residue.id[1] - 1
        if not (0 <= idx < n_residues):
            continue
        ca[idx] = residue["CA"].get_coord()
        # Glycine has no CB; fall back to CA so the vector is defined.
        cb[idx] = residue["CB"].get_coord() if "CB" in residue else residue["CA"].get_coord()
    return ca, cb


def rbf_expand(distances, n_rbf=N_RBF, lo=RBF_MIN, hi=RBF_MAX):
    centers = np.linspace(lo, hi, n_rbf, dtype=np.float32)
    width = (hi - lo) / n_rbf
    return np.exp(-((distances[:, None] - centers[None, :]) / width) ** 2).astype(np.float32)


def build_graph(ca, cb, cutoff):
    n = ca.shape[0]
    valid = ~np.isnan(ca).any(axis=1)
    diff = ca[:, None, :] - ca[None, :, :]
    dist = np.sqrt((diff ** 2).sum(-1))

    mask = (dist < cutoff)
    np.fill_diagonal(mask, False)
    mask &= valid[:, None] & valid[None, :]

    src, dst = np.nonzero(mask)
    edge_dist = dist[src, dst].astype(np.float32)

    # Orientation: unit vector from residue i's CB toward residue j's CB.
    vec = cb[dst] - cb[src]
    norm = np.linalg.norm(vec, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    unit = (vec / norm).astype(np.float32)

    # Sequence separation, squashed so distant-in-sequence pairs saturate.
    sep = (dst - src).astype(np.float32)
    sep_feat = np.stack([
        np.tanh(sep / 8.0),
        np.tanh(np.abs(sep) / 32.0),
    ], axis=1).astype(np.float32)

    edge_attr = np.concatenate(
        [rbf_expand(edge_dist), sep_feat, unit], axis=1
    ).astype(np.float32)

    edge_index = np.stack([src, dst]).astype(np.int64)
    degrees = mask.sum(axis=1)
    return edge_index, edge_attr, degrees, valid


def main(selected_path, ref_path, struct_dir, out_dir, cutoff="8.0"):
    cutoff = float(cutoff)
    selected = read_selected(selected_path)
    reference = load_reference(ref_path)
    os.makedirs(out_dir, exist_ok=True)

    print(f"Cutoff: {cutoff} A (Ca-Ca)   RBF bins: {N_RBF}")
    header = (f"{'protein':22} {'N':>5} {'edges':>8} {'deg_mean':>9} "
              f"{'deg_min':>8} {'deg_max':>8} {'edge_dim':>9}")
    print(header)
    print("-" * len(header))

    seen = {}
    for dms_id, stem, _category in selected:
        if stem in seen:
            continue
        row = reference[dms_id]
        n_res = len(row["target_seq"].strip())
        pdb_path = os.path.join(struct_dir, stem + ".pdb")

        ca, cb = backbone_coords(pdb_path, n_res)
        edge_index, edge_attr, degrees, valid = build_graph(ca, cb, cutoff)

        out_path = os.path.join(out_dir, f"{stem}.npz")
        np.savez_compressed(
            out_path,
            ca=ca, edge_index=edge_index, edge_attr=edge_attr,
            degrees=degrees.astype(np.int32), valid=valid,
            cutoff=np.float32(cutoff),
        )
        seen[stem] = (n_res, edge_index.shape[1], float(degrees.mean()))

        print(f"{stem[:22]:22} {n_res:>5} {edge_index.shape[1]:>8} "
              f"{degrees.mean():>9.2f} {degrees.min():>8} {degrees.max():>8} "
              f"{edge_attr.shape[1]:>9}")

    mean_deg = np.mean([v[2] for v in seen.values()])
    print(f"\n{len(seen)} graphs written to {out_dir}")
    print(f"Mean degree across proteins: {mean_deg:.2f} "
          f"(for reference, SSEmb uses k=20 nearest neighbours and PreMode a kNN graph)")


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(*sys.argv[1:6])
