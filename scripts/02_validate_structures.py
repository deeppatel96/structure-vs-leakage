#!/usr/bin/env python3
"""
Validate that each selected assay's AlphaFold structure lines up with the
target sequence, and that every mutant record is self-consistent.

This has to pass before any graph is built. If the PDB residue numbering is
offset from the assay's target_seq, every edge in the graph attaches to the
wrong residue and the error is completely silent -- the model still trains, it
just learns noise.

Three checks per assay:
  1. Does the sequence read off the PDB match target_seq, and at what offset?
  2. Does the wild-type letter in each mutant string (e.g. the "A" in A25C)
     match target_seq at that position?
  3. Do all mutated positions fall inside the residues the structure covers?

Usage:
    python 02_validate_structures.py <selected_assays.txt> <reference_csv> \
                                     <structure_dir> <cv_fold_dir>
"""
import csv
import os
import sys
import warnings

from Bio.PDB import PDBParser
from Bio.PDB.PDBExceptions import PDBConstructionWarning

warnings.simplefilter("ignore", PDBConstructionWarning)
csv.field_size_limit(10_000_000)

THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
}


def read_selected(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            dms_id, stem, category = line.split("\t")
            out.append((dms_id, stem, category))
    return out


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["DMS_id"]: r for r in csv.DictReader(fh)}


def pdb_sequence(pdb_path):
    """Return {residue_number: one_letter} for the first chain of a PDB."""
    structure = PDBParser(QUIET=True).get_structure("s", pdb_path)
    model = next(iter(structure))
    chain = next(iter(model))
    seq = {}
    for residue in chain:
        if residue.id[0] != " ":        # skip hetero/water
            continue
        if "CA" not in residue:          # need an alpha carbon to be a graph node
            continue
        letter = THREE_TO_ONE.get(residue.get_resname().upper())
        if letter:
            seq[residue.id[1]] = letter
    return seq


def find_offset(target_seq, pdb_map, max_shift=50):
    """
    Find integer `off` such that pdb_map[i] == target_seq[i - 1 + off].
    Returns (offset, matches, compared) for the best shift found.
    """
    best = (None, -1, 0)
    for off in range(-max_shift, max_shift + 1):
        matches = compared = 0
        for resnum, letter in pdb_map.items():
            idx = resnum - 1 + off
            if 0 <= idx < len(target_seq):
                compared += 1
                if target_seq[idx] == letter:
                    matches += 1
        if compared and matches > best[1]:
            best = (off, matches, compared)
    return best


def check_mutants(fold_path, target_seq, covered):
    """Verify WT letters and report positions missing from the structure."""
    bad_wt = 0
    uncovered = set()
    positions = set()
    total = 0
    with open(fold_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for token in row["mutant"].split(":"):
                token = token.strip()
                if len(token) < 3:
                    continue
                wt, alt = token[0], token[-1]
                try:
                    pos = int(token[1:-1])
                except ValueError:
                    continue
                total += 1
                positions.add(pos)
                if not (1 <= pos <= len(target_seq)) or target_seq[pos - 1] != wt:
                    bad_wt += 1
                if pos not in covered:
                    uncovered.add(pos)
    return total, bad_wt, positions, uncovered


def main(selected_path, ref_path, struct_dir, fold_dir):
    selected = read_selected(selected_path)
    reference = load_reference(ref_path)

    header = (f"{'DMS_id':42} {'len':>5} {'pdb':>5} {'off':>4} "
              f"{'seq_id':>7} {'mutants':>8} {'badWT':>6} {'uncov':>6}  verdict")
    print(header)
    print("-" * len(header))

    problems = []
    for dms_id, stem, _category in selected:
        row = reference[dms_id]
        target_seq = row["target_seq"].strip().upper()
        pdb_path = os.path.join(struct_dir, stem + ".pdb")
        fold_path = os.path.join(fold_dir, dms_id + ".csv")

        if not os.path.exists(pdb_path):
            print(f"{dms_id[:42]:42} MISSING STRUCTURE {stem}")
            problems.append((dms_id, "missing structure"))
            continue

        pdb_map = pdb_sequence(pdb_path)
        offset, matches, compared = find_offset(target_seq, pdb_map)
        identity = matches / compared if compared else 0.0

        covered = {resnum - 1 + offset + 1 for resnum in pdb_map} if offset is not None else set()
        total, bad_wt, positions, uncovered = check_mutants(fold_path, target_seq, covered)

        flags = []
        if identity < 0.99:
            flags.append("LOW-IDENTITY")
        if bad_wt:
            flags.append("WT-MISMATCH")
        if uncovered:
            flags.append(f"{len(uncovered)}-POS-NOT-IN-PDB")
        verdict = "OK" if not flags else " ".join(flags)
        if flags:
            problems.append((dms_id, verdict))

        print(f"{dms_id[:42]:42} {len(target_seq):>5} {len(pdb_map):>5} "
              f"{offset if offset is not None else 0:>4} {identity:>7.3f} "
              f"{total:>8} {bad_wt:>6} {len(uncovered):>6}  {verdict}")

    print()
    if problems:
        print(f"{len(problems)} assay(s) need attention:")
        for dms_id, verdict in problems:
            print(f"  {dms_id}: {verdict}")
    else:
        print("All selected assays validated cleanly.")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
