/*
 * Builds video/structure_vs_leakage_video.pptx -- the 4-slide deck for the
 * 3-minute project video. Narration lives in each slide's presenter notes.
 *
 *   npm install pptxgenjs
 *   python scripts/13_fig_slides.py derived/graphs derived/figures_slides
 *   node video/build_deck.js
 *
 * APPLY_THEME is an optional helper (from Claude Code's pptx skill) that writes
 * the theme colours into the generated file. Without it the deck still builds;
 * scheme colours just fall back to Office defaults. Every colour used here is a
 * literal hex, so the visible result is the same either way.
 */
const path = require("path");
const pptxgen = require("pptxgenjs");

let applyTheme = async () => {};
if (process.env.APPLY_THEME) {
  ({ applyTheme } = require(process.env.APPLY_THEME));
}

const PROJ = path.resolve(__dirname, "..");
const FIG = PROJ + "/derived/figures_slides";

const THEME = {
  name: "StructureVsLeakage",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0F1B2D", lt1: "FFFFFF", dk2: "3C4A5C", lt2: "F2F5F8",
    accent1: "1C7293", accent2: "7FB2C6", accent3: "E8A33D",
    accent4: "C6553B", accent5: "55657A", accent6: "DCE4EC",
    hlink: "1C7293", folHlink: "55657A",
  },
};

const NAVY = "0F1B2D", TEAL = "1C7293", AMBER = "E8A33D", CLAY = "C6553B",
      MUTED = "55657A", PALE = "DCE4EC", PAPER = "F2F5F8", INK = "3C4A5C";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";       // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Deep Patel";
pres.title = "Structure vs. leakage in variant effect prediction";

const FOOT = "Deep Patel  ·  CS4762 Machine Learning for Functional Genomics";

pres.defineSlideMaster({
  title: "PLAIN",
  background: { color: "FFFFFF" },
  objects: [
    { text: { text: FOOT, options: { x: 0.55, y: 6.98, w: 9.0, h: 0.28, fontSize: 9, color: "8A97A6", isTextBox: true, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.42, w: 12.25, h: 0.95, fontSize: 31, bold: true, color: NAVY, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.65, y: 6.98, fontSize: 9, color: "8A97A6" },
});

/* a small amber pill marking what is new in this project, used on every slide */
function contribution(slide, text, y) {
  slide.addShape(pres.ShapeType.roundRect, {
    x: 0.55, y: y, w: 0.72, h: 0.26, fill: { color: AMBER }, line: { color: AMBER },
    rectRadius: 0.13, objectName: "new-pill",
  });
  slide.addText("NEW", {
    x: 0.55, y: y, w: 0.72, h: 0.26, fontSize: 9, bold: true, color: "FFFFFF",
    align: "center", valign: "middle", isTextBox: true, margin: 0, charSpacing: 1,
    objectName: "new-pill-text",
  });
  slide.addText(text, {
    x: 1.38, y: y, w: 8.6, h: 0.26, fontSize: 11.5, color: INK,
    valign: "middle", isTextBox: true, margin: 0, objectName: "new-pill-label",
  });
}

pres.addSection({ title: "Problem" });
pres.addSection({ title: "Method" });
pres.addSection({ title: "Results" });

/* ================= Slide 1 : problem + data ================= */
const s1 = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Problem" });
s1.addText("Random splits grade a model on variants it has already seen", { placeholder: "title" });
s1.addImage({ path: FIG + "/fig_slide_split.png", x: 1.25, y: 1.45, w: 10.85, h: 4.67, objectName: "split-figure" });
contribution(s1, "Leakage measured on all 95 assays — same-residue and 8 Å spatial neighbours", 6.35);
s1.addText("95 ProteinGym deep mutational scanning (DMS) assays  ·  548k variants  ·  76 proteins", {
  x: 6.3, y: 6.35, w: 6.5, h: 0.26, fontSize: 10.5, color: MUTED, align: "right",
  valign: "middle", isTextBox: true, margin: 0, objectName: "data-line",
});
s1.addNotes(
  "Hi, I'm Deep Patel. I asked whether 3D protein structure improves variant effect prediction \u2014 and found you can't answer that until you fix how these models are graded.\n\nA deep mutational scanning assay \u2014 DMS \u2014 measures about nineteen substitutions at every residue. Columns are residues, rows are substitutions, shaded cells are held out.\n\nUnder a random split, almost every held-out variant has a sibling at the same residue in training: 99.8% across all 95 assays. Hold out a contiguous stretch instead and that drops to zero. Same data, same model \u2014 Spearman correlation falls from 0.64 to 0.35.\n\n[~42 s. Advance on 'from 0.64 to 0.35']"
);

/* ================= Slide 2 : architecture ================= */
const s2 = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Method" });
s2.addText("The same network, with and without the contact graph", { placeholder: "title" });

function box(slide, o) {
  slide.addShape(pres.ShapeType.roundRect, {
    x: o.x, y: o.y, w: o.w, h: o.h, rectRadius: 0.07,
    fill: { color: o.fill || PAPER }, line: { color: o.border || PALE, width: 1.25 },
    objectName: o.name + "-box",
  });
  slide.addText(o.title, {
    x: o.x, y: o.sub ? o.y + 0.1 : o.y, w: o.w, h: o.sub ? o.h - 0.42 : o.h,
    fontSize: o.size || 13.5, bold: true, color: o.ink || NAVY, align: "center",
    valign: "middle", isTextBox: true, margin: 0, objectName: o.name + "-title",
  });
  if (o.sub) {
    slide.addText(o.sub, {
      x: o.x + 0.08, y: o.y + o.h - 0.5, w: o.w - 0.16, h: 0.4, fontSize: 9.5,
      color: MUTED, align: "center", valign: "top", isTextBox: true, margin: 0,
      lineSpacingMultiple: 1.05, objectName: o.name + "-sub",
    });
  }
}
function arrow(slide, x1, y1, x2, y2, name, color) {
  slide.addShape(pres.ShapeType.line, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color: color || "A9B6C4", width: 1.75, endArrowType: "triangle" },
    objectName: name,
  });
}

box(s2, { name: "in-seq", x: 0.55, y: 1.92, w: 1.95, h: 0.7, title: "Protein\nsequence", size: 12.5 });
box(s2, { name: "in-str", x: 0.55, y: 4.34, w: 1.95, h: 0.7, title: "AlphaFold\nstructure", size: 12.5 });

box(s2, { name: "esm", x: 2.95, y: 1.70, w: 2.5, h: 1.15, title: "ESM-2 650M",
          sub: "protein language model,\nfrozen" });
s2.addText("L × 1280 per-residue embedding", {
  x: 2.95, y: 2.90, w: 2.5, h: 0.26, fontSize: 9.5, color: TEAL, align: "center",
  isTextBox: true, margin: 0, objectName: "esm-out",
});

s2.addImage({ path: FIG + "/fig_slide_graph.png", x: 3.17, y: 3.54, w: 2.05, h: 2.05, objectName: "contact-graph" });
s2.addText("8 Å Cα contact graph", {
  x: 2.95, y: 5.56, w: 2.5, h: 0.26, fontSize: 11, bold: true, color: NAVY,
  align: "center", isTextBox: true, margin: 0, objectName: "graph-cap",
});
s2.addText("one node per residue; an edge\nwhere two residues touch in 3D", {
  x: 2.85, y: 5.82, w: 2.7, h: 0.44, fontSize: 9.5, color: MUTED, align: "center",
  isTextBox: true, margin: 0, lineSpacingMultiple: 1.05, objectName: "graph-sub",
});

box(s2, { name: "gat", x: 6.15, y: 2.97, w: 2.4, h: 1.25, title: "3 × GATv2",
          sub: "graph attention layers", fill: "E7F0F4", border: "9EC3D2" });
s2.addText("661,505 trainable parameters", {
  x: 6.05, y: 4.29, w: 2.6, h: 0.26, fontSize: 9.5, color: MUTED, align: "center",
  isTextBox: true, margin: 0, objectName: "gat-params",
});

box(s2, { name: "head", x: 9.1, y: 3.07, w: 1.85, h: 1.05, title: "MLP head",
          sub: "multi-layer perceptron" });
box(s2, { name: "out", x: 11.5, y: 3.07, w: 1.3, h: 1.05, title: "predicted\nfitness",
          size: 12.5, fill: "FFFFFF", border: TEAL, ink: TEAL });

s2.addShape(pres.ShapeType.roundRect, {
  x: 9.05, y: 1.46, w: 3.78, h: 1.46, fill: { color: PAPER },
  line: { color: PALE, width: 1.25 }, rectRadius: 0.07, objectName: "differs-card",
});
s2.addText("How this differs from the closest published models", {
  x: 9.27, y: 1.56, w: 3.4, h: 0.3, fontSize: 10.5, bold: true, color: NAVY,
  isTextBox: true, margin: 0, valign: "middle", objectName: "differs-head",
});
s2.addText(
  [
    { text: "PreMode propagates the mutation through the graph; I score after — ~100× cheaper", options: { bullet: { indent: 10 }, breakLine: true } },
    { text: "PreMode splits randomly within one gene; I hold out positions and whole homology groups", options: { bullet: { indent: 10 }, breakLine: true } },
    { text: "SSEmb is zero-shot over an MSA; this is supervised, MSA-free and single-sequence", options: { bullet: { indent: 10 } } },
  ],
  { x: 9.27, y: 1.88, w: 3.4, h: 0.96, fontSize: 9, color: INK, isTextBox: true,
    margin: 0, valign: "top", lineSpacingMultiple: 1.0, paraSpaceAfter: 3,
    objectName: "differs-list" }
);

arrow(s2, 2.5, 2.27, 2.95, 2.27, "a-seq-esm");
arrow(s2, 2.5, 4.69, 3.17, 4.62, "a-str-graph");
arrow(s2, 5.45, 2.52, 6.15, 3.32, "a-esm-gat");
arrow(s2, 5.25, 4.52, 6.15, 3.92, "a-graph-gat");
arrow(s2, 8.55, 3.59, 9.1, 3.59, "a-gat-head");
arrow(s2, 10.95, 3.59, 11.5, 3.59, "a-head-out");

/* the ablation: cut the edges, change nothing else */
s2.addShape(pres.ShapeType.line, {
  x: 5.70, y: 3.92, w: 0.0, h: 0.62,
  line: { color: CLAY, width: 2.5, dashType: "dash" }, objectName: "ablation-cut",
});
s2.addText("ablation:\nedges off", {
  x: 5.48, y: 4.60, w: 1.3, h: 0.46, fontSize: 9.5, bold: true, color: CLAY,
  align: "center", isTextBox: true, margin: 0, lineSpacingMultiple: 1.05,
  objectName: "ablation-label",
});

contribution(s2, "A matched pair: the contact edges are the only difference between the two arms", 6.5);
s2.addNotes(
  "The design is deliberately minimal \u2014 what I'm testing is the evaluation, not the architecture.\n\nESM-2 is a protein language model trained on millions of unlabelled sequences. Its per-residue embedding already encodes which amino acids evolution tolerates at each position \u2014 it does an alignment's job without needing one. I freeze it and embed each protein once, shared across all its variants, so 548,000 forward passes become 76.\n\nThe graph is where structure enters. Nodes are residues; an edge joins any two whose alpha carbons sit within 8 angstroms. Each edge carries the distance and the sequence separation, so a backbone neighbour and a long-range contact at equal distance look different. The GATv2 layers attend over those edges, so each residue learns which of its contacts matter instead of averaging them. The head scores a variant from three things: the context at its residue, a summary of the whole protein, and the substitution itself.\n\nOn the right, how this differs from the two closest published models. Then I delete the edges and change nothing else \u2014 that gap is what structure is worth.\n\n[~75 s, the long slide. Point at the red dashed line on 'delete the edges']"
);

/* ================= Slide 3 : leakage result ================= */
const s3 = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Results" });
s3.addText("Most of the headline score is leakage, not skill", { placeholder: "title" });
s3.addImage({ path: FIG + "/fig_slide_regimes.png", x: 0.62, y: 1.45, w: 12.1, h: 4.70, objectName: "regimes-figure" });
contribution(s3, "The rightmost split is mine: leave-one-out over 65 homology groups, not part of ProteinGym", 6.45);
s3.addNotes(
  "Here is that pair, scored four ways, with less position leakage as you move right.\n\nA random split looks excellent \u2014 0.66. Contiguous splits give 0.43.\n\nThe last group is a split I built myself, because ProteinGym has none: I grouped the 76 proteins into 65 homology groups by Smith\u2013Waterman alignment and held out a whole group, so the model meets a protein it has never seen. There it gets 0.41.\n\nAbout a third of the random-split score isn't skill.\n\n[~33 s. If running short, add: that 0.66 would sit in the top quarter of the published ProteinGym leaderboard]"
);

/* ================= Slide 4 : the finding ================= */
const s4 = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Results" });
s4.addText("Structure only pays once the leak is closed", { placeholder: "title" });
s4.addImage({ path: FIG + "/fig_slide_delta.png", x: 0.5, y: 1.55, w: 7.35, h: 4.37, objectName: "delta-figure" });
s4.addShape(pres.ShapeType.roundRect, { x: 8.5, y: 1.72, w: 4.3, h: 1.62, fill: { color: PAPER }, line: { color: PALE, width: 1.25 }, rectRadius: 0.08, objectName: "take-1-card" });
s4.addText("Same graph. Same model. Same 95 assays.", { x: 8.78, y: 1.90, w: 3.75, h: 0.52, fontSize: 15, bold: true, color: NAVY, isTextBox: true, margin: 0, valign: "middle", lineSpacingMultiple: 1.05, objectName: "take-1-head" });
s4.addText("Only the chance to ignore the fold changed. Where the model can memorise a position's average effect, it never consults the structure.", { x: 8.78, y: 2.46, w: 3.75, h: 0.82, fontSize: 11.5, color: INK, isTextBox: true, margin: 0, valign: "top", lineSpacingMultiple: 1.12, objectName: "take-1-body" });

s4.addShape(pres.ShapeType.roundRect, { x: 8.5, y: 3.62, w: 4.3, h: 2.05, fill: { color: "FDF4E4" }, line: { color: "F0D4A3", width: 1.25 }, rectRadius: 0.08, objectName: "take-2-card" });
s4.addText("Interpolation, not transfer", { x: 8.78, y: 3.80, w: 3.75, h: 0.35, fontSize: 15, bold: true, color: "9A6411", isTextBox: true, margin: 0, valign: "middle", objectName: "take-2-head" });
s4.addText("The graph helps the model reach held-out positions in a protein it already knows. It does not help it transfer to a protein it has never seen — three different ways of wiring structure in all land within 0.02 of no structure at all.", { x: 8.78, y: 4.20, w: 3.75, h: 1.35, fontSize: 11.5, color: INK, isTextBox: true, margin: 0, valign: "top", lineSpacingMultiple: 1.12, objectName: "take-2-body" });

contribution(s4, "The headline finding: structure's value is a property of the split, not of the model", 6.35);
s4.addText("github.com/deeppatel96/structure-vs-leakage", {
  x: 8.5, y: 6.35, w: 4.3, h: 0.26, fontSize: 10.5, color: TEAL, align: "right",
  valign: "middle", isTextBox: true, margin: 0, objectName: "repo-link",
});
s4.addNotes(
  "This is the part I didn't expect \u2014 just the gap between those two arms, split by split.\n\nUnder a random split the contact graph is worth minus 0.002. Nothing. Under a contiguous split the same graph in the same model is worth plus 0.030. Nothing about the structure changed, only the chance to ignore it: where a model can memorise a position's average effect, it never consults the fold.\n\nBut across proteins the graph is worth only 0.007, and three different ways of wiring structure in all land within 0.02 of using none.\n\nStructure helps interpolation, not transfer \u2014 and you can't see that until the leak is closed. Code and results are in the repo. Thank you.\n\n[~46 s. Slow down on 'the same graph in the same model']"
);

(async () => {
  const out = PROJ + "/video/structure_vs_leakage_video.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote " + out);
})();
