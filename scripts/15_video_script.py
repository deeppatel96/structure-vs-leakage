"""
Regenerates video/video_script.md from the deck's own presenter notes.

The deck is the source of truth for narration: edit the notes in
video/build_deck.js, rebuild the .pptx, then run this. Counting spoken words
from the JavaScript source instead gives the wrong answer -- it misses the
notes-page number field and the bracketed stage directions.

    node video/build_deck.js
    python3 scripts/15_video_script.py        # run from the repo root

SLIDES and STEPS below must match build_deck.js's logical() calls.
"""
import re, zipfile
from xml.etree import ElementTree as ET

z = zipfile.ZipFile("video/structure_vs_leakage_video.pptx")
ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
names = sorted([n for n in z.namelist() if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)],
               key=lambda n: int(re.search(r"(\d+)", n.split("/")[-1]).group(1)))
notes = []
for n in names:
    paras = []
    for pEl in ET.fromstring(z.read(n)).iter(ns + "p"):
        t = "".join(e.text or "" for e in pEl.iter(ns + "t")).strip()
        if t and not re.fullmatch(r"\d+(\s*/\s*\d+)?", t):
            paras.append(t)
    notes.append("\n\n".join(paras))

# The cover is physical slide 1 and belongs to no logical slide; everything
# after it is a build of one of the five.
COVER = "Structure vs. leakage in variant effect prediction"

SLIDES = [
    (1, "Most missense variants have never been measured", 2),
    (2, "Random splits grade on variants already seen", 4),
    (3, "The same network, with and without the contact graph", 3),
    (4, "What structure is worth, and where it stops", 4),
]
STEPS = {
    1: ["the uncertainty gap", "what DMS measures, the data, and the assay types"],
    2: ["Random", "Modulo", "Contiguous", "Whole protein"],
    3: ["sequence into ESM-2", "structure, the contact graph and the network",
        "the ablation cut"],
    4: ["random", "modulo", "contiguous, and the leaderboard line",
        "across whole proteins, and the close"],
}
NLOGICAL = len(SLIDES)
assert sum(n for _, _, n in SLIDES) + 1 == len(notes), (
    "SLIDES is out of step with the deck: %d build slides declared + cover, "
    "%d in the .pptx" % (sum(n for _, _, n in SLIDES), len(notes)))
spoken = sum(len(re.sub(r"\[[^\]]*\]", "", n).split()) for n in notes)

o = []
o.append("# Video script — *Structure vs. leakage in variant effect prediction*\n")
o.append("Deep Patel · CS4762 Machine Learning for Functional Genomics\n")
# 110 wpm is measured, not assumed: the first rehearsal reached slide 3 --
# 328 words at the time -- at exactly 3:00. 125 is the stretch target if the
# delivery tightens; do not budget against it.
o.append("**%d logical slides · %d physical build slides · %d spoken words "
         "(~%d:%02d at the measured 110 wpm, ~%d:%02d at 125).** The budget is "
         "1 + 2N minutes for N = 1 student, so 3:00.\n" % ((NLOGICAL, len(notes), spoken)
         + divmod(round(spoken / 110 * 60), 60)
         + divmod(round(spoken / 125 * 60), 60)))
o.append("Each physical slide adds one element and carries only its own line in "
         "the presenter notes, so what you read while recording is the words for "
         "what is on screen. Advance with the right arrow; every advance is a "
         "build, never a new topic.\n")
o.append("This file is generated from the deck's own notes. Edit narration in "
         "`video/build_deck.js`, rebuild, then regenerate — don't edit here.\n")
o.append("---\n")
o.append("## Cover — *%s*\n" % COVER)
o.append(notes[0] + "\n")
k = 1
for num, title, nsteps in SLIDES:
    o.append("## Slide %d of %d — %s\n" % (num, NLOGICAL, title))
    for i in range(nsteps):
        o.append("### Build %d/%d — *%s*\n" % (i + 1, nsteps, STEPS[num][i]))
        o.append(notes[k] + "\n")
        k += 1
o.append("---\n")
o.append("""## Delivery notes

- **Introduce yourself in the first four words.** The handout asks for it
  explicitly, and it is already the opening of the cover slide. Hold the cover
  for the one sentence only — it is the one slide with nothing to look at.
- **Slide 2 is the argument.** Four clicks through the hold-out explorer, every
  one on a real assay. Don't rush builds 1 and 2 — the modulo step
  (same-residue leakage 0%, 8 Å leakage 100%) is the most important beat in the
  talk.
- **Say "modulo" specifically** when you say spatial leakage is total. Under
  contiguous it is 59%, not ~100%.
- **The leakage numbers on screen in slide 2 are one assay**, recomputed from
  that protein's real folds, so they will not match the 95-assay means in the
  report. Say "on this assay" at least once. The only 95-assay claim on the
  slide is the controlled test in the amber pill.
- **Point at the ablation slash** on slide 3's last build — the clay stroke
  cutting the structure arrow is the whole experiment in one mark.
- Slow down on slide 4 build 3; the one-hot result is the part an audience
  remembers.
- **Slide 4 build 4 is the one real topic change in the talk** — the per-assay
  strips give way to the leave-one-group-out bars. Nothing on screen announces
  it, so mark the turn out loud: that is the move from interpolation to
  transfer, and it is the last idea in the talk. Pause before "But hold out a
  whole protein family."

## If you run long

Cut, in this order:

1. Slide 2 build 3 (contiguous) — the figure still changes on screen.
2. Slide 4 build 3, the leaderboard sentence — the footer line carries it.
3. Slide 4 build 4, the single-seed caveat — but only if you must; it is the
   honest hedge on the closing number.

Everything else is already cut. The script ran 505 words at the first
rehearsal, which came in at 3:00 through slide 3 alone; it now runs about 330,
and the measured delivery rate it is budgeted against is ~110 wpm, not 160.

## If you run short

Add on slide 4 build 3: *"Rank correlation between the random and contiguous
leaderboards is 0.10 — fifty-four places of movement across thirteen methods."*
Or restore the twelve-assay caveat on build 4: *"Twelve assays, and every
interval too wide to say why it shrinks."*

## Where each claim comes from

| Claim | Source |
|---|---|
| BRCA1 89.4% VUS (1,759 / 1,967); BRCA2 94.4% | published ClinVar analysis, cited on slide 1 |
| 217 → 201 → 95 assays | funnel in `scripts/01_select_assays.py` |
| 547,826 single variants · 76 proteins · median 4,960 | `DMS_substitutions.csv` over the 95 selected |
| explorer: 87 residues, 1,653 variants, 372 contacts | `derived/graphs/A0A247D711_LISMN.npz` + the CV-fold CSV |
| one-assay leakage 100/100, 0/100, 0/61.1, 0/0 | recomputed by `scripts/14_explorer_shots.py` |
| 95-assay leakage 99.8% / 0% / 100% / 59% | `derived/logs/A5_leakage_full.log` |
| neighbour leakage 70% once backbone contacts go | `scripts/17_leakage_seqsep.py`, k = 4 |
| same-position control +0.184, 94/95 assays | `scripts/18_sameposition_control.py` |
| Δ +0.003 / +0.022 / +0.026, win rates, paired CIs | `derived/results/results_esm_{graph,noedge}_fullCV.json` |
| one-hot 0.602 (7th of 13) → 0.019 | `derived/figures/leaderboard.csv`, `balanced_mean` |
| LOGO at 95 assays +0.007, cluster CI [−0.002, +0.016] | `scripts/16_logo_power.py` over `results_esm_{graph,noedge}_full.json` |
| within-assay shift is ~10x run-to-run noise (3 seeds, 95 assays, modulo) | `scripts/16_logo_power.py`, section 5 |
| 100x cheaper = this design vs my own per-variant prototype | `report/report.tex` S2.2, 9 s/step measurement |
| within-assay minus LOGO +0.019, p = 2e-4 | `scripts/16_logo_power.py`, paired difference of differences |
| 12-assay arms +0.002 / −0.018 / −0.009 and their CIs | `scripts/16_logo_power.py` over `derived/results/*_subset*.json` |
| per-assay gain vs leakage, r = +0.06 (p = 0.54) | `scripts/16_logo_power.py` |

## Rebuild

```sh
python scripts/14_explorer_shots.py                                  # 4 explorer PNGs
python scripts/13_fig_slides.py derived/graphs derived/figures_slides # the rest
node video/build_deck.js                                             # the deck
```
""")
open("video/video_script.md", "w").write("\n".join(o))
print("wrote video/video_script.md — %d spoken words, %d build slides" % (spoken, len(notes)))
