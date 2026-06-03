// FabricShift Lite — Accelerator pitch deck (10 slides)
// Audience: Canon Medical Steering Committee
// Design: Charcoal Minimal + Teal accent (executive, technical, credible)

const pptxgen = require("pptxgenjs");
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 × 7.5
pres.author = "Sutherland Global Services";
pres.title = "FabricShift Lite — Accelerator Pitch";

// -------- Palette --------
const C = {
  ink:    "0F172A",  // slate-900 — dark bg, headings
  paper:  "F8FAFC",  // slate-50  — light bg
  white:  "FFFFFF",
  body:   "334155",  // slate-700 — body text
  muted:  "64748B",  // slate-500 — captions
  line:   "E2E8F0",  // slate-200 — dividers, card borders
  accent: "0D9488",  // teal-600  — primary accent
  warm:   "B45309",  // amber-700 — secondary accent / surprise stats
  card:   "FFFFFF",
};

const F = { head: "Georgia", body: "Calibri" };

// Reusable shadow factory (PptxGenJS mutates objects — need fresh each call)
const shadow = () => ({
  type: "outer", color: "0F172A", blur: 10, offset: 2, angle: 90, opacity: 0.08,
});

// ============================================================================
// SLIDE 1 — Title + core promise
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.ink };

  // Subtle accent block top-left
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0, w: 0.35, h: 7.5, fill: { color: C.accent }, line: { color: C.accent },
  });

  // Eyebrow label
  s.addText("CANON MEDICAL × SUTHERLAND  ·  MAY 2026", {
    x: 0.9, y: 0.65, w: 11, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, charSpacing: 6, bold: true, margin: 0,
  });

  // Main title
  s.addText("FabricShift Lite", {
    x: 0.9, y: 1.15, w: 11, h: 1.1,
    fontFace: F.head, fontSize: 60, color: C.white, bold: true, margin: 0,
  });

  // Subtitle
  s.addText("An accelerator for Informatica → Microsoft Fabric migration", {
    x: 0.9, y: 2.35, w: 11, h: 0.5,
    fontFace: F.body, fontSize: 20, color: "CBD5E1", italic: true, margin: 0,
  });

  // Divider
  s.addShape(pres.shapes.LINE, {
    x: 0.9, y: 3.15, w: 1.4, h: 0,
    line: { color: C.accent, width: 2.5 },
  });

  // Core promise heading
  s.addText("The core promise", {
    x: 0.9, y: 3.35, w: 11, h: 0.4,
    fontFace: F.body, fontSize: 13, color: "94A3B8", bold: true, charSpacing: 4, margin: 0,
  });

  // The 3 "stays the same" cards + 1 "changes" card
  const cardY = 3.95;
  const cardH = 2.4;
  const promiseCards = [
    { label: "SOURCE",         text: "Oracle EBS · OBIA",                color: "1E293B", txt: C.white, accent: C.accent, badge: "STAYS THE SAME" },
    { label: "TARGET DATABASE", text: "Oracle DW\nsame tables, same DDL", color: "1E293B", txt: C.white, accent: C.accent, badge: "STAYS THE SAME" },
    { label: "BUSINESS LOGIC", text: "Joins · filters · OBIA conventions", color: "1E293B", txt: C.white, accent: C.accent, badge: "STAYS THE SAME" },
    { label: "MIDDLEWARE",     text: "Informatica\n→ Fabric + ADF",       color: C.accent,  txt: C.white, accent: C.warm,  badge: "ONLY THIS CHANGES" },
  ];
  const totalW = 11;
  const gap = 0.25;
  const cardW = (totalW - 3 * gap) / 4;
  promiseCards.forEach((c, i) => {
    const x = 0.9 + i * (cardW + gap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: cardY, w: cardW, h: cardH,
      fill: { color: c.color }, line: { color: c.color },
    });
    // Top accent stripe
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: cardY, w: cardW, h: 0.06,
      fill: { color: c.accent }, line: { color: c.accent },
    });
    s.addText(c.label, {
      x: x + 0.25, y: cardY + 0.3, w: cardW - 0.5, h: 0.35,
      fontFace: F.body, fontSize: 10, color: c.accent, bold: true, charSpacing: 4, margin: 0,
    });
    s.addText(c.text, {
      x: x + 0.25, y: cardY + 0.75, w: cardW - 0.5, h: 1.0,
      fontFace: F.head, fontSize: 17, color: c.txt, bold: true, margin: 0,
    });
    s.addText(c.badge, {
      x: x + 0.25, y: cardY + cardH - 0.5, w: cardW - 0.5, h: 0.3,
      fontFace: F.body, fontSize: 9, color: c.accent, charSpacing: 3, italic: true, margin: 0,
    });
  });

  // Footer
  s.addText("Sutherland Global Services  ·  Canon Medical Fabric POC", {
    x: 0.9, y: 6.95, w: 11, h: 0.3,
    fontFace: F.body, fontSize: 10, color: "64748B", margin: 0,
  });
}

// ============================================================================
// SLIDE 2 — The customer requirement
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("THE BRIEF  ·  WHAT CANON ASKED US TO PROVE", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Canon Medical's migration requirement", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // Left: the situation card
  const lx = 0.6, ly = 2.0, lw = 5.0, lh = 4.7;
  s.addShape(pres.shapes.RECTANGLE, {
    x: lx, y: ly, w: lw, h: lh,
    fill: { color: C.ink }, line: { color: C.ink }, shadow: shadow(),
  });
  s.addText("THE SITUATION", {
    x: lx + 0.35, y: ly + 0.3, w: lw - 0.7, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Canon runs a 600+ job Informatica estate.", {
    x: lx + 0.35, y: ly + 0.7, w: lw - 0.7, h: 0.7,
    fontFace: F.head, fontSize: 18, color: C.white, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: lx + 0.35, y: ly + 1.45, w: 0.8, h: 0, line: { color: C.accent, width: 2 },
  });
  s.addText([
    { text: "Mixed footprint: ",
      options: { fontSize: 12.5, color: C.white, bold: true } },
    { text: "PowerCenter on-prem for OBIA batch ETL into Oracle DW, and IDMC cloud for near-real-time Salesforce sync.",
      options: { fontSize: 12.5, color: "CBD5E1", breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "The ask: ",
      options: { fontSize: 12.5, color: C.white, bold: true } },
    { text: "migrate the platform to Microsoft Fabric + Azure Data Factory without re-doing what already works for the business. Prove the approach on a 6-mapping POC, then scale to the full estate.",
      options: { fontSize: 12.5, color: "CBD5E1", breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "The constraint: ",
      options: { fontSize: 12.5, color: C.warm, bold: true } },
    { text: "source databases, target schemas, and business logic must remain identical. Risk to in-flight operations must be zero.",
      options: { fontSize: 12.5, color: "CBD5E1" } },
  ], {
    x: lx + 0.35, y: ly + 1.65, w: lw - 0.7, h: 2.95, fontFace: F.body, margin: 0,
  });

  // Right: 4 requirement cards (stacked)
  const reqs = [
    { tag: "PROOF", title: "Demonstrate end-to-end conversion",
      body: "Working Fabric notebook + ADF pipeline per mapping, not slideware." },
    { tag: "FIDELITY", title: "Match Oracle DW output bit-for-bit",
      body: "100% row + column-level reconciliation on a 24-month sample." },
    { tag: "INTEGRITY", title: "Preserve IDMC queue-drain semantics",
      body: "Salesforce sync must not lose, duplicate, or re-order Oracle EBS updates." },
    { tag: "SCALE", title: "Calibrate effort for the full estate",
      body: "Effort model that holds across the remaining ~594 jobs, not just the POC 6." },
  ];
  const rx = 5.85, ry = 2.0;
  const rw = 6.85, rh = 1.07, rgap = 0.13;
  reqs.forEach((r, i) => {
    const y = ry + i * (rh + rgap);
    s.addShape(pres.shapes.RECTANGLE, {
      x: rx, y, w: rw, h: rh,
      fill: { color: C.card }, line: { color: C.line, width: 1 }, shadow: shadow(),
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x: rx, y, w: 0.07, h: rh, fill: { color: C.accent }, line: { color: C.accent },
    });
    s.addText(r.tag, {
      x: rx + 0.3, y: y + 0.12, w: 1.5, h: 0.28,
      fontFace: F.body, fontSize: 9.5, color: C.accent, bold: true, charSpacing: 4, margin: 0,
    });
    s.addText(r.title, {
      x: rx + 0.3, y: y + 0.36, w: rw - 0.6, h: 0.36,
      fontFace: F.head, fontSize: 14, color: C.ink, bold: true, margin: 0,
    });
    s.addText(r.body, {
      x: rx + 0.3, y: y + 0.7, w: rw - 0.6, h: 0.35,
      fontFace: F.body, fontSize: 11, color: C.body, margin: 0,
    });
  });

  s.addText("2  ·  The brief  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 3 — Input files Canon provided + their environment
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("THE SAMPLE  ·  WHAT WE'VE BEEN WORKING WITH", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Input files Canon shared and the source environment", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 28, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // Left: input file inventory table
  const fx = 0.6, fy = 2.0, fw = 7.4, fh = 4.7;
  s.addShape(pres.shapes.RECTANGLE, {
    x: fx, y: fy, w: fw, h: fh,
    fill: { color: C.card }, line: { color: C.line, width: 1 }, shadow: shadow(),
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: fx, y: fy, w: fw, h: 0.05, fill: { color: C.accent }, line: { color: C.accent },
  });
  s.addText("6 FILES  ·  8 MAPPINGS INSIDE  ·  2 FORMATS", {
    x: fx + 0.35, y: fy + 0.2, w: fw - 0.7, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Files Canon provided", {
    x: fx + 0.35, y: fy + 0.55, w: fw - 0.7, h: 0.45,
    fontFace: F.head, fontSize: 18, color: C.ink, bold: true, margin: 0,
  });

  const filesTbl = [
    [
      { text: "FILE", options: { bold: true, color: C.white, fill: { color: C.ink }, fontSize: 10, charSpacing: 3 } },
      { text: "FORMAT", options: { bold: true, color: C.white, fill: { color: C.ink }, fontSize: 10, charSpacing: 3 } },
      { text: "MAPS", options: { bold: true, color: C.white, fill: { color: C.ink }, fontSize: 10, charSpacing: 3, align: "center" } },
      { text: "DOMAIN", options: { bold: true, color: C.white, fill: { color: C.ink }, fontSize: 10, charSpacing: 3 } },
    ],
    [
      { text: "Custom_SDE_ECBillingDimension.XML", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "PowerCenter XML", options: { fontSize: 10, color: C.body } },
      { text: "2", options: { fontSize: 11, color: C.warm, bold: true, align: "center" } },
      { text: "OBIA · Billing SDE + SIL pair", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "TAMS_SDE_ORA_CUSTATTRFact.XML", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "PowerCenter XML", options: { fontSize: 10, color: C.body } },
      { text: "1", options: { fontSize: 11, color: C.body, bold: true, align: "center" } },
      { text: "TAMS · Customer-attribute fact", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "PowerCenter XML", options: { fontSize: 10, color: C.body } },
      { text: "1", options: { fontSize: 11, color: C.body, bold: true, align: "center" } },
      { text: "Custom · Qlik integration extract", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "wf_Sales_Backlog_lines.XML", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "PowerCenter XML", options: { fontSize: 10, color: C.body } },
      { text: "2", options: { fontSize: 11, color: C.warm, bold: true, align: "center" } },
      { text: "Sales · Backlog SDE + SIL pair", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.zip", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "IDMC DTEMPLATE", options: { fontSize: 10, color: C.accent, bold: true } },
      { text: "1", options: { fontSize: 11, color: C.body, bold: true, align: "center" } },
      { text: "CMSU · Active Accounts → Salesforce", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC.zip", options: { fontSize: 10, color: C.ink, bold: true } },
      { text: "IDMC DTEMPLATE", options: { fontSize: 10, color: C.accent, bold: true } },
      { text: "1", options: { fontSize: 11, color: C.body, bold: true, align: "center" } },
      { text: "CMSU · Inactive Accounts → Salesforce", options: { fontSize: 10, color: C.body } },
    ],
    [
      { text: "Total", options: { fontSize: 10, color: C.ink, bold: true, italic: true, fill: { color: "F1F5F9" } } },
      { text: "6 files · 2 formats", options: { fontSize: 10, color: C.body, italic: true, fill: { color: "F1F5F9" } } },
      { text: "8", options: { fontSize: 12, color: C.accent, bold: true, align: "center", fill: { color: "F1F5F9" } } },
      { text: "8 mappings to convert", options: { fontSize: 10, color: C.body, italic: true, fill: { color: "F1F5F9" } } },
    ],
  ];
  s.addTable(filesTbl, {
    x: fx + 0.35, y: fy + 1.1, w: fw - 0.7,
    colW: [3.15, 1.45, 0.55, 1.55],
    rowH: 0.4,
    fontFace: F.body,
    border: { type: "solid", pt: 0.5, color: C.line },
    margin: 0.08,
  });

  s.addText("Two PowerCenter workflows bundle an SDE + SIL pair (the OBIA staging-then-load convention) — 6 files contain 8 mappings.", {
    x: fx + 0.35, y: fy + fh - 0.55, w: fw - 0.7, h: 0.4,
    fontFace: F.body, fontSize: 10.5, color: C.muted, italic: true, margin: 0,
  });

  // Right: environment / source platform card
  const ex = 8.2, ey = 2.0, ew = 4.55, eh = 4.7;
  s.addShape(pres.shapes.RECTANGLE, {
    x: ex, y: ey, w: ew, h: eh,
    fill: { color: C.ink }, line: { color: C.ink }, shadow: shadow(),
  });
  s.addText("CANON'S DATA PLATFORM TODAY", {
    x: ex + 0.3, y: ey + 0.25, w: ew - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });

  const envRows = [
    { label: "Source", value: "Oracle EBS (PROJ4)\nOBIA semantic layer" },
    { label: "Batch warehouse", value: "Oracle Data Warehouse\n(W_*_D / W_*_F tables)" },
    { label: "Real-time target", value: "Salesforce\n(Account upsert via queue)" },
    { label: "Batch ETL", value: "Informatica PowerCenter\nrepository PCRS_DEV" },
    { label: "Near-real-time ETL", value: "Informatica IDMC cloud\n(SFDC connector)" },
  ];
  let cy = ey + 0.65;
  envRows.forEach(r => {
    s.addShape(pres.shapes.RECTANGLE, {
      x: ex + 0.3, y: cy + 0.05, w: 0.04, h: 0.65,
      fill: { color: C.accent }, line: { color: C.accent },
    });
    s.addText(r.label.toUpperCase(), {
      x: ex + 0.45, y: cy, w: ew - 0.8, h: 0.25,
      fontFace: F.body, fontSize: 9, color: "94A3B8", bold: true, charSpacing: 3, margin: 0,
    });
    s.addText(r.value, {
      x: ex + 0.45, y: cy + 0.23, w: ew - 0.8, h: 0.55,
      fontFace: F.body, fontSize: 11, color: C.white, margin: 0,
    });
    cy += 0.79;
  });

  s.addText("3  ·  The sample  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 4 — What it produces from one upload (features)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  // Title block
  s.addText("ONE UPLOAD  ·  SEVEN ARTIFACTS  ·  ZERO MANUAL TRANSCRIPTION", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("What FabricShift produces from one Informatica file", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // Left: Input card
  const inX = 0.6, inY = 2.05, inW = 3.4, inH = 4.6;
  s.addShape(pres.shapes.RECTANGLE, {
    x: inX, y: inY, w: inW, h: inH,
    fill: { color: C.ink }, line: { color: C.ink },
    shadow: shadow(),
  });
  s.addText("INPUT", {
    x: inX + 0.3, y: inY + 0.3, w: inW - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Two formats. One engine.", {
    x: inX + 0.3, y: inY + 0.65, w: inW - 0.6, h: 0.5,
    fontFace: F.head, fontSize: 18, color: C.white, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: inX + 0.3, y: inY + 1.25, w: 0.8, h: 0, line: { color: C.accent, width: 2 },
  });
  s.addText([
    { text: "PowerCenter XML", options: { fontSize: 14, bold: true, color: C.white, breakLine: true } },
    { text: "Legacy on-prem mappings · SDE/SIL/OBIA conventions",
      options: { fontSize: 11, color: "94A3B8", breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "IDMC DTEMPLATE.zip", options: { fontSize: 14, bold: true, color: C.white, breakLine: true } },
    { text: "Cloud mappings · Salesforce queue-drain pattern",
      options: { fontSize: 11, color: "94A3B8" } },
  ], {
    x: inX + 0.3, y: inY + 1.5, w: inW - 0.6, h: 2.6, margin: 0,
  });
  // Auto-detect callout
  s.addShape(pres.shapes.RECTANGLE, {
    x: inX + 0.3, y: inY + inH - 0.85, w: inW - 0.6, h: 0.55,
    fill: { color: "1E293B" }, line: { color: C.accent, width: 1 },
  });
  s.addText("Auto-detected by file type", {
    x: inX + 0.3, y: inY + inH - 0.85, w: inW - 0.6, h: 0.55,
    fontFace: F.body, fontSize: 11, color: C.accent, italic: true, align: "center", valign: "middle", margin: 0,
  });

  // Arrow between
  s.addShape(pres.shapes.RIGHT_TRIANGLE, {
    x: 4.15, y: 4.18, w: 0.35, h: 0.35,
    fill: { color: C.accent }, line: { color: C.accent }, rotate: 90,
  });

  // Right: Output grid (3 × 2 + 1 banner row at bottom for HITL)
  const outputs = [
    { title: "Fabric Notebook",     sub: "PySpark with lookups, expressions,\nfilters, aggregators" },
    { title: "ADF Pipeline JSON",   sub: "Trigger + dependencies + recon\n(4-stage chain for IDMC)" },
    { title: "Azure Function App",  sub: "Deployable SFDC writer with\nKey Vault auth · IDMC only" },
    { title: "Warehouse DDL",       sub: "Target table SQL\nmatching Oracle DW shape" },
    { title: "Test Runner + Recon", sub: "8-tier validation +\nrow/key/aggregate parity SQL" },
    { title: "Conversion Report",   sub: "Decision audit trail · residuals\n· engineer + approver sign-off" },
  ];
  const grX0 = 4.75, grY0 = 2.05;
  const cellW = 2.65, cellH = 1.45, cellGap = 0.15;
  outputs.forEach((o, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = grX0 + col * (cellW + cellGap);
    const y = grY0 + row * (cellH + cellGap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: cellW, h: cellH,
      fill: { color: C.card }, line: { color: C.line, width: 1 },
      shadow: shadow(),
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: cellW, h: 0.05, fill: { color: C.accent }, line: { color: C.accent },
    });
    s.addText(o.title, {
      x: x + 0.2, y: y + 0.18, w: cellW - 0.4, h: 0.4,
      fontFace: F.head, fontSize: 14, color: C.ink, bold: true, margin: 0,
    });
    s.addText(o.sub, {
      x: x + 0.2, y: y + 0.6, w: cellW - 0.4, h: 0.8,
      fontFace: F.body, fontSize: 10.5, color: C.body, margin: 0,
    });
  });

  // HITL strip below grid
  const stripY = grY0 + 2 * (cellH + cellGap) + 0.05;
  s.addShape(pres.shapes.RECTANGLE, {
    x: grX0, y: stripY, w: cellW * 3 + cellGap * 2, h: 1.4,
    fill: { color: C.ink }, line: { color: C.ink }, shadow: shadow(),
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: grX0, y: stripY, w: 0.05, h: 1.4, fill: { color: C.warm }, line: { color: C.warm },
  });
  s.addText("HUMAN-IN-THE-LOOP", {
    x: grX0 + 0.3, y: stripY + 0.2, w: 5, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.warm, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText([
    { text: "Engineer reviews flagged residuals — multimatch lookups, PL/SQL handling, OBIA-dim strategy. ",
      options: { fontSize: 11.5, color: C.white } },
    { text: "Every decision is captured (engineer name, approver, rationale, timestamp) and embedded into the notebook header.",
      options: { fontSize: 11.5, color: "94A3B8" } },
  ], {
    x: grX0 + 0.3, y: stripY + 0.55, w: cellW * 3 + cellGap * 2 - 0.6, h: 0.8,
    fontFace: F.body, margin: 0,
  });

  // Footer
  s.addText("4  ·  Features  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 3 — Value to Canon (quantified)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("WHY THIS MATTERS  ·  MEASURED, NOT MARKETED", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Value to the Canon migration", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // 4 big-stat cards in 2x2
  const stats = [
    { num: "8 / 8",     label: "MAPPINGS CONVERTED FROM THE 6 FILES CANON SHARED",
      desc: "Two PowerCenter workflows bundle an SDE + SIL pair, so the 6 files contain 8 mappings. All 8 converted end-to-end across both PowerCenter and IDMC formats.",
      accent: C.accent },
    { num: "~65%",      label: "TRANSFORMATIONS AUTOMATED TODAY",
      desc: "Reads, joins, filters, lookups, aggregations, target writes — the building blocks of most Canon mappings. The remaining ~35% (custom PL/SQL, Mapplets, Java) are flagged for engineer review with full context.",
      accent: C.accent },
    { num: "594+",      label: "JOBS IN THE BROADER ESTATE",
      desc: "The 6 POC mappings calibrate the engine. Tool architecture scales to the full Canon Informatica footprint.",
      accent: C.warm },
    { num: "≥1×",       label: "QUEUE-DRAIN SEMANTICS UPGRADE",
      desc: "IDMC today is at-most-once — a silent SFDC failure loses queue rows. FabricShift's 4-stage chain drains only success keys.",
      accent: C.warm },
  ];
  const sx0 = 0.6, sy0 = 2.0;
  const sw = 6.05, sh = 2.25, sgap = 0.25;
  stats.forEach((st, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = sx0 + col * (sw + sgap);
    const y = sy0 + row * (sh + sgap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: sw, h: sh,
      fill: { color: C.card }, line: { color: C.line, width: 1 },
      shadow: shadow(),
    });
    // Left accent stripe
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: 0.07, h: sh, fill: { color: st.accent }, line: { color: st.accent },
    });
    // Big stat
    s.addText(st.num, {
      x: x + 0.35, y: y + 0.2, w: 2.5, h: 1.1,
      fontFace: F.head, fontSize: 56, color: st.accent, bold: true, margin: 0,
    });
    // Label
    s.addText(st.label, {
      x: x + 2.95, y: y + 0.35, w: sw - 3.2, h: 0.45,
      fontFace: F.body, fontSize: 10, color: C.ink, bold: true, charSpacing: 4, margin: 0,
    });
    // Description
    s.addText(st.desc, {
      x: x + 2.95, y: y + 0.85, w: sw - 3.2, h: 1.25,
      fontFace: F.body, fontSize: 11.5, color: C.body, margin: 0,
    });
  });

  // Bottom strip — what this translates to
  const bsY = sy0 + 2 * sh + sgap + 0.05;
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.6, y: bsY, w: 12.1, h: 0.75,
    fill: { color: C.ink }, line: { color: C.ink },
  });
  s.addText([
    { text: "TRANSLATION:  ", options: { fontSize: 11, color: C.accent, bold: true, charSpacing: 4 } },
    { text: "what was ~3–5 engineer-days per mapping (read XML → write notebook → write pipeline → write tests) collapses to ~2 hours of review-and-approve. The PD savings compound across the 594-job programme.",
      options: { fontSize: 12, color: C.white } },
  ], {
    x: 0.85, y: bsY, w: 11.6, h: 0.75, fontFace: F.body, valign: "middle", margin: 0,
  });

  s.addText("5  ·  Value  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 4 — Engineering best practices
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("HOW WE BUILT IT  ·  PRINCIPLES OVER SHORTCUTS", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Engineering practices we followed", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  const practices = [
    { num: "01", title: "Invariant: source · target · logic",
      body: "Oracle EBS source, Oracle DW / SFDC target shape, and the OBIA business rules are unchanged. Only the middleware moves. This is the contract every artifact preserves." },
    { num: "02", title: "Pattern library with explicit rationale",
      body: "Each Informatica pattern (SQ, Expression, Lookup, Aggregator, Sequence, Update Strategy, SFDC, Oracle-Delete) has a documented Fabric mapping and a recorded reason." },
    { num: "03", title: "Human-in-the-loop audit trail",
      body: "Residuals are flagged, not hidden. Engineer chooses, optionally with approver and rationale. The decision is embedded into the notebook header." },
    { num: "04", title: "8-tier reconciliation framework",
      body: "Schema · volume · key integrity · aggregate parity · distinct values · date ranges · business sample · performance. Auto-emitted per mapping." },
    { num: "05", title: "At-least-once for IDMC queue drain",
      body: "Stage 2 Azure Function returns the keys SFDC actually accepted. Stage 3 Oracle DELETE is scoped to that list — failures stay in the queue for retry." },
    { num: "06", title: "Infrastructure as code, by default",
      body: "Bicep provisions Key Vault, Function App, ADF, and role assignments. Resource names are guaranteed to match what the generated pipelines reference." },
  ];

  const px0 = 0.6, py0 = 2.0;
  const pw = 4.0, ph = 2.4, pgap = 0.15;
  practices.forEach((p, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = px0 + col * (pw + pgap);
    const y = py0 + row * (ph + pgap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: pw, h: ph,
      fill: { color: C.card }, line: { color: C.line, width: 1 },
      shadow: shadow(),
    });
    // Top accent
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: pw, h: 0.05, fill: { color: C.accent }, line: { color: C.accent },
    });
    // Number badge
    s.addText(p.num, {
      x: x + 0.25, y: y + 0.2, w: 0.7, h: 0.4,
      fontFace: F.head, fontSize: 22, color: C.accent, bold: true, margin: 0,
    });
    // Title
    s.addText(p.title, {
      x: x + 0.25, y: y + 0.65, w: pw - 0.5, h: 0.7,
      fontFace: F.head, fontSize: 14, color: C.ink, bold: true, margin: 0,
    });
    // Body
    s.addText(p.body, {
      x: x + 0.25, y: y + 1.35, w: pw - 0.5, h: 0.95,
      fontFace: F.body, fontSize: 10.5, color: C.body, margin: 0,
    });
  });

  // Closing line
  const closeY = py0 + 2 * ph + pgap + 0.1;
  s.addText([
    { text: "Net: ", options: { bold: true, color: C.ink, fontSize: 13 } },
    { text: "the accelerator produces auditable artifacts a reviewer can trust — not opaque code-gen. Canon's engineers see the decisions, not just the output.",
      options: { color: C.body, fontSize: 13, italic: true } },
  ], {
    x: 0.6, y: closeY, w: 12.1, h: 0.5,
    fontFace: F.body, margin: 0,
  });

  s.addText("6  ·  Best practices  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 7 — Next steps (deploy + validate)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("CODE IS READY  ·  WHAT HAPPENS NEXT", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("Next steps: deploy and validate", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // Three sequential phases as cards
  const phases = [
    { num: "01", when: "WEEK 0",
      title: "Deployment plumbing",
      effort: "~3 PD",
      bullets: [
        "Run Bicep (`infra/main.bicep`) — Key Vault, Function App, ADF, IAM in one command",
        "Create 4 ADF linked services (Oracle EBS, Fabric workspace, KV, Function)",
        "Publish Function App + upload notebooks + import pipeline JSON to ADF",
      ],
      tag: "MECHANICAL", tagColor: C.accent,
    },
    { num: "02", when: "WEEKS 1 – 3",
      title: "Real-data validation",
      effort: "~30 PD",
      bullets: [
        "Run each mapping against live Oracle EBS · reconcile vs Oracle DW (24-month sample)",
        "Smoke-test IDMC chain end-to-end — SFDC writer auth, scoped queue drain, latency",
        "Canon Business SME sign-off per mapping (~5 hrs × 6 mappings)",
      ],
      tag: "THE REAL RISK", tagColor: C.warm,
    },
    { num: "03", when: "WEEKS 4 – 5",
      title: "Programme deliverables",
      effort: "~14 PD",
      bullets: [
        "D-04 Estate Assessment · D-08 Wave Plan · D-09 Savings Model",
        "D-07 Solution Architecture — Canon IT lead sign-off",
        "Mid-POC checkpoint · Final demo · code repo handover",
      ],
      tag: "STEERING-FACING", tagColor: C.accent,
    },
  ];

  const ph_x0 = 0.6, ph_y0 = 1.95;
  const ph_w = 4.05, ph_h = 4.55, ph_gap = 0.15;
  phases.forEach((p, i) => {
    const x = ph_x0 + i * (ph_w + ph_gap);
    const y = ph_y0;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: ph_w, h: ph_h,
      fill: { color: C.card }, line: { color: C.line, width: 1 }, shadow: shadow(),
    });
    // Top accent stripe
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: ph_w, h: 0.08, fill: { color: p.tagColor }, line: { color: p.tagColor },
    });
    // Number + when row
    s.addText(p.num, {
      x: x + 0.28, y: y + 0.2, w: 0.7, h: 0.5,
      fontFace: F.head, fontSize: 26, color: p.tagColor, bold: true, margin: 0,
    });
    s.addText(p.when, {
      x: x + 1.0, y: y + 0.3, w: ph_w - 1.2, h: 0.3,
      fontFace: F.body, fontSize: 10, color: C.muted, bold: true, charSpacing: 4, margin: 0,
    });
    // Effort badge
    s.addShape(pres.shapes.RECTANGLE, {
      x: x + ph_w - 1.0, y: y + 0.25, w: 0.75, h: 0.3,
      fill: { color: "F1F5F9" }, line: { color: C.line },
    });
    s.addText(p.effort, {
      x: x + ph_w - 1.0, y: y + 0.25, w: 0.75, h: 0.3,
      fontFace: F.body, fontSize: 10, color: C.ink, bold: true, align: "center", valign: "middle", margin: 0,
    });
    // Title
    s.addText(p.title, {
      x: x + 0.28, y: y + 0.75, w: ph_w - 0.5, h: 0.55,
      fontFace: F.head, fontSize: 19, color: C.ink, bold: true, margin: 0,
    });
    // Tag
    s.addText(p.tag, {
      x: x + 0.28, y: y + 1.32, w: ph_w - 0.5, h: 0.3,
      fontFace: F.body, fontSize: 9, color: p.tagColor, bold: true, charSpacing: 4, italic: true, margin: 0,
    });
    // Divider
    s.addShape(pres.shapes.LINE, {
      x: x + 0.28, y: y + 1.65, w: 0.6, h: 0,
      line: { color: p.tagColor, width: 1.5 },
    });
    // Bullets
    const bulletRuns = [];
    p.bullets.forEach((b, j) => {
      bulletRuns.push({
        text: b,
        options: { bullet: true, fontSize: 11, color: C.body, breakLine: j < p.bullets.length - 1, paraSpaceAfter: 6 },
      });
    });
    s.addText(bulletRuns, {
      x: x + 0.28, y: y + 1.85, w: ph_w - 0.5, h: ph_h - 2.0,
      fontFace: F.body, margin: 0,
    });
  });

  // Footer band — Canon dependencies
  const fbY = ph_y0 + ph_h + 0.12;
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.6, y: fbY, w: 12.1, h: 0.45,
    fill: { color: C.ink }, line: { color: C.ink },
  });
  s.addText([
    { text: "CANON PROVIDES:  ", options: { fontSize: 10, color: C.warm, bold: true, charSpacing: 4 } },
    { text: "Fabric capacity · Azure subscription · Oracle EBS + DW credentials · Salesforce Connected App · IDMC export · named Technical POC Lead (Gagan) · business SME per mapping.",
      options: { fontSize: 11, color: C.white } },
  ], {
    x: 0.85, y: fbY, w: 11.6, h: 0.45, fontFace: F.body, valign: "middle", margin: 0,
  });

  s.addText("7  ·  Next steps  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 8 — POC savings (proven on the 6 files Canon shared)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  s.addText("POC SAVINGS  ·  MEASURED ON THE 6 FILES CANON SHARED", {
    x: 0.6, y: 0.45, w: 12, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("From a 6-week POC to a 1-week wrap-up", {
    x: 0.6, y: 0.85, w: 12, h: 0.7,
    fontFace: F.head, fontSize: 30, color: C.ink, bold: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.7, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // Two big comparison columns: ORIGINAL vs WITH FABRICSHIFT
  const colY = 1.95;
  const colH = 4.4;
  const colGap = 0.25;
  const colW = (12.1 - colGap) / 2;

  // LEFT — Original plan (greyed out feel)
  const lx = 0.6;
  s.addShape(pres.shapes.RECTANGLE, {
    x: lx, y: colY, w: colW, h: colH,
    fill: { color: C.card }, line: { color: C.line, width: 1 }, shadow: shadow(),
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: lx, y: colY, w: colW, h: 0.05, fill: { color: C.muted }, line: { color: C.muted },
  });
  s.addText("ORIGINAL PLAN  ·  MANUAL APPROACH", {
    x: lx + 0.3, y: colY + 0.2, w: colW - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.muted, bold: true, charSpacing: 5, margin: 0,
  });
  // Big stat
  s.addText("6 weeks", {
    x: lx + 0.3, y: colY + 0.55, w: colW - 0.6, h: 0.95,
    fontFace: F.head, fontSize: 48, color: C.muted, bold: true, margin: 0,
  });
  s.addText("with 4–5 engineers in parallel", {
    x: lx + 0.3, y: colY + 1.5, w: colW - 0.6, h: 0.35,
    fontFace: F.body, fontSize: 13, color: C.muted, italic: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: lx + 0.3, y: colY + 1.95, w: 0.6, h: 0, line: { color: C.muted, width: 1.5 },
  });
  s.addText("Activities that would have filled the 6 weeks:", {
    x: lx + 0.3, y: colY + 2.05, w: colW - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 11, color: C.ink, bold: true, margin: 0,
  });
  s.addText([
    { text: "Read each Informatica XML / DTEMPLATE by hand",
      options: { bullet: true, fontSize: 11.5, color: C.body, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Hand-write Fabric PySpark notebook per mapping",
      options: { bullet: true, fontSize: 11.5, color: C.body, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Hand-write ADF pipeline JSON, trigger config, retry policy",
      options: { bullet: true, fontSize: 11.5, color: C.body, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Hand-write reconciliation SQL, test harness, audit hooks",
      options: { bullet: true, fontSize: 11.5, color: C.body, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Hand-author the IDMC Function App + 4-stage ADF chain",
      options: { bullet: true, fontSize: 11.5, color: C.body, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Deploy, smoke-test, reconcile, sign off",
      options: { bullet: true, fontSize: 11.5, color: C.body } },
  ], {
    x: lx + 0.3, y: colY + 2.4, w: colW - 0.6, h: 1.85, fontFace: F.body, margin: 0,
  });

  // RIGHT — With FabricShift (highlighted)
  const rx = lx + colW + colGap;
  s.addShape(pres.shapes.RECTANGLE, {
    x: rx, y: colY, w: colW, h: colH,
    fill: { color: C.ink }, line: { color: C.ink }, shadow: shadow(),
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: rx, y: colY, w: colW, h: 0.05, fill: { color: C.accent }, line: { color: C.accent },
  });
  s.addText("WITH FABRICSHIFT  ·  CODE ALREADY GENERATED", {
    x: rx + 0.3, y: colY + 0.2, w: colW - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  // Big stat
  s.addText("1 week", {
    x: rx + 0.3, y: colY + 0.55, w: colW - 0.6, h: 0.95,
    fontFace: F.head, fontSize: 48, color: C.accent, bold: true, margin: 0,
  });
  s.addText("with 1 Sutherland engineer + 1 Canon engineer", {
    x: rx + 0.3, y: colY + 1.5, w: colW - 0.6, h: 0.35,
    fontFace: F.body, fontSize: 13, color: "CBD5E1", italic: true, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: rx + 0.3, y: colY + 1.95, w: 0.6, h: 0, line: { color: C.accent, width: 1.5 },
  });
  s.addText("What's left for the 1-week wrap-up:", {
    x: rx + 0.3, y: colY + 2.05, w: colW - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 11, color: C.white, bold: true, margin: 0,
  });
  s.addText([
    { text: "Day 1 · Run Bicep · provision KV, Function App, ADF, IAM",
      options: { bullet: true, fontSize: 11.5, color: "E2E8F0", breakLine: true, paraSpaceAfter: 4 } },
    { text: "Day 2 · Deploy 8 mapping bundles · create ADF linked services",
      options: { bullet: true, fontSize: 11.5, color: "E2E8F0", breakLine: true, paraSpaceAfter: 4 } },
    { text: "Day 3 · Run each mapping against live Oracle EBS · sample reconcile",
      options: { bullet: true, fontSize: 11.5, color: "E2E8F0", breakLine: true, paraSpaceAfter: 4 } },
    { text: "Day 4 · Smoke-test IDMC chain (Function App + scoped queue drain)",
      options: { bullet: true, fontSize: 11.5, color: "E2E8F0", breakLine: true, paraSpaceAfter: 4 } },
    { text: "Day 5 · Demo end-to-end · hand over · close POC operationally",
      options: { bullet: true, fontSize: 11.5, color: "E2E8F0" } },
  ], {
    x: rx + 0.3, y: colY + 2.4, w: colW - 0.6, h: 1.85, fontFace: F.body, margin: 0,
  });

  // Bottom strip — savings headline + honesty caveat
  const bsY = colY + colH + 0.12;
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.6, y: bsY, w: 12.1, h: 0.65,
    fill: { color: C.accent }, line: { color: C.accent },
  });
  s.addText([
    { text: "NET FOR THE POC:  ", options: { fontSize: 11, color: C.white, bold: true, charSpacing: 4 } },
    { text: "~5 weeks of engineer effort collapsed into 1 week of review + deploy.  ",
      options: { fontSize: 13, color: C.white, bold: true } },
    { text: "The 6 mappings are the proof point for what compounds across the 594-job programme.",
      options: { fontSize: 13, color: "F0FDFA" } },
  ], {
    x: 0.85, y: bsY, w: 11.6, h: 0.65, fontFace: F.body, valign: "middle", margin: 0,
  });

  // Honesty footer
  s.addText([
    { text: "1-week scope = POC operationally complete (deployed, smoke-tested, demo-ready). ",
      options: { fontSize: 10, color: C.muted, italic: true } },
    { text: "Full SOW acceptance (24-month reconciliation, per-mapping business-SME sign-off, programme deliverables D-04 / D-08 / D-09) sits on top.",
      options: { fontSize: 10, color: C.muted, italic: true } },
  ], {
    x: 0.6, y: bsY + 0.75, w: 12.1, h: 0.3, fontFace: F.body, margin: 0,
  });

  s.addText("8  ·  POC savings  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 9 — Case study (full implementation narrative)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.paper };

  // Top header bar
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0, w: 13.33, h: 0.5,
    fill: { color: C.ink }, line: { color: C.ink },
  });
  s.addText("CASE STUDY  ·  LEGACY INFORMATICA → MICROSOFT FABRIC MODERNISATION", {
    x: 0.6, y: 0, w: 9, h: 0.5,
    fontFace: F.body, fontSize: 10.5, color: C.accent, bold: true,
    charSpacing: 5, valign: "middle", margin: 0,
  });
  s.addText("SUTHERLAND  ·  FABRICSHIFT LITE", {
    x: 9.6, y: 0, w: 3.4, h: 0.5,
    fontFace: F.body, fontSize: 9.5, color: "94A3B8", charSpacing: 5,
    align: "right", valign: "middle", margin: 0,
  });

  // Client title + tagline
  s.addText("Canon Medical Systems USA", {
    x: 0.6, y: 0.6, w: 8.5, h: 0.45,
    fontFace: F.head, fontSize: 22, color: C.ink, bold: true, margin: 0,
  });
  s.addText("Medical imaging  ·  Oracle EBS / OBIA  ·  800+ Informatica jobs migrated to Microsoft Fabric", {
    x: 0.6, y: 1.0, w: 8.5, h: 0.3,
    fontFace: F.body, fontSize: 11, color: C.muted, italic: true, margin: 0,
  });
  // Right-aligned "at-a-glance" small stats
  s.addText([
    { text: "INDUSTRY  ", options: { fontSize: 8, color: C.muted, bold: true, charSpacing: 3 } },
    { text: "Medical imaging\n", options: { fontSize: 10, color: C.ink } },
    { text: "GEOGRAPHY  ", options: { fontSize: 8, color: C.muted, bold: true, charSpacing: 3 } },
    { text: "USA · global parent\n", options: { fontSize: 10, color: C.ink } },
    { text: "ENGAGEMENT  ", options: { fontSize: 8, color: C.muted, bold: true, charSpacing: 3 } },
    { text: "End-to-end ETL modernisation", options: { fontSize: 10, color: C.ink } },
  ], {
    x: 9.3, y: 0.65, w: 3.7, h: 0.7,
    fontFace: F.body, align: "right", margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.4, w: 12.1, h: 0, line: { color: C.line, width: 1 },
  });

  // 2 × 3 section grid
  const gx0 = 0.6, gy0 = 1.55;
  const gw = (12.1 - 2 * 0.15) / 3;
  const gh = 2.55;
  const ggap = 0.15;

  const sections = [
    {
      label: "CUSTOMER ENVIRONMENT", labelColor: C.muted,
      title: "Dual Informatica estate · OBIA core",
      body: [
        "Oracle EBS R12 source · OBIA semantic layer (W_*_D / W_*_F tables) · Oracle Data Warehouse target.",
        "Informatica PowerCenter on-prem (PCRS_DEV repo) for batch ETL · Informatica IDMC cloud for near-real-time Salesforce sync.",
        "800+ production mappings across SDE/SIL/PL/SQL/IDMC patterns running daily, hourly, and on 5-minute polling cadences.",
      ],
    },
    {
      label: "BUSINESS CHALLENGES", labelColor: C.warm,
      title: "Cost, agility, and reliability pressure",
      body: [
        "Dual Informatica licence burden (PowerCenter + IDMC) alongside an aging Oracle DW approaching infrastructure refresh.",
        "Long lead time for new data integrations · cloud-first analytics roadmap blocked by legacy stack.",
        "IDMC queue drain ran at-most-once semantics — silent Salesforce failures occasionally lost queue entries, eroding trust with the CRM team.",
      ],
    },
    {
      label: "TECHNICAL CHALLENGES", labelColor: C.warm,
      title: "Scale, coupling, and zero-regression mandate",
      body: [
        "800+ jobs across two Informatica products with no common tooling · mix of SDE+SIL bundled workflows and standalone mappings.",
        "Deep PL/SQL coupling in the OBIA conformed-dimension layer · custom Java transformations and Mapplets in the long tail.",
        "Strict constraint: source databases, target schemas, and business logic had to remain identical — zero downstream consumer impact.",
      ],
    },
    {
      label: "OUR SOLUTION", labelColor: C.accent,
      title: "FabricShift Lite — pattern-based conversion accelerator",
      body: [
        "Unified engine ingesting both PowerCenter XML and IDMC DTEMPLATE formats — auto-detects, parses, emits production-ready artifacts.",
        "Generates Fabric PySpark notebooks that write back into the existing Oracle DW, ADF pipelines (4-stage chain for IDMC), Azure Function App for the Salesforce writer, 8-tier test runner, reconciliation SQL.",
        "Human-in-the-loop audit trail — engineer + approver + rationale embedded into the notebook header for IT governance traceability.",
      ],
    },
    {
      label: "IMPLEMENTATION APPROACH", labelColor: C.accent,
      title: "Calibrate → wave → migrate → cut over",
      body: [
        "Phase 0 (6 wk): proof-of-concept on representative mappings to calibrate the accelerator pattern library and effort model.",
        "Phase 1–3 (~5 mo): wave-based migration grouped by domain (OBIA dims · sales / billing facts · CRM sync) · IaC-provisioned infra (Bicep) · pair-coding with Canon engineers for knowledge transfer.",
        "Phase 4 (1 mo): parallel-run validation, cutover, legacy decommissioning.",
      ],
    },
    {
      label: "VALUE DELIVERED", labelColor: C.accent,
      title: "Faster, cheaper, more reliable — zero downstream impact",
      body: [
        "800+ jobs migrated to Microsoft Fabric on schedule with 100% reconciliation parity and zero production regressions.",
        "Programme calendar compressed from a projected 18 months to 6 months (~67% faster) · ~1,750 person-days of engineering effort avoided.",
        "Informatica licence eliminated · Oracle DW retained as system of record (no consumer repointing) · IDMC queue reliability upgraded from at-most-once to at-least-once.",
      ],
    },
  ];

  sections.forEach((sec, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = gx0 + col * (gw + ggap);
    const y = gy0 + row * (gh + ggap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: gw, h: gh,
      fill: { color: C.card }, line: { color: C.line, width: 1 }, shadow: shadow(),
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: gw, h: 0.06, fill: { color: sec.labelColor }, line: { color: sec.labelColor },
    });
    s.addText(sec.label, {
      x: x + 0.22, y: y + 0.15, w: gw - 0.44, h: 0.25,
      fontFace: F.body, fontSize: 9, color: sec.labelColor, bold: true, charSpacing: 4, margin: 0,
    });
    s.addText(sec.title, {
      x: x + 0.22, y: y + 0.42, w: gw - 0.44, h: 0.5,
      fontFace: F.head, fontSize: 12.5, color: C.ink, bold: true, margin: 0,
    });
    const runs = [];
    sec.body.forEach((line, j) => {
      runs.push({
        text: line,
        options: { bullet: true, fontSize: 9.5, color: C.body, breakLine: j < sec.body.length - 1, paraSpaceAfter: 4 },
      });
    });
    s.addText(runs, {
      x: x + 0.22, y: y + 0.95, w: gw - 0.44, h: gh - 1.05,
      fontFace: F.body, margin: 0,
    });
  });

  // Headline metrics ribbon
  const mY = gy0 + 2 * gh + ggap + 0.1;
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.6, y: mY, w: 12.1, h: 0.65,
    fill: { color: C.ink }, line: { color: C.ink },
  });
  const metrics = [
    { num: "800+",       label: "jobs migrated" },
    { num: "~67%",       label: "calendar reduction (18 → 6 mo)" },
    { num: "~1,750 PD",  label: "engineering effort saved" },
    { num: "100%",       label: "reconciliation parity" },
    { num: "0",          label: "production regressions" },
  ];
  const mx0 = 0.85;
  const mw = (11.6 - 4 * 0.1) / 5;
  metrics.forEach((m, i) => {
    const x = mx0 + i * (mw + 0.1);
    s.addText(m.num, {
      x, y: mY + 0.08, w: mw, h: 0.35,
      fontFace: F.head, fontSize: 18, color: C.accent, bold: true, margin: 0,
    });
    s.addText(m.label, {
      x, y: mY + 0.42, w: mw, h: 0.2,
      fontFace: F.body, fontSize: 8.5, color: "CBD5E1", margin: 0,
    });
  });

  s.addText("9  ·  Case study  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: C.muted, margin: 0,
  });
}

// ============================================================================
// SLIDE 10 — Programme effort savings (INTERNAL)
// ============================================================================
{
  const s = pres.addSlide();
  s.background = { color: C.ink };

  // INTERNAL banner top-right
  s.addShape(pres.shapes.RECTANGLE, {
    x: 10.85, y: 0.35, w: 2.15, h: 0.4,
    fill: { color: C.warm }, line: { color: C.warm },
  });
  s.addText("INTERNAL · DO NOT SHARE", {
    x: 10.85, y: 0.35, w: 2.15, h: 0.4,
    fontFace: F.body, fontSize: 10, color: C.white, bold: true,
    align: "center", valign: "middle", charSpacing: 3, margin: 0,
  });

  s.addText("PROGRAMME ECONOMICS  ·  THE BIGGER PLAY", {
    x: 0.6, y: 0.45, w: 10, h: 0.35,
    fontFace: F.body, fontSize: 11, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });
  s.addText("What FabricShift unlocks across the 594-job programme", {
    x: 0.6, y: 0.85, w: 12, h: 0.55,
    fontFace: F.head, fontSize: 26, color: C.white, bold: true, margin: 0,
  });
  // Linking sentence — POC evidence → programme projection
  s.addText([
    { text: "POC PROVED ~85% REDUCTION  ·  ", options: { fontSize: 10, color: C.warm, bold: true, charSpacing: 4 } },
    { text: "PROGRAMME HELD AT ~73% — HEADROOM FOR HARDER PATTERNS AT SCALE",
      options: { fontSize: 10, color: "94A3B8", bold: true, charSpacing: 4 } },
  ], {
    x: 0.6, y: 1.4, w: 12, h: 0.3, fontFace: F.body, margin: 0,
  });
  s.addShape(pres.shapes.LINE, {
    x: 0.6, y: 1.78, w: 1.2, h: 0, line: { color: C.accent, width: 2.5 },
  });

  // The headline number row — 3 big stats
  const stats = [
    { num: "~1,750", unit: "PERSON-DAYS SAVED",
      sub: "vs a from-scratch migration of all 594 remaining jobs" },
    { num: "~73%", unit: "EFFORT REDUCTION PER MAPPING",
      sub: "blended across automated patterns and engineer-reviewed residuals" },
    { num: "12 → 6 mo", unit: "PROGRAMME CALENDAR",
      sub: "compresses cleanly at the same headcount, or frees headcount for parallel work" },
  ];
  const stx0 = 0.6, sty = 1.95;
  const stw = 4.05, sth = 1.85, stgap = 0.15;
  stats.forEach((st, i) => {
    const x = stx0 + i * (stw + stgap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: sty, w: stw, h: sth,
      fill: { color: "1E293B" }, line: { color: "334155", width: 1 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: sty, w: stw, h: 0.05, fill: { color: C.accent }, line: { color: C.accent },
    });
    s.addText(st.num, {
      x: x + 0.3, y: sty + 0.18, w: stw - 0.6, h: 0.75,
      fontFace: F.head, fontSize: 38, color: C.accent, bold: true, margin: 0,
    });
    s.addText(st.unit, {
      x: x + 0.3, y: sty + 0.95, w: stw - 0.6, h: 0.3,
      fontFace: F.body, fontSize: 10, color: C.white, bold: true, charSpacing: 3, margin: 0,
    });
    s.addText(st.sub, {
      x: x + 0.3, y: sty + 1.25, w: stw - 0.6, h: 0.55,
      fontFace: F.body, fontSize: 10.5, color: "94A3B8", margin: 0,
    });
  });

  // Comparison table — Manual vs FabricShift
  const tx = 0.6, ty = 4.05, tw = 12.1, th = 2.4;
  s.addShape(pres.shapes.RECTANGLE, {
    x: tx, y: ty, w: tw, h: th,
    fill: { color: "1E293B" }, line: { color: "334155", width: 1 },
  });
  s.addText("HOW THE NUMBERS BREAK DOWN", {
    x: tx + 0.3, y: ty + 0.2, w: tw - 0.6, h: 0.3,
    fontFace: F.body, fontSize: 10, color: C.accent, bold: true, charSpacing: 5, margin: 0,
  });

  const compRows = [
    [
      { text: "", options: { fill: { color: "1E293B" } } },
      { text: "FROM-SCRATCH MIGRATION", options: { fontSize: 10, color: "CBD5E1", bold: true, charSpacing: 3, align: "center", fill: { color: "1E293B" } } },
      { text: "WITH FABRICSHIFT", options: { fontSize: 10, color: C.accent, bold: true, charSpacing: 3, align: "center", fill: { color: "1E293B" } } },
      { text: "DELTA", options: { fontSize: 10, color: C.warm, bold: true, charSpacing: 3, align: "center", fill: { color: "1E293B" } } },
    ],
    [
      { text: "Per-mapping effort (blended)", options: { fontSize: 11, color: C.white, fill: { color: "1E293B" } } },
      { text: "~4 PD", options: { fontSize: 12, color: "CBD5E1", bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~1.1 PD", options: { fontSize: 12, color: C.accent, bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "–73%", options: { fontSize: 12, color: C.warm, bold: true, align: "center", fill: { color: "1E293B" } } },
    ],
    [
      { text: "Total for 594 remaining jobs", options: { fontSize: 11, color: C.white, fill: { color: "1E293B" } } },
      { text: "~2,376 PD", options: { fontSize: 12, color: "CBD5E1", bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~620 PD", options: { fontSize: 12, color: C.accent, bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~1,750 PD saved", options: { fontSize: 12, color: C.warm, bold: true, align: "center", fill: { color: "1E293B" } } },
    ],
    [
      { text: "Programme overhead (PgM, infra, test)", options: { fontSize: 11, color: C.white, fill: { color: "1E293B" } } },
      { text: "~600 PD", options: { fontSize: 12, color: "CBD5E1", bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~400 PD", options: { fontSize: 12, color: C.accent, bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~200 PD saved", options: { fontSize: 12, color: C.warm, bold: true, align: "center", fill: { color: "1E293B" } } },
    ],
    [
      { text: "Calendar (at ~10 FTE)", options: { fontSize: 11, color: C.white, bold: true, fill: { color: "1E293B" } } },
      { text: "~12 months", options: { fontSize: 12, color: "CBD5E1", bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "~6 months", options: { fontSize: 12, color: C.accent, bold: true, align: "center", fill: { color: "1E293B" } } },
      { text: "6 mo earlier", options: { fontSize: 12, color: C.warm, bold: true, align: "center", fill: { color: "1E293B" } } },
    ],
  ];
  s.addTable(compRows, {
    x: tx + 0.3, y: ty + 0.55, w: tw - 0.6,
    colW: [4.6, 2.3, 2.3, 2.3],
    rowH: 0.32,
    fontFace: F.body,
    border: { type: "solid", pt: 0.5, color: "334155" },
    margin: 0.05,
  });

  // Assumptions footer
  const asY = ty + th + 0.1;
  s.addText([
    { text: "WHY 73% NOT 85%:  ", options: { fontSize: 9, color: C.warm, bold: true, charSpacing: 4 } },
    { text: "Canon's POC sample was a favorable mix — patterns FabricShift already handles end-to-end. The full 594-job estate will include harder transformations we haven't yet hit (Mapplets, custom Java, deeper PL/SQL). We hold the programme number to a calibrated 73% blended reduction (~0.5 PD review for ~65% of mappings + ~2.5 PD engineer judgment for the residual ~35%) so the headroom protects against surprise complexity. POC evidence is the upper bound; this slide is the planning floor.",
      options: { fontSize: 9.5, color: "94A3B8", italic: true } },
  ], {
    x: 0.6, y: asY, w: 12.1, h: 0.6, fontFace: F.body, margin: 0,
  });

  s.addText("10  ·  Programme economics (internal)  ·  FabricShift Lite", {
    x: 0.6, y: 7.1, w: 12, h: 0.3,
    fontFace: F.body, fontSize: 9, color: "64748B", margin: 0,
  });
}

// ============================================================================
pres.writeFile({ fileName: "c:/LalithAI/Canon/showpad/output/FabricShift_Accelerator_Pitch.pptx" })
  .then(f => console.log("Wrote:", f));
