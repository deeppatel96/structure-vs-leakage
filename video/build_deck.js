/*
 * Builds video/structure_vs_leakage_video.pptx -- the deck for the 3-minute
 * project video.
 *
 * Five LOGICAL slides, each emitted as a short run of physical slides that
 * add one element at a time. The course handout asks for exactly this:
 * "A good strategy for making slides feel less cluttered is to have elements
 * appear as you talk about them." Advancing through the run plays as a build.
 * The footer therefore shows the logical number ("3 / 5"), not the physical
 * one. Narration lives in each physical slide's presenter notes, so the notes
 * you see while recording are the words for what is currently on screen.
 *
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
const NSLIDES = 5;

pres.defineSlideMaster({
  title: "PLAIN",
  background: { color: "FFFFFF" },
  objects: [
    { text: { text: FOOT, options: { x: 0.55, y: 6.98, w: 9.0, h: 0.28, fontSize: 9, color: "8A97A6", isTextBox: true, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.42, w: 12.25, h: 0.95, fontSize: 31, bold: true, color: NAVY, valign: "top", margin: 0 }, text: "" } },
  ],
  // no slideNumber: the builds would make it count past the logical slide count
});

/* ---------------------------------------------------------------- helpers */

/* a small amber pill marking what is new in this project */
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

/* a plain card with a heading and a body paragraph */
function card(slide, o) {
  slide.addShape(pres.ShapeType.roundRect, {
    x: o.x, y: o.y, w: o.w, h: o.h, rectRadius: 0.08,
    fill: { color: o.fill || PAPER }, line: { color: o.border || PALE, width: 1.25 },
    objectName: o.name + "-card",
  });
  slide.addText(o.head, {
    x: o.x + 0.26, y: o.y + 0.17, w: o.w - 0.52, h: o.headH || 0.35,
    fontSize: o.headSize || 15, bold: true, color: o.headInk || NAVY,
    isTextBox: true, margin: 0, valign: "middle", lineSpacingMultiple: 1.05,
    objectName: o.name + "-head",
  });
  slide.addText(o.body, {
    x: o.x + 0.26, y: o.y + 0.17 + (o.headH || 0.35) + 0.08, w: o.w - 0.52,
    h: o.h - (o.headH || 0.35) - 0.45, fontSize: o.bodySize || 11.5, color: INK,
    isTextBox: true, margin: 0, valign: "top", lineSpacingMultiple: 1.12,
    objectName: o.name + "-body",
  });
}

/*
 * Emits one physical slide per build step. `steps` is an array of
 * { draw(slide), notes } -- step k's slide carries the drawing of steps 1..k
 * and only step k's narration, which is what you want in presenter view.
 */
function logical(num, section, title, steps, frame) {
  steps.forEach((step, k) => {
    const s = pres.addSlide({ masterName: "PLAIN", sectionTitle: section });
    s.addText(title, { placeholder: "title" });
    s.addText(num + " / " + NSLIDES, {
      x: 12.0, y: 6.98, w: 0.78, h: 0.28, fontSize: 9, color: "8A97A6",
      align: "right", isTextBox: true, margin: 0, objectName: "slide-number",
    });
    // `frame` draws the part that is REPLACED each step (a figure with more of
    // itself filled in), so it sees only the current step and is not stacked.
    if (frame) frame(s, k);
    for (let i = 0; i <= k; i++) if (steps[i].draw) steps[i].draw(s);
    if (step.notes) s.addNotes(step.notes);
  });
}

pres.addSection({ title: "Problem and data" });
pres.addSection({ title: "Method" });
pres.addSection({ title: "Results" });

/* a big number with a caption under it */
function stat(slide, o) {
  slide.addText(o.big, {
    x: o.x, y: o.y, w: o.w, h: o.bigH || 0.52, fontSize: o.size || 26, bold: true,
    color: o.ink || NAVY, isTextBox: true, margin: 0, valign: "bottom",
    align: o.align || "left", objectName: o.name + "-big",
  });
  slide.addText(o.small, {
    x: o.x, y: o.y + (o.bigH || 0.52) + 0.04, w: o.w, h: 0.42, fontSize: 10.5,
    color: MUTED, isTextBox: true, margin: 0, valign: "top", align: o.align || "left",
    lineSpacingMultiple: 1.08, objectName: o.name + "-small",
  });
}

/* ======================= 1 : why this matters, and the data ============== */

logical(1, "Problem and data",
  "Most missense variants have never been measured", [
  {
    draw: (s) => {
      s.addText("89%", {
        x: 0.55, y: 1.60, w: 3.5, h: 1.30, fontSize: 86, bold: true, color: CLAY,
        isTextBox: true, margin: 0, valign: "middle", objectName: "vus-big",
      });
      s.addText([
        { text: "of BRCA1 missense variants in ClinVar are classified ", options: {} },
        { text: "uncertain", options: { bold: true, color: NAVY } },
        { text: " — 1,759 of 1,967. For BRCA2 it is 94%.", options: {} },
      ], {
        x: 0.55, y: 2.96, w: 5.55, h: 0.72, fontSize: 14, color: INK, isTextBox: true,
        margin: 0, valign: "top", lineSpacingMultiple: 1.15, objectName: "vus-cap",
      });
      s.addText("A clinician cannot act on “uncertain”. Predicting which substitutions break a protein is how that gap gets closed.", {
        x: 0.55, y: 3.78, w: 5.55, h: 0.76, fontSize: 13, color: MUTED, isTextBox: true,
        margin: 0, valign: "top", lineSpacingMultiple: 1.2, objectName: "vus-why",
      });
    },
    notes: "Hi, I'm Deep Patel. Most missense variants have no interpretation — in BRCA1, eighty-nine percent sit in ClinVar as uncertain. Prediction is how that gap closes.\n\n[~13 s]",
  },
  {
    draw: (s) => {
      card(s, {
        name: "dms", x: 6.95, y: 1.58, w: 5.85, h: 1.82,
        head: "Deep mutational scanning measures them directly",
        headSize: 14.5, headH: 0.60,
        body: "One protein at a time, a DMS assay measures the fitness effect of nearly every single substitution — about 19 per residue. That is the ground truth a supervised model learns from, and there is only a benchmark's worth of it.",
        bodySize: 11.5,
      });
      stat(s, { name: "s1", x: 6.95, y: 3.92, w: 1.42, big: "95", small: "DMS assays" });
      stat(s, { name: "s2", x: 8.55, y: 3.92, w: 2.00, big: "547,826", small: "single variants" });
      stat(s, { name: "s3", x: 10.70, y: 3.92, w: 1.05, big: "76", small: "proteins" });
      stat(s, { name: "s4", x: 11.90, y: 3.92, w: 0.92, big: "65", small: "homology\ngroups" });
    },
    notes: "Deep mutational scanning measures them directly: about nineteen substitutions at every residue. ProteinGym collects ninety-five such assays — half a million variants, seventy-six proteins.\n\n[~12 s]",
  },
  {
    draw: (s) => {
      s.addText("WHAT THE ASSAYS MEASURE", {
        x: 0.55, y: 4.92, w: 4.0, h: 0.24, fontSize: 9.5, bold: true, color: MUTED,
        charSpacing: 1.2, isTextBox: true, margin: 0, objectName: "strip-head",
      });
      s.addImage({ path: FIG + "/fig_slide_datastrip.png", x: 0.55, y: 5.22,
                   w: 8.30, h: 0.83, objectName: "data-strip" });
      s.addText("plus binding 7  ·  stability 1", {
        x: 8.95, y: 5.46, w: 3.85, h: 0.3, fontSize: 11, color: MUTED,
        valign: "middle", isTextBox: true, margin: 0, objectName: "data-strip-rest",
      });
      s.addText("217 ProteinGym substitution assays  →  201 within ESM-2's 1,022-residue context  →  95 with at least 1,500 single mutants.  Median 4,960 variants per assay; every protein has an AlphaFold2 structure.", {
        x: 0.55, y: 6.28, w: 12.27, h: 0.5, fontSize: 10.5, color: MUTED,
        isTextBox: true, margin: 0, valign: "top", lineSpacingMultiple: 1.15,
        objectName: "funnel-line",
      });
    },
    notes: "Mostly organismal fitness and enzyme activity, all with AlphaFold structures.\n\n[~6 s]",
  },
]);

/* ======================= 2 : how the benchmark is graded ================= */

const EXP = { x: 1.50, y: 1.26, w: 10.32, h: 5.10 };   // PNGs are 1760 x 870

logical(2, "Problem and data",
  "Random splits grade a model on variants it has already seen", [
  {
    notes: "One real assay. Columns are residues, rows the substituted amino acid, outlined cells the test set.\n\nUnder a random split every test variant has a sibling at the same residue in training — the model has already seen that position mutated.\n\n[~16 s]",
  },
  {
    notes: "ProteinGym's fix is to split by position. Same-residue leakage goes to zero — but every held-out residue still has a trained-on neighbour within eight ångströms. For a model built on that neighbourhood, the leak is total.\n\n[~15 s]",
  },
  {
    notes: "Hold out a contiguous stretch and spatial leakage finally drops — sixty-one percent here, fifty-nine across all ninety-five assays.\n\n[~8 s]",
  },
  {
    draw: (s) => {
      s.addText([
        { text: "Across all 95 assays: ", options: { bold: true, color: NAVY } },
        { text: "same-residue leakage 99.8% under random and 0% once positions are split, but 8 Å neighbour leakage stays at 100% under modulo and 59% under contiguous.", options: {} },
      ], {
        x: 0.55, y: 6.66, w: 12.27, h: 0.28, fontSize: 10.5, color: MUTED,
        isTextBox: true, margin: 0, valign: "middle", objectName: "assay-means",
      });
    },
    notes: "Hold out the whole protein and both go to zero. These percentages are one assay; the line underneath gives the 95-assay means.\n\n[~10 s]",
  },
], (s, k) => {
  const state = ["random", "modulo", "contiguous", "logo"][k];
  s.addImage({ path: FIG + "/fig_explorer_" + state + ".png", ...EXP,
               objectName: "explorer" });
  s.addText("one assay — A0A247D711_LISMN, 87 residues, 1,653 measured substitutions, 372 contacts at 8 Å", {
    x: 1.50, y: 6.38, w: 10.32, h: 0.26, fontSize: 9.5, color: "8A97A6",
    isTextBox: true, margin: 0, valign: "middle", align: "center",
    objectName: "explorer-cap",
  });
});

/* ======================= 3 : the model ================================== */

logical(3, "Method", "The same network, with and without the contact graph", [
  {
    draw: (s) => {
      box(s, { name: "in-seq", x: 0.55, y: 1.92, w: 1.95, h: 0.7, title: "Protein\nsequence", size: 12.5 });
      box(s, { name: "in-str", x: 0.55, y: 4.34, w: 1.95, h: 0.7, title: "AlphaFold\nstructure", size: 12.5 });
      box(s, { name: "esm", x: 2.95, y: 1.70, w: 2.5, h: 1.15, title: "ESM-2 650M",
               sub: "protein language model,\nfrozen" });
      s.addText("L × 1280 per-residue embedding", {
        x: 2.95, y: 2.90, w: 2.5, h: 0.26, fontSize: 9.5, color: TEAL, align: "center",
        isTextBox: true, margin: 0, objectName: "esm-out",
      });
      arrow(s, 2.5, 2.27, 2.95, 2.27, "a-seq-esm");
    },
    notes: "The design is deliberately minimal — I'm testing the evaluation, not the architecture. ESM-2's embedding already encodes what evolution tolerates at each position.\n\n[~10 s]",
  },
  {
    draw: (s) => {
      s.addImage({ path: FIG + "/fig_slide_graph.png", x: 3.17, y: 3.54, w: 2.05, h: 2.05, objectName: "contact-graph" });
      s.addText("8 Å Cα contact graph", {
        x: 2.95, y: 5.56, w: 2.5, h: 0.26, fontSize: 11, bold: true, color: NAVY,
        align: "center", isTextBox: true, margin: 0, objectName: "graph-cap",
      });
      s.addText("one node per residue; an edge\nwhere two residues touch in 3D", {
        x: 2.85, y: 5.82, w: 2.7, h: 0.44, fontSize: 9.5, color: MUTED, align: "center",
        isTextBox: true, margin: 0, lineSpacingMultiple: 1.05, objectName: "graph-sub",
      });
      arrow(s, 2.5, 4.69, 3.17, 4.62, "a-str-graph");
    },
    notes: "Structure enters here: nodes are residues, edges join alpha carbons within eight ångströms.\n\n[~6 s]",
  },
  {
    draw: (s) => {
      box(s, { name: "gat", x: 6.15, y: 2.97, w: 2.4, h: 1.25, title: "3 × GATv2",
               sub: "graph attention layers", fill: "E7F0F4", border: "9EC3D2" });
      s.addText("661,505 trainable parameters", {
        x: 6.05, y: 4.29, w: 2.6, h: 0.26, fontSize: 9.5, color: MUTED, align: "center",
        isTextBox: true, margin: 0, objectName: "gat-params",
      });
      box(s, { name: "head", x: 9.1, y: 3.07, w: 1.85, h: 1.05, title: "MLP head",
               sub: "multi-layer perceptron" });
      box(s, { name: "out", x: 11.5, y: 3.07, w: 1.3, h: 1.05, title: "predicted\nfitness",
               size: 12.5, fill: "FFFFFF", border: TEAL, ink: TEAL });
      arrow(s, 5.45, 2.52, 6.15, 3.32, "a-esm-gat");
      arrow(s, 5.25, 4.52, 6.15, 3.92, "a-graph-gat");
      arrow(s, 8.55, 3.59, 9.1, 3.59, "a-gat-head");
      arrow(s, 10.95, 3.59, 11.5, 3.59, "a-head-out");
    },
    notes: "Attention lets each residue weigh its contacts rather than average them; the head then scores the variant.\n\n[~7 s]",
  },
  {
    draw: (s) => {
      s.addShape(pres.ShapeType.line, {
        x: 5.70, y: 3.92, w: 0.0, h: 0.62,
        line: { color: CLAY, width: 2.5, dashType: "dash" }, objectName: "ablation-cut",
      });
      s.addText("ablation:\nedges off", {
        x: 5.48, y: 4.60, w: 1.3, h: 0.46, fontSize: 9.5, bold: true, color: CLAY,
        align: "center", isTextBox: true, margin: 0, lineSpacingMultiple: 1.05,
        objectName: "ablation-label",
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: 9.05, y: 1.46, w: 3.78, h: 1.46, fill: { color: PAPER },
        line: { color: PALE, width: 1.25 }, rectRadius: 0.07, objectName: "differs-card",
      });
      s.addText("How this differs from the closest published models", {
        x: 9.27, y: 1.56, w: 3.4, h: 0.3, fontSize: 10.5, bold: true, color: NAVY,
        isTextBox: true, margin: 0, valign: "middle", objectName: "differs-head",
      });
      s.addText([
        { text: "PreMode propagates the mutation through the graph; I score after — ~100× cheaper", options: { bullet: { indent: 10 }, breakLine: true } },
        { text: "PreMode splits randomly within one gene; I hold out positions and whole homology groups", options: { bullet: { indent: 10 }, breakLine: true } },
        { text: "SSEmb is zero-shot over an MSA; this is supervised, MSA-free and single-sequence", options: { bullet: { indent: 10 } } },
      ], { x: 9.27, y: 1.88, w: 3.4, h: 0.96, fontSize: 9, color: INK, isTextBox: true,
           margin: 0, valign: "top", lineSpacingMultiple: 1.0, paraSpaceAfter: 3,
           objectName: "differs-list" });
      contribution(s, "A matched pair: the contact edges are the only difference between the two arms", 6.5);
    },
    notes: "Then I delete the edges and change nothing else. That gap is what structure is worth. Top right, how this differs from PreMode and SSEmb.\n\n[~9 s. Point at the red dashed line]",
  },
]);

/* ======================= 4 : structure, assay by assay =================== */

const PAIRED = { x: 1.20, y: 1.36, w: 10.90, h: 5.04 };

logical(4, "Results", "Structure only pays once the leak is closed", [
  {
    notes: "My two arms, graph against no edges, one dot per assay. Under a random split the graph is worth three thousandths — the dots straddle zero.\n\n[~10 s]",
  },
  {
    notes: "Close the same-position leak and the distribution shifts right: plus 0.022, winning on eighty-three percent of assays instead of sixty-two.\n\n[~9 s]",
  },
  {
    draw: (s) => {
      contribution(s, "Published baselines re-scored under every regime: one-hot encodings go 0.602 (7th of 13) to 0.019", 6.52);
    },
    notes: "Contiguous, plus 0.026. Nothing about the structure changed — only the chance to ignore it. And not just my model: on ProteinGym's published numbers a plain one-hot encoding ranks seventh of thirteen under a random split, and last under contiguous.\n\n[~16 s. Slow down here]",
  },
], (s, k) => {
  s.addImage({ path: FIG + "/fig_slide_paired_" + (k + 1) + ".png", ...PAIRED,
               objectName: "paired" });
});

/* ======================= 5 : the across-protein null ===================== */

logical(5, "Results", "Across unseen proteins, the graph adds nothing at all", [
  {
    notes: "That was interpolation — held-out positions in a protein the model knows. For transfer I hold out whole homology groups. The graph is worth two thousandths.\n\n[~13 s]",
  },
  {
    draw: (s) => {
      card(s, {
        name: "ruleout", x: 8.60, y: 1.52, w: 4.22, h: 2.30,
        head: "Two easy explanations, both wrong", headSize: 14, headH: 0.60,
        body: "If ESM-2 already carried the structure, removing it should make the graph pay — instead the graph costs 0.018.\n\nIf the architecture simply couldn't use it, the mutation-conditioned readout should rescue it — it costs 0.009.",
        bodySize: 11,
      });
    },
    notes: "Both easy excuses fail. If ESM-2 already carried the structure, removing it should make the graph pay — instead it costs 0.018. The readout built to use the graph costs 0.009.\n\n[~13 s]",
  },
  {
    draw: (s) => {
      card(s, {
        name: "take", x: 8.60, y: 4.02, w: 4.22, h: 1.56,
        fill: "FDF4E4", border: "F0D4A3",
        head: "Interpolation, not transfer", headSize: 15, headH: 0.32,
        headInk: "9A6411",
        body: "Structure's value here is a property of the evaluation, not of the model — and a benchmark that leaks positions cannot measure it at all.",
        bodySize: 11.5,
      });
      contribution(s, "The finding: structure's value is a property of the split", 6.42);
      s.addText("github.com/deeppatel96/structure-vs-leakage", {
        x: 8.60, y: 6.42, w: 4.22, h: 0.26, fontSize: 10.5, color: TEAL, align: "right",
        valign: "middle", isTextBox: true, margin: 0, objectName: "repo-link",
      });
    },
    notes: "So structure helps a model reach held-out positions in a protein it knows, and doesn't help it transfer. Which way that comes out is a property of the evaluation. Thank you.\n\n[~12 s]",
  },
], (s, k) => {
  s.addImage({ path: FIG + "/fig_slide_logo_" + (k === 0 ? 1 : 2) + ".png",
               x: 0.28, y: 1.50, w: 8.36, h: 3.83, objectName: "logo-fig" });
});

(async () => {
  const out = PROJ + "/video/structure_vs_leakage_video.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote " + out);
})();
