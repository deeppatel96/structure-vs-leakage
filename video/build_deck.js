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
    { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.42, w: 12.25, h: 0.95, fontSize: 31, bold: true, color: NAVY, valign: "top", margin: 0,
        fit: "shrink" }, text: "" } },
  ],
  // no slideNumber: the builds would make it count past the logical slide count
});

/* ---------------------------------------------------------------- helpers */

/* a small amber pill marking what is new in this project */
function contribution(slide, text, y, w) {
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
    x: 1.38, y: y, w: w || 10.2, h: 0.26, fontSize: 11.5, color: INK,
    valign: "middle", isTextBox: true, margin: 0, fit: "shrink",
    objectName: "new-pill-label",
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

/* a narrow card for one comparison: a heading and a few short lines, no
 * bullet glyphs -- with two items per card the grouping already does that job */
function miniCard(slide, o) {
  slide.addShape(pres.ShapeType.roundRect, {
    x: o.x, y: o.y, w: o.w, h: o.h, rectRadius: 0.07,
    fill: { color: PAPER }, line: { color: PALE, width: 1.25 },
    objectName: o.name + "-card",
  });
  slide.addText(o.head, {
    x: o.x + 0.12, y: o.y + 0.09, w: o.w - 0.24, h: 0.24, fontSize: 10.5,
    bold: true, color: NAVY, align: "center", isTextBox: true, margin: 0,
    valign: "middle", objectName: o.name + "-head",
  });
  slide.addText(o.items.map((t, i) => ({
    text: t,
    options: i < o.items.length - 1
      ? { bullet: { indent: 10 }, breakLine: true }
      : { bullet: { indent: 10 } },
  })), {
    x: o.x + 0.20, y: o.y + 0.36, w: o.w - 0.34, h: o.h - 0.46,
    fontSize: 9, color: INK, isTextBox: true, margin: 0, valign: "top",
    lineSpacingMultiple: 1.06, paraSpaceAfter: 3, objectName: o.name + "-list",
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

/* ============================= 0 : the cover ============================ */

/*
 * Not numbered: the footer counts the four logical content slides, and a
 * cover is not one of them. It exists so the talk opens on the title and
 * the author, which the handout asks for, instead of straight into data.
 */
{
  const s = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Problem and data" });
  s.addText("Structure vs. leakage in\nvariant effect prediction", {
    x: 0.55, y: 2.12, w: 11.0, h: 1.60, fontSize: 40, bold: true, color: NAVY,
    fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "middle",
    lineSpacingMultiple: 1.06, objectName: "cover-title",
  });
  s.addShape(pres.ShapeType.rect, {
    x: 0.58, y: 3.92, w: 1.65, h: 0.055, fill: { color: AMBER },
    line: { color: AMBER }, objectName: "cover-rule",
  });
  s.addText("How much reported performance survives a split that does not leak?", {
    x: 0.55, y: 4.18, w: 10.5, h: 0.36, fontSize: 16.5, color: INK,
    isTextBox: true, margin: 0, valign: "middle", objectName: "cover-sub",
  });
  s.addText([
    { text: "Deep Patel", options: { bold: true, color: NAVY } },
    { text: "   ·   95 ProteinGym assays, 547,826 variants   ·   "
            + "ESM-2 650M + GATv2 over AlphaFold contact graphs", options: {} },
  ], {
    x: 0.55, y: 4.86, w: 11.5, h: 0.32, fontSize: 12.5, color: MUTED,
    isTextBox: true, margin: 0, valign: "middle", objectName: "cover-by",
  });
  s.addNotes("Hi, I'm Deep Patel. My question is simple: how much of "
    + "the accuracy we report in variant effect prediction survives a "
    + "split that doesn't leak?\n\n[~9 s]");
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
    },
    notes: "Here is why we care. Most missense variants have no interpretation — in BRCA1, eighty-nine percent sit in ClinVar marked uncertain. Prediction is how that gap closes.\n\n[~10 s]",
  },
  {
    draw: (s) => {
      card(s, {
        name: "dms", x: 6.95, y: 1.58, w: 5.85, h: 1.42,
        head: "Deep mutational scanning (DMS) measures them directly",
        headSize: 14.5, headH: 0.60,
        body: "about 19 substitutions at every residue, one protein at a time",
        bodySize: 12,
      });
      stat(s, { name: "s1", x: 6.95, y: 3.92, w: 1.42, big: "95", small: "DMS assays" });
      stat(s, { name: "s2", x: 8.55, y: 3.92, w: 2.00, big: "547,826", small: "single variants" });
      stat(s, { name: "s3", x: 10.70, y: 3.92, w: 1.05, big: "76", small: "proteins" });
      stat(s, { name: "s4", x: 11.90, y: 3.92, w: 0.92, big: "65", small: "homology\ngroups" });
      // The question, in the gap under the headline stat. Without it the
      // talk never states what it is asking until slide 2's title.
      s.addShape(pres.ShapeType.rect, {
        x: 0.55, y: 3.96, w: 0.055, h: 0.86, fill: { color: TEAL },
        line: { color: TEAL }, objectName: "q-rule",
      });
      s.addText("How much of reported accuracy is leakage —\nand does structure help once it is gone?", {
        bold: true,
        x: 0.82, y: 3.96, w: 5.6, h: 0.86, fontSize: 16, color: NAVY,
        isTextBox: true, margin: 0, valign: "middle", lineSpacingMultiple: 1.18,
        objectName: "question",
      });
      // The assay-type strip used to be its own build with its own line of
      // narration. At three minutes the line was not worth a click: the strip
      // is self-explanatory and now arrives with the rest of the data.
      s.addText("WHAT THE 95 ASSAYS MEASURE", {
        x: 0.55, y: 5.28, w: 5.0, h: 0.24, fontSize: 9.5, bold: true, color: MUTED,
        charSpacing: 1.2, isTextBox: true, margin: 0, objectName: "strip-head",
      });
      s.addImage({ path: FIG + "/fig_slide_datastrip.png", x: 0.55, y: 5.58,
                   w: 12.27, h: 0.71, objectName: "data-strip" });
    },
    notes: "Deep mutational scanning measures them directly, about nineteen substitutions at every residue. What you see here is ProteinGym's ninety-five: half a million variants, seventy-six proteins.\n\n[~9 s]",
  },
]);

/* ======================= 2 : how the benchmark is graded ================= */

const EXP = { x: 0.61, y: 1.06, w: 12.12, h: 5.04 };  // PNGs are 2382 x 991

logical(2, "Problem and data",
  "Random splits grade on variants already seen", [
  {
    notes: "Now the problem. Here you can see one real assay; the outlined cells are the test set. Under ProteinGym's random fold, which PreMode also uses within a gene, every test variant has a sibling at the same residue in training.\n\n[~16 s]",
  },
  {
    notes: "ProteinGym's fix is to split by position, and you can see same-residue leakage drop to zero. But underneath, every held-out residue still has a trained-on neighbour within eight ångströms. For a model built on neighbourhoods, that leak is total.\n\n[~15 s]",
  },
  {
    notes: "Hold out one contiguous stretch instead, and spatial leakage finally comes down — sixty-one percent here, fifty-nine across all ninety-five.\n\n[~8 s]",
  },
  {
    draw: (s) => {
      // One pill with a two-line label, not a summary line plus a separate
      // pill: the enlarged explorer leaves about 0.75in under its caption,
      // and three stacked rows did not fit without touching the footer.
      s.addShape(pres.ShapeType.roundRect, {
        x: 0.55, y: 6.50, w: 0.72, h: 0.26, fill: { color: AMBER },
        line: { color: AMBER }, rectRadius: 0.13, objectName: "new-pill",
      });
      s.addText("NEW", {
        x: 0.55, y: 6.50, w: 0.72, h: 0.26, fontSize: 9, bold: true, color: "FFFFFF",
        align: "center", valign: "middle", isTextBox: true, margin: 0, charSpacing: 1,
        objectName: "new-pill-text",
      });
      // The number leads; the method is the small print under it. The
      // across-95 leakage figures that used to sit here are what the
      // explorer above has been showing for three builds, and the notes
      // already generalise them -- repeating them in six-point grey was
      // the audience reading instead of listening.
      s.addText([
        { text: "+0.184 Spearman, just for having seen the position",
          options: { bold: true, color: NAVY, fontSize: 13, breakLine: true } },
        { text: "controlled: same test variants, same training-set size, "
                + "94 of 95 assays",
          options: { color: MUTED, fontSize: 9.5 } },
      ], {
        x: 1.38, y: 6.38, w: 11.44, h: 0.52, fontSize: 11, color: INK,
        isTextBox: true, margin: 0, valign: "middle", lineSpacingMultiple: 1.06,
        fit: "shrink", objectName: "assay-means",
      });
    },
    notes: "Hold out the whole protein and both go to zero. But this is one assay, so I ran a controlled version: same test variants, same training-set size, and the only change was whether the training rows came from those same residues. Worth 0.184, on ninety-four of ninety-five.\n\n[~19 s. The strongest number in the talk]",
  },
], (s, k) => {
  const state = ["random", "modulo", "contiguous", "logo"][k];
  s.addImage({ path: FIG + "/fig_explorer_" + state + ".png", ...EXP,
               objectName: "explorer" });
  s.addText("one assay — A0A247D711_LISMN, 87 residues, 1,653 measured substitutions   ·   "
            + "random / modulo / contiguous are ProteinGym's own supervised CV folds; "
            + "PreMode splits randomly within one gene", {
    x: 0.61, y: 6.12, w: 12.12, h: 0.24, fontSize: 9.5, color: "8A97A6",
    isTextBox: true, margin: 0, valign: "middle", align: "center", fit: "shrink",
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
               sub: "evolutionary-scale protein\nlanguage model, frozen" });
      s.addText("L × 1280 per-residue embedding", {
        x: 2.95, y: 2.90, w: 2.5, h: 0.26, fontSize: 9.5, color: TEAL, align: "center",
        isTextBox: true, margin: 0, objectName: "esm-out",
      });
      arrow(s, 2.5, 2.27, 2.95, 2.27, "a-seq-esm");
    },
    notes: "So, the model — deliberately minimal, because I am testing the evaluation, not the architecture. ESM-2 encodes what evolution tolerates at each position.\n\n[~9 s]",
  },
  {
    draw: (s) => {
      s.addImage({ path: FIG + "/fig_slide_graph.png", x: 3.17, y: 3.54, w: 2.05, h: 2.05, objectName: "contact-graph" });
      s.addText("8 Å Cα contact graph", {
        x: 2.95, y: 5.56, w: 2.5, h: 0.26, fontSize: 11, bold: true, color: NAVY,
        align: "center", isTextBox: true, margin: 0, objectName: "graph-cap",
      });
      s.addText("one node per residue, edges\nwhere residues touch in 3D", {
        x: 2.85, y: 5.82, w: 2.7, h: 0.44, fontSize: 9.5, color: MUTED, align: "center",
        isTextBox: true, margin: 0, lineSpacingMultiple: 1.05, objectName: "graph-sub",
      });
      // The PNG is 2.05in wide but its ink only spans x 3.43-5.12 at this
      // height, so both arrows aim at the drawing, not at the image box.
      arrow(s, 2.5, 4.69, 3.38, 4.63, "a-str-graph");
      // Formerly a third build with its own line ("attention lets each residue
      // weigh its own contacts"). The diagram already says that, and the talk
      // needed the seconds elsewhere, so the network arrives with the graph.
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
      s.addText("scored per assay by\nSpearman correlation", {
        x: 11.15, y: 4.18, w: 2.0, h: 0.44, fontSize: 9.5, color: MUTED, align: "center",
        isTextBox: true, margin: 0, lineSpacingMultiple: 1.05, objectName: "metric-sub",
      });
      arrow(s, 5.45, 2.52, 6.15, 3.32, "a-esm-gat");
      arrow(s, 5.09, 4.52, 6.15, 3.92, "a-graph-gat");
      arrow(s, 8.55, 3.59, 9.1, 3.59, "a-gat-head");
      arrow(s, 10.95, 3.59, 11.5, 3.59, "a-head-out");
    },
    notes: "Structure comes in here: one node per residue, an edge wherever two alpha carbons sit within eight ångströms.\n\n[~7 s]",
  },
  {
    draw: (s) => {
      // Centred on, and perpendicular to, a-graph-gat: midpoint (5.62, 4.22),
      // half-length 0.31in along the normal. Recompute both if that arrow moves.
      s.addShape(pres.ShapeType.line, {
        x: 5.467, y: 3.950, w: 0.305, h: 0.540,
        line: { color: CLAY, width: 2.75 }, objectName: "ablation-cut",
      });
      s.addText("ablation:\nedges off", {
        x: 4.87, y: 4.58, w: 1.5, h: 0.46, fontSize: 9.5, bold: true, color: CLAY,
        align: "center", isTextBox: true, margin: 0, lineSpacingMultiple: 1.05,
        objectName: "ablation-label",
      });
      // Bottom right, under the output arm and clear of the NEW pill at 6.50.
      // Keywords only -- the full comparison is spoken, not read. The card
      // headings carry "vs PreMode" / "vs SSEmb" so no bullet repeats them.
      s.addText("WHAT’S NEW HERE", {
        x: 8.95, y: 4.86, w: 3.88, h: 0.24, fontSize: 9.5, bold: true,
        color: MUTED, charSpacing: 1.2, align: "center", isTextBox: true,
        margin: 0, objectName: "differs-head",
      });
      miniCard(s, {
        name: "differs-premode", x: 8.95, y: 5.16, w: 1.89, h: 0.92,
        head: "vs PreMode",
        items: ["context-then-score", "no random splits"],
      });
      miniCard(s, {
        name: "differs-ssemb", x: 10.94, y: 5.16, w: 1.89, h: 0.92,
        head: "vs SSEmb",
        items: ["no alignment", "8\u202fÅ, not 20 neighbours"],
      });
      contribution(s, "the edges are the only difference between the two arms", 6.5);
    },
    notes: "Then I delete the edges and change nothing else, so whatever gap opens up is what structure is worth. Two differences from PreMode: I score after message passing, not through it — a hundred times cheaper — and I hold out positions and homology groups rather than splitting at random. And unlike SSEmb, no alignment: one sequence, eight-ångström contacts rather than twenty nearest neighbours.\n\n[~22 s. Point at the ablation slash, then the two cards]",
  },
]);

/* ============ 4 : what the graph is worth, within and across proteins ==== */

/*
 * Two logical slides, because they answer two different questions and a
 * viewer reads a new title as a new point: 4 is what the edges are worth
 * WITHIN a protein as the split tightens, 5 is what survives when the
 * protein itself is new. Each frame callback swaps its own figure.
 */

const PAIRED = { x: 1.20, y: 1.36, w: 10.90, h: 5.04 };
const LOGOF  = { x: 1.85, y: 1.34, w: 9.60, h: 4.40 };   // 8.36 x 3.83, enlarged

logical(4, "Results", "Structure’s value depends on the split", [
  {
    notes: "So here is the answer: graph against no edges, one dot per assay. Under a random split the graph is worth three thousandths — the dots straddle zero. Structure looks useless.\n\n[~11 s]",
  },
  {
    notes: "But close the same-position leak and the distribution shifts right — plus 0.022, winning on eighty-three percent of assays instead of sixty-two.\n\n[~8 s]",
  },
  {
    notes: "And contiguous, plus 0.026. Nothing about the protein changed — only the model's chance to ignore it. Re-scoring ProteinGym's published numbers, one-hot falls from seventh of thirteen to last.\n\n[~11 s. Slow down here]",
  },
], (s, k) => {
  // The pill lives here, not in a step: step drawings are cumulative, so a
  // pill added at step 3 would persist into any later step. The frame is the
  // hook for things that get replaced.
  s.addImage({ path: FIG + "/fig_slide_paired_" + (k + 1) + ".png", ...PAIRED,
               objectName: "paired" });
  if (k === 2) {
    contribution(s, "Published baselines re-scored: one-hot goes 0.602 — 7th of 13 — to 0.019", 6.52);
  }
});

/* ============== 5 : and what survives an unseen protein ================= */

logical(5, "Results", "Across proteins, that value nearly vanishes", [
  {
    notes: "All of that was interpolation — positions held out of a protein the model already knows. For transfer I hold out whole homology groups, and there the graph is worth seven thousandths, nineteen less than within a protein.\n\n[~14 s]",
  },
  {
    notes: "Why it shrinks I cannot tell you — twelve assays, every interval too wide to decide, and this transfer number is one seed. The within-assay shift does replicate: three seeds put it at ten times the training noise. What holds up is the measurement — the same network, worth less when the protein is new. Thank you.\n\n[~19 s]",
  },
], (s, k) => {
  s.addImage({ path: FIG + "/fig_slide_logo_" + (k + 1) + ".png", ...LOGOF,
               objectName: "logo-fig" });
  s.addText([
    { text: "Across all 95 assays, leave-one-group-out: ", options: {} },
    { text: "+0.007", options: { bold: true, color: NAVY } },
    { text: "  (95% CI −0.002 to +0.016), single seed.  The within-assay shift "
            + "replicates: ten times the training noise over three seeds.", options: {} },
  ], {
    x: 1.00, y: 6.12, w: 11.33, h: 0.30, fontSize: 10.5, color: INK,
    align: "center", valign: "middle", isTextBox: true, margin: 0,
    fit: "shrink", objectName: "logo-95",
  });
  if (k === 1) {
    contribution(s, "Paired on the same assays: 0.019 less across proteins than within one", 6.52, 6.95);
    s.addText("github.com/deeppatel96/structure-vs-leakage", {
      x: 8.60, y: 6.52, w: 4.22, h: 0.26, fontSize: 10.5, color: TEAL, align: "right",
      valign: "middle", isTextBox: true, margin: 0, objectName: "repo-link",
    });
  }
});

(async () => {
  const out = PROJ + "/video/structure_vs_leakage_video.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote " + out);
})();
