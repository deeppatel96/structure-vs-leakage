#!/usr/bin/env python3
"""Render the Hold-out explorer panel as four slide figures.

Regenerates the panel from this repo's own pipeline data for the assay the
artifact uses (A0A247D711_LISMN_Stadelmann_2021: 87 residues, 1,653 measured
single substitutions, 372 contacts at 8 A), writes four standalone HTML pages
(one per split regime), screenshots each with headless Chrome, and crops all
four to one identical box so the slide build does not reflow between steps.

Usage:  python scripts/14_explorer_shots.py [out_dir]
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ASSAY = "A0A247D711_LISMN_Stadelmann_2021"
PROTEIN = "A0A247D711_LISMN"
AA = "ACDEFGHIKLMNPQRSTVWY"
TEST_FOLD = 0

FOLD_COL = {
    "random": "fold_random_5",
    "modulo": "fold_modulo_5",
    "contiguous": "fold_contiguous_5",
}
STATES = ["random", "modulo", "contiguous", "logo"]
LABEL = {
    "random": "Random",
    "modulo": "Modulo",
    "contiguous": "Contiguous",
    "logo": "Whole protein",
}
NOTE = {
    "random": "Every position appears in both halves. The model has seen this "
              "residue mutated to something else before being asked about it.",
    "modulo": "Positions are split, but every fifth residue is held out, so a "
              "trained-on neighbour is always close by in space.",
    "contiguous": "A contiguous stretch is held out, so most of the held-out "
                  "region sits away from anything trained on.",
    "logo": "The whole protein is held out. Nothing about it is in training.",
}

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    folds = pd.read_csv(os.path.join(
        root, "data/x_cv_folds_singles_substitutions",
        "cv_folds_singles_substitutions", ASSAY + ".csv"))
    g = np.load(os.path.join(root, "derived/graphs", PROTEIN + ".npz"),
                allow_pickle=True)
    return root, folds, g


def flatten(ca):
    """Project Ca coordinates to 2-D with SVD, as scripts/13_fig_slides.py does."""
    x = ca - ca.mean(axis=0)
    _, _, vt = np.linalg.svd(x, full_matrices=False)
    xy = x @ vt[:2].T
    lo, hi = xy.min(axis=0), xy.max(axis=0)
    return (xy - lo) / (hi - lo)


def neighbours(edge_index, n):
    nb = [set() for _ in range(n)]
    for a, b in edge_index.T:
        nb[int(a)].add(int(b))
        nb[int(b)].add(int(a))
    return nb


def build(folds, g):
    pos = folds["mutant"].str[1:-1].astype(int).to_numpy()          # 1-based
    alt = folds["mutant"].str[-1].to_numpy()
    score = folds["DMS_score"].to_numpy(float)
    n_res = int(g["ca"].shape[0])
    xy = flatten(g["ca"])
    nb = neighbours(g["edge_index"], n_res)

    out = {}
    for state in STATES:
        if state == "logo":
            held = np.ones(len(folds), bool)
        else:
            held = folds[FOLD_COL[state]].to_numpy() == TEST_FOLD

        test_pos = set(pos[held].tolist())
        train_pos = set(pos[~held].tolist())

        # same-position leakage: test variants whose residue is also trained on
        if held.sum():
            same = float(np.mean([p in train_pos for p in pos[held]]))
        else:
            same = 0.0
        # neighbour leakage: test residues with a trained-on residue within 8 A
        if test_pos:
            nbr = float(np.mean([
                any((j + 1) in train_pos for j in nb[p - 1])
                for p in sorted(test_pos) if p - 1 < n_res]))
        else:
            nbr = 0.0

        out[state] = {
            "held": held.tolist(),
            "same": same,
            "nbr": nbr,
            "test_res": sorted(test_pos),
        }

    return {
        "n_res": n_res,
        "pos": pos.tolist(),
        "alt": alt.tolist(),
        "score": score.tolist(),
        "xy": xy.round(4).tolist(),
        "edges": [[int(a), int(b)] for a, b in g["edge_index"].T if a < b],
        "states": out,
    }


# ---------------------------------------------------------------- rendering

CELL_W, CELL_H = 26, 22
PAD_L, PAD_T = 68, 32
GRID_W, GRID_H = None, None
FOLD_H = 232
PANEL_W = 2382   # = PAD_L + 87*CELL_W + 10 + panel padding

NEUTRAL = (236, 239, 243)
NEG = (158, 43, 31)
POS = (28, 114, 147)
INK = "#0F1B2D"
MUTED = "#55657A"


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def colour(v):
    if v != v:
        return "#ffffff"
    if v < 0:
        return "#%02x%02x%02x" % mix(NEUTRAL, NEG, min(1.0, -v / 4.0))
    return "#%02x%02x%02x" % mix(NEUTRAL, POS, min(1.0, v / 1.0))


def grid_svg(d, state):
    n = d["n_res"]
    held = d["states"][state]["held"]
    w = PAD_L + n * CELL_W + 10
    h = PAD_T + len(AA) * CELL_H + 22
    row = {a: i for i, a in enumerate(AA)}
    parts = ['<svg width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h)]

    # amino-acid row labels
    for a, i in row.items():
        parts.append(
            '<text x="%d" y="%.1f" font-size="20" fill="%s" text-anchor="end" '
            'font-family="IBM Plex Mono, Menlo, monospace">%s</text>'
            % (PAD_L - 9, PAD_T + i * CELL_H + CELL_H / 2 + 5, MUTED, a))

    # position ruler
    for p in range(10, n + 1, 10):
        parts.append(
            '<text x="%.1f" y="%d" font-size="18" fill="%s" text-anchor="middle" '
            'font-family="IBM Plex Mono, Menlo, monospace">%d</text>'
            % (PAD_L + (p - 0.5) * CELL_W, PAD_T - 12, MUTED, p))

    cells, marks = [], []
    for k in range(len(d["pos"])):
        a = d["alt"][k]
        if a not in row:
            continue
        x = PAD_L + (d["pos"][k] - 1) * CELL_W
        y = PAD_T + row[a] * CELL_H
        cells.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
                     % (x, y, CELL_W - 1, CELL_H - 1, colour(d["score"][k])))
        if held[k]:
            marks.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
                         'fill="none" stroke="%s" stroke-width="1.6"/>'
                         % (x - 0.5, y - 0.5, CELL_W, CELL_H, INK))
    parts += cells + marks
    parts.append('</svg>')
    return w, h, "".join(parts)


def fold_svg(d, state):
    test = set(d["states"][state]["test_res"])
    w, h = 1420, FOLD_H
    m = 24
    xy = [(m + p[0] * (w - 2 * m), h - m - p[1] * (h - 2 * m)) for p in d["xy"]]
    parts = ['<svg width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h)]
    for a, b in d["edges"]:
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                     'stroke="#c9d2dc" stroke-width="0.8"/>'
                     % (xy[a][0], xy[a][1], xy[b][0], xy[b][1]))
    for i, (x, y) in enumerate(xy):
        on = (i + 1) in test
        parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" '
                     'stroke="#ffffff" stroke-width="1"/>'
                     % (x, y, 4.6 if on else 3.4,
                        INK if on else "#9fb0c0"))
    parts.append('</svg>')
    return w, h, "".join(parts)


def page(d, state):
    gw, gh, grid = grid_svg(d, state)
    fw, fh, fold = fold_svg(d, state)
    s = d["states"][state]
    segs = "".join(
        '<button class="seg%s">%s</button>' % (
            " on" if k == state else "", LABEL[k]) for k in STATES)
    held_n = sum(s["held"])
    return """<!DOCTYPE html>
<html data-theme="light"><head><meta charset="utf-8">
<style>
 *{box-sizing:border-box;margin:0;padding:0}
 body{background:#fff;font-family:'IBM Plex Sans',-apple-system,'Helvetica Neue',sans-serif;
      color:#0F1B2D;-webkit-font-smoothing:antialiased}
 .panel{width:%(pw)dpx;background:#fff;border:1px solid #e3e6ea;border-radius:10px;
        padding:24px 26px 22px}
 .panel-head{display:flex;align-items:center;justify-content:space-between;
             padding-bottom:14px;border-bottom:1px solid #edf0f3;margin-bottom:16px}
 .panel-title{font-size:30px;font-weight:600;letter-spacing:-.01em}
 .segs{display:flex;gap:2px;background:#eef1f4;border-radius:7px;padding:3px}
 .seg{font:500 20px/1 'IBM Plex Sans',sans-serif;color:#55657A;background:none;
      border:0;border-radius:5px;padding:9px 18px}
 .seg.on{background:#fff;color:#2a78d6;box-shadow:0 1px 2px rgba(15,27,45,.14);font-weight:600}
 .lower{display:flex;gap:34px;margin-top:14px;align-items:flex-start}
 .sub{font:600 17px/1 'IBM Plex Sans',sans-serif;letter-spacing:.09em;
      text-transform:uppercase;color:#8a97a6;margin-bottom:8px}
 .subrow{display:flex;align-items:center;justify-content:space-between}
 .key{display:flex;align-items:center;gap:8px;font:500 17px/1 'IBM Plex Sans',sans-serif;
      letter-spacing:.06em;text-transform:uppercase;color:#8a97a6;margin-bottom:8px}
 .ramp{width:184px;height:12px;border-radius:2px;
       background:linear-gradient(90deg,#9e2b1f,#eceff3 50%%,#1c7293)}
 .readout{flex:1}
 .stat{margin-bottom:16px}
 .stat-k{font-size:20px;color:#2a78d6;font-weight:500}
 .stat-v{font:600 54px/1.05 'IBM Plex Sans',sans-serif;letter-spacing:-.02em}
 .stat-n{font-size:19px;color:#8a97a6;margin-top:3px}
 .caption{height:60px;font-size:20px;line-height:1.45;color:#55657A;
          margin-top:12px;padding-top:11px;border-top:1px solid #edf0f3}
</style></head><body>
<div class="panel">
  <div class="panel-head">
    <span class="panel-title">Hold-out explorer</span>
    <div class="segs">%(segs)s</div>
  </div>
  <div class="subrow">
    <div class="sub">measured substitutions &middot; held-out set outlined (%(held)s of 1,653)</div>
    <div class="key"><span>abolishes function</span><span class="ramp"></span><span>neutral</span></div>
  </div>
  %(grid)s
  <div class="lower">
    <div>
      <div class="sub">the fold, flattened &middot; held-out residues filled</div>
      %(fold)s
    </div>
    <div class="readout">
      <div class="stat"><div class="stat-k">Same-position leakage</div>
        <div class="stat-v">%(same)s</div>
        <div class="stat-n">test variant's residue is also in training</div></div>
      <div class="stat"><div class="stat-k">Neighbour leakage</div>
        <div class="stat-v">%(nbr)s</div>
        <div class="stat-n">a trained-on residue sits within 8 &Aring;</div></div>
    </div>
  </div>
  <p class="caption">%(note)s</p>
</div></body></html>""" % {
        "pw": PANEL_W, "segs": segs, "grid": grid, "fold": fold,
        "held": "{:,}".format(held_n),
        "same": "%.1f%%" % (100 * s["same"]),
        "nbr": "%.1f%%" % (100 * s["nbr"]),
        "note": NOTE[state],
    }


def main():
    root, folds, g = load()
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        root, "derived/figures_slides")
    tmp = "/private/tmp/claude-501/s/642689316059/scratchpad/explorer"
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    d = build(folds, g)
    print("assay %s | %d residues | %d variants | %d contacts"
          % (ASSAY, d["n_res"], len(d["pos"]), len(d["edges"])))
    for state in STATES:
        s = d["states"][state]
        print("  %-11s held %5d  same-position %6.1f%%  neighbour %6.1f%%"
              % (state, sum(s["held"]), 100 * s["same"], 100 * s["nbr"]))

    from PIL import Image
    sizes = set()
    for state in STATES:
        html = os.path.join(tmp, "explorer_%s.html" % state)
        shot = os.path.join(tmp, "shot_%s.png" % state)
        with open(html, "w") as f:
            f.write(page(d, state))
        subprocess.run([
            CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
            "--force-color-profile=srgb", "--default-background-color=00000000",
            "--window-size=%d,1400" % (PANEL_W + 40),
            "--screenshot=" + shot, "file://" + html],
            check=True, capture_output=True)
        im = Image.open(shot).convert("RGB")
        bbox = Image.eval(im, lambda p: 255 - p).getbbox()
        assert bbox[3] < 1390, "panel taller than the viewport; raise window height"
        im = im.crop(bbox)
        dest = os.path.join(out_dir, "fig_explorer_%s.png" % state)
        im.save(dest)
        sizes.add(im.size)
        print("  wrote %s  %dx%d" % (dest, im.size[0], im.size[1]))

    assert len(sizes) == 1, "states differ in size: %s" % sizes
    print("all four states identical at %dx%d" % sizes.pop())


if __name__ == "__main__":
    main()
