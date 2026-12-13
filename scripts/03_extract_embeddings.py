#!/usr/bin/env python3
"""
Extract per-residue ESM-2 embeddings for the wild-type sequence of each
selected assay.

Strategy (the "WT-once" design): embed each wild-type sequence a single time
and keep the full L x 1280 per-residue matrix. A variant is then represented
by reusing that matrix and marking the mutated node -- it is NOT re-embedded.
Embedding all ~39k mutated sequences instead would cost ~39k forward passes
for information the graph already encodes, and would not scale to the full
217-assay benchmark.

Model note: this uses ESM-2 650M rather than the ESM-1b named in the proposal.
Both are 1280-dimensional so the swap is a one-line change, but ESM-2 is the
stronger model and, importantly, is the same encoder PreMode uses -- which
makes the comparison against PreMode a test of the graph architecture rather
than of the language model underneath it.

Usage:
    python 03_extract_embeddings.py <selected_assays.txt> <reference_csv> <out_dir>
"""
import csv
import hashlib
import os
import sys
import time

import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel

csv.field_size_limit(10_000_000)

MODEL_NAME = "facebook/esm2_t33_650M_UR50D"


def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                dms_id, stem, category = line.split("\t")
                out.append((dms_id, stem, category))
    return out


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["DMS_id"]: r for r in csv.DictReader(fh)}


def pick_device():
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def main(selected_path, ref_path, out_dir):
    selected = read_selected(selected_path)
    reference = load_reference(ref_path)
    os.makedirs(out_dir, exist_ok=True)

    # Several assays share a protein (e.g. the two RASK_HUMAN assays), so
    # embed unique sequences only and let assays point at the shared result.
    seq_to_assays = {}
    for dms_id, _stem, _cat in selected:
        seq = reference[dms_id]["target_seq"].strip().upper()
        seq_to_assays.setdefault(seq, []).append(dms_id)

    print(f"{len(selected)} assays -> {len(seq_to_assays)} unique sequences")

    device = pick_device()
    print(f"Device: {device}")
    print(f"Loading {MODEL_NAME} (first run downloads ~2.5GB) ...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModel.from_pretrained(MODEL_NAME).to(device).eval()
    print("Model ready.\n")

    index_rows = []
    for i, (seq, dms_ids) in enumerate(seq_to_assays.items(), 1):
        key = hashlib.sha1(seq.encode()).hexdigest()[:12]
        out_path = os.path.join(out_dir, f"{key}.npy")

        if os.path.exists(out_path):
            emb = np.load(out_path)
            status = "cached"
            elapsed = 0.0
        else:
            start = time.time()
            batch = tokenizer(seq, return_tensors="pt", add_special_tokens=True)
            batch = {k: v.to(device) for k, v in batch.items()}
            with torch.no_grad():
                out = model(**batch)
            # Strip the BOS and EOS tokens so row j corresponds to residue j+1.
            hidden = out.last_hidden_state[0, 1:-1, :]
            emb = hidden.float().cpu().numpy()
            elapsed = time.time() - start
            np.save(out_path, emb)
            status = "computed"

        assert emb.shape[0] == len(seq), (
            f"embedding rows {emb.shape[0]} != sequence length {len(seq)}"
        )

        print(f"[{i}/{len(seq_to_assays)}] {key}  len={len(seq):>4}  "
              f"shape={emb.shape}  {status} {elapsed:5.1f}s  "
              f"<- {', '.join(d[:28] for d in dms_ids)}")

        for dms_id in dms_ids:
            index_rows.append((dms_id, key, len(seq)))

    index_path = os.path.join(out_dir, "index.tsv")
    with open(index_path, "w", encoding="utf-8") as fh:
        fh.write("DMS_id\tembedding_key\tseq_len\n")
        for dms_id, key, length in index_rows:
            fh.write(f"{dms_id}\t{key}\t{length}\n")

    total_mb = sum(
        os.path.getsize(os.path.join(out_dir, f))
        for f in os.listdir(out_dir) if f.endswith(".npy")
    ) / 1e6
    print(f"\nWrote {len(index_rows)} index entries to {index_path}")
    print(f"Embedding store: {total_mb:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
