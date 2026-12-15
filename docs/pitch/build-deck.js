const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/Users/kadencarr/.claude/skills/synced/f48b3cf0-034a-449b-ad85-3d8e19c01759_d6e06041-4320-47dd-b444-5d3be7538447/pptx/scripts/apply_theme.js");

// QWELL brand (brand/BRAND.md): ink, quiet surface, accent pink, GREATER glow tints.
const THEME = {
  name: "QWELL Porchlight",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "24212B", lt1: "FFFFFF", dk2: "4A4552", lt2: "F5F1EC",
    accent1: "E44B7E", accent2: "B8325F", accent3: "FFDC94", accent4: "D5AFE2",
    accent5: "FAC1AC", accent6: "34303D", hlink: "B8325F", folHlink: "4A4552",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Porchlight by QWELL";
pres.author = "HackathonTeamQwell";
pres.company = "QWELL Community Foundation";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const W = 13.333, M = 0.65, CW = W - 2 * M;
const CARD = "FBF9F6"; // card tint on the quiet surface

// ---- Layouts --------------------------------------------------------------
const footer = (dark) => ([
  { text: { text: "Porchlight by QWELL", options: { x: M, y: 7.0, w: 5, h: 0.3, fontSize: 10, bold: true, color: dark ? C.background2 : C.text2, margin: 0 } } },
]);
pres.defineSlideMaster({
  title: "COVER",
  background: { path: "glow.png" },
  objects: [
    { image: { path: "qwell-logo.png", x: M, y: 0.55, w: 0.75, h: 0.74, altText: "QWELL logo" } },
    { text: { text: "QWELL Community Foundation", options: { x: M + 0.95, y: 0.7, w: 6, h: 0.45, fontSize: 18, bold: true, color: C.text1, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 3.0, w: CW, h: 1.4, fontSize: 66, bold: true, color: C.text1, margin: 0, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.5, w: 10, h: 0.8, fontSize: 26, color: C.text1, margin: 0, align: "left" }, text: "" } },
  ],
});
for (const [name, bg, dark] of [["LIGHT", C.background2, false], ["DARK", C.text1, true], ["ACCENT", C.accent1, false]]) {
  pres.defineSlideMaster({
    title: name,
    background: { color: bg },
    objects: [
      { placeholder: { options: { name: "eyebrow", type: "body", x: M, y: 0.45, w: CW, h: 0.35, fontSize: 13, bold: true, charSpacing: 3,
          color: dark ? C.accent3 : (name === "ACCENT" ? C.text1 : C.accent2), margin: 0, align: "left" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.85, w: CW, h: 1.0, fontSize: 36, bold: true,
          color: dark ? C.background2 : C.text1, margin: 0, valign: "top", align: "left" }, text: "" } },
      ...footer(dark),
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: dark ? C.background2 : (name === "ACCENT" ? C.text1 : C.text2), align: "right" },
  });
}

// ---- Helpers ---------------------------------------------------------------
function card(slide, x, y, w, h, fill, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.18, objectName: name });
}
function head(slide, eyebrow, title) {
  slide.addText(eyebrow.toUpperCase(), { placeholder: "eyebrow" });
  slide.addText(title, { placeholder: "title" });
}
function cards3(slide, top, items, opts = {}) {
  const gap = 0.35, w = (CW - 2 * gap) / 3, h = opts.h || 3.0;
  items.forEach((it, i) => {
    const x = M + i * (w + gap);
    card(slide, x, top, w, h, opts.fill || CARD, `card-${i + 1}`);
    slide.addText([
      { text: it.k.toUpperCase(), options: { fontSize: 12, bold: true, charSpacing: 2, color: opts.kColor || C.accent2, breakLine: true } },
      ...(it.h ? [{ text: it.h, options: { fontSize: 20, bold: true, color: opts.hColor || C.text1, breakLine: true, paraSpaceBefore: 6 } }] : []),
      { text: it.p, options: { fontSize: 15, color: opts.pColor || C.text2, paraSpaceBefore: 8 } },
    ], { x: x + 0.3, y: top + 0.3, w: w - 0.6, h: h - 0.6, valign: "top", margin: 0, isTextBox: true, objectName: `card-${i + 1}-text` });
  });
}
function stats3(slide, top, items, dark) {
  const gap = 0.35, w = (CW - 2 * gap) / 3, h = 2.9;
  items.forEach((it, i) => {
    const x = M + i * (w + gap);
    card(slide, x, top, w, h, dark ? C.accent6 : CARD, `stat-${i + 1}`);
    slide.addText([
      { text: it.big, options: { fontSize: 60, bold: true, color: dark ? C.accent3 : C.text1 } },
      { text: it.unit ? " " + it.unit : "", options: { fontSize: 24, bold: true, color: dark ? C.accent3 : C.text1, breakLine: true } },
      { text: it.p, options: { fontSize: 15, color: dark ? C.background2 : C.text2, paraSpaceBefore: 10 } },
    ], { x: x + 0.3, y: top + 0.3, w: w - 0.6, h: h - 0.6, valign: "top", margin: 0, isTextBox: true, objectName: `stat-${i + 1}-text` });
  });
}

// ---- 1. Cover ----------------------------------------------------------------
pres.addSection({ title: "Why" });
let s = pres.addSlide({ masterName: "COVER", sectionTitle: "Why" });
s.addText([{ text: "Porchlight " }, { text: "by QWELL", options: { color: C.accent2 } }], { placeholder: "title" });
s.addText("We leave the light on for everyone who offers to help.", { placeholder: "body" });
s.addText("QWELL × Claude Code Impact Lab · Track 1: Modern Organization Operations · December 14, 2026",
  { x: M, y: 6.6, w: CW, h: 0.4, fontSize: 13, bold: true, color: C.text1, margin: 0, isTextBox: true });
s.addNotes("Porchlight is an always-on welcome desk for QWELL’s volunteers. Every person who offers to help gets a welcome, a task that fits, and a reason to come back, even when nobody’s on shift.");

// ---- 2. Problem ----------------------------------------------------------------
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Why" });
head(s, "The problem", "Generous people offer to help, and nobody’s on shift to answer");
stats3(s, 2.55, [
  { big: "65", unit: "of 84", p: "people in QWELL’s volunteer pipeline have never contributed" },
  { big: "14", p: "website signups never got a reply at all" },
  { big: "11", unit: "days", p: "median wait for the people who did get a first task" },
]);
s.addText("Source: QWELL Impact Lab pack data as of December 13, 2026 (fictional records modeled on QWELL’s pipeline).",
  { x: M, y: 5.7, w: CW, h: 0.4, fontSize: 11, color: C.text2, margin: 0, isTextBox: true });
s.addNotes("Clayton, QWELL’s Executive Director: “Someone signs up on QWELL’s website to volunteer. Without anyone dedicated to placing them, that generous person is never activated.”");

// ---- 3. Idea ----------------------------------------------------------------
pres.addSection({ title: "What" });
s = pres.addSlide({ masterName: "ACCENT", sectionTitle: "What" });
head(s, "The idea", "Porchlight is an always-on welcome desk");
cards3(s, 2.15, [
  { k: "Welcome", h: "Everyone hears back", p: "The moment someone signs up, by web or text, Porchlight drafts a personal welcome by name, in QWELL’s voice." },
  { k: "Fit", h: "A first task that suits them", p: "Matched to their skills, minutes per week and access needs, with the reason it fits written out." },
  { k: "Return", h: "A reason to come back", p: "When a task is done: a thank-you for exactly that, and a next step sized to the time they have now." },
], { h: 3.2 });
s.addText("Porchlight drafts. A person approves. Even when the ops lead is off shift.",
  { x: M, y: 5.75, w: CW, h: 0.6, fontSize: 24, bold: true, color: C.text1, margin: 0, isTextBox: true });
s.addNotes("The three promises answer the brief’s question: a personal welcome, a first task that fits, and a reason to come back, even when the operations lead is off shift.");

// ---- 4. How it works ----------------------------------------------------------------
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "What" });
head(s, "How it works", "Every way in runs through one pipeline");
const inX = M, inW = 2.9, coreX = M + inW + 0.75, coreW = 4.6, outX = coreX + coreW + 0.75, outW = W - M - outX;
[["Front door", "web signup"], ["Text us", "SMS, Twilio-ready"], ["Gift log", "donation notices"]].forEach(([a, b], i) => {
  const y = 2.2 + i * 1.15;
  card(s, inX, y, inW, 0.95, CARD, `in-${i + 1}`);
  s.addText([{ text: a, options: { bold: true, fontSize: 17, color: C.text1, breakLine: true } }, { text: b, options: { fontSize: 13, color: C.text2 } }],
    { x: inX + 0.25, y, w: inW - 0.5, h: 0.95, valign: "middle", margin: 0, isTextBox: true });
});
card(s, coreX, 2.2, coreW, 3.25, C.text1, "core");
s.addText([
  { text: "POST /v1/inbound", options: { bold: true, fontSize: 18, color: C.background2, breakLine: true } },
  ...["Crisis screen first: straight to a person", "STOP: opt out of everything", "Find the person (email or phone)", "Route: signup, message or gift", "Remember: less time, paused purposes"]
    .map((t, i, a) => ({ text: t, options: { fontSize: 14, color: C.accent4, bullet: { type: "number" }, paraSpaceBefore: 6, breakLine: i < a.length - 1 } })),
], { x: coreX + 0.3, y: 2.4, w: coreW - 0.6, h: 2.85, valign: "top", margin: 0, isTextBox: true });
[["PostgreSQL", "people, consent, messages, gifts"], ["Ops desk", "for the QWELL team"], ["My Porchlight", "for each volunteer"]].forEach(([a, b], i) => {
  const y = 2.2 + i * 1.15;
  card(s, outX, y, outW, 0.95, CARD, `out-${i + 1}`);
  s.addText([{ text: a, options: { bold: true, fontSize: 17, color: C.text1, breakLine: true } }, { text: b, options: { fontSize: 13, color: C.text2 } }],
    { x: outX + 0.25, y, w: outW - 0.5, h: 0.95, valign: "middle", margin: 0, isTextBox: true });
});
for (const x of [inX + inW + 0.12, coreX + coreW + 0.12]) {
  s.addShape(pres.shapes.RIGHT_ARROW, { x, y: 3.55, w: 0.5, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "arrow" });
}
s.addText("FastAPI + PostgreSQL · matching and parsing run locally, with no AI calls · a new channel is about 20 lines",
  { x: M, y: 5.85, w: CW, h: 0.4, fontSize: 13, color: C.text2, margin: 0, isTextBox: true });
s.addNotes("One central endpoint means the safety rules are written once and apply to every channel. Adding email or a real phone line in January is a small adapter.");

// ---- 5. Light the porch ----------------------------------------------------------------
pres.addSection({ title: "Proof" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Proof" });
head(s, "Light the porch", "One click sorts QWELL’s 70 signups in 0.2 seconds");
const hdr = (t) => ({ text: t, options: { bold: true, fontSize: 13, color: C.text2, fill: { color: C.background2 } } });
const rows = [
  ["Drafted 12 personal welcomes, each with a first task that fits", "14 signups that never heard back"],
  ["Merged two records into one person", "SU-0009 and SU-0038: same email, different capitals"],
  ["Drafted no volunteer asks", "SU-0023 paused until January; 2 people withdrew"],
  ["Sent to a person: needs a step-free site", "SU-0031, a wheelchair user"],
  ["Routed to the CRO as a partner lead", "SU-0044, a shop owner"],
  ["Flagged for a reply in Spanish", "SU-0047, who wrote in Spanish"],
];
s.addTable([[hdr("What Porchlight did"), hdr("The case it caught")],
  ...rows.map(([a, b]) => [{ text: a, options: { fontSize: 15, color: C.text1, bold: true } }, { text: b, options: { fontSize: 15, color: C.text2 } }])],
  { x: M, y: 2.1, w: CW, colW: [6.4, CW - 6.4], border: { type: "solid", pt: 0.75, color: "E6E0D9" }, fill: { color: CARD }, margin: [0.1, 0.15, 0.1, 0.15], rowH: 0.52 });
s.addNotes("Demo: Ops desk, then Light the porch. Every row is one of the planted cases in the pack’s data. The welcomes are drafts; a person approves each one.");

// ---- 6. Alex ----------------------------------------------------------------
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Proof" });
head(s, "Alex’s weeks (fictional member, they/them)", "Porchlight remembers what Alex said");
const steps = [
  ["Signs up", "Editing, about 40 minutes a week", "Welcome drafted at once: proofread the newsletter, 30 minutes, from home"],
  ["A person approves", "The offer is recorded in the outbox", "It shows up in Alex’s My Porchlight"],
  ["New job", "“Only 15 minutes a week now”", "Time updated; 30-minute tasks are marked as too long"],
  ["Pause appeals", "“Pause fundraising, keep the updates”", "Fundraising paused; program updates stay on"],
  ["Task done", "Proofread finished", "Thank-you drafted: no pressure, a small task saved for next month"],
];
const sg = 0.22, sw = (CW - 4 * sg) / 5;
steps.forEach(([when, said, does], i) => {
  const x = M + i * (sw + sg);
  card(s, x, 2.3, sw, 3.4, CARD, `step-${i + 1}`);
  s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 2.5, w: 0.5, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `step-${i + 1}-dot` });
  s.addText(String(i + 1), { x: x + 0.25, y: 2.5, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addText([
    { text: when, options: { fontSize: 15, bold: true, color: C.accent2, breakLine: true } },
    { text: said, options: { fontSize: 13, color: C.text1, paraSpaceBefore: 6, breakLine: true } },
    { text: does, options: { fontSize: 13, color: C.text2, paraSpaceBefore: 8 } },
  ], { x: x + 0.25, y: 3.15, w: sw - 0.5, h: 2.4, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("The judges’ test from the brief: does the system remember what Alex said, change its behavior, and spare Clayton from managing every interaction?");

// ---- 7. Dashboards ----------------------------------------------------------------
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Proof" });
head(s, "Two dashboards, one database", "The team sees what needs them. Volunteers see what’s theirs.");
const half = (CW - 0.35) / 2;
[["Ops desk · QWELL team", ["The porch report for Clayton: pipeline counts, what’s urgent, the next action", "A review queue sorted for a person, crisis first", "Drafts to approve, with the reason each was written"]],
 ["My Porchlight · volunteers", ["Messages QWELL sent them, tasks done, and their time each week", "Their own choice for each kind of message: yes, pause, or no thanks", "Changes reach the Ops desk at once"]]].forEach(([k, lines], i) => {
  const x = M + i * (half + 0.35);
  card(s, x, 2.3, half, 3.5, C.accent6, `dash-${i + 1}`);
  s.addText([
    { text: k.toUpperCase(), options: { fontSize: 13, bold: true, charSpacing: 2, color: C.accent3, breakLine: true } },
    ...lines.map((t, j) => ({ text: t, options: { fontSize: 17, color: C.background2, bullet: true, paraSpaceBefore: 12, breakLine: j < lines.length - 1 } })),
  ], { x: x + 0.35, y: 2.6, w: half - 0.7, h: 3.0, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("Demo: Front door, sign up as Alex, then Go to My Porchlight. Approve the welcome in the Ops desk and it appears in Alex’s dashboard.");

// ---- 8. People decide ----------------------------------------------------------------
pres.addSection({ title: "Trust and cost" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Trust and cost" });
head(s, "People decide", "Porchlight drafts. People make the calls.");
cards3(s, 2.2, [
  { k: "Crisis", h: "Straight to a person", p: "Crisis language is screened before anything else. It goes urgent to the top of the queue with 988, Trevor Project and Trans Lifeline, and gets no automated reply." },
  { k: "Approval", h: "Nothing goes out alone", p: "Every message waits for a named person. Tonight, approved messages are recorded in the outbox and never delivered." },
  { k: "Consent", h: "Per purpose, checked twice", p: "Pausing fundraising never stops program updates. STOP opts out of everything. The outbox refuses anyone who said no." },
], { h: 3.4 });
s.addNotes("Also sent to a person, never automated: access needs, business partners for the CRO, replies in another language, duplicate gifts and anything the system isn’t sure about.");

// ---- 9. Measures ----------------------------------------------------------------
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Trust and cost" });
head(s, "What changes", "From days to seconds, for $0 a month");
stats3(s, 2.4, [
  { big: "0.1", unit: "sec", p: "from signup to a drafted welcome with a first task, against a median of 11 days today" },
  { big: "~10", unit: "min", p: "of leadership time per 10 signups to approve drafts, against QWELL’s estimate of 150" },
  { big: "$0", p: "a month in AI: matching, parsing and sorting run locally, on a laptop with Postgres" },
], true);
s.addText("0.1 seconds is measured in our demo run (13 welcomes). Leadership minutes are planning estimates, to be measured in a January pilot.",
  { x: M, y: 5.6, w: CW, h: 0.4, fontSize: 11, color: C.accent4, margin: 0, isTextBox: true });
s.addNotes("The brief asks teams to report time to first useful action and leadership minutes per ten signups. Both are on the porch report in the Ops desk.");

// ---- 10. Next ----------------------------------------------------------------
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "Trust and cost" });
s.background = { path: "glow.png" };
head(s, "January, and beyond QWELL", "Ready to switch on");
cards3(s, 2.0, [
  { k: "A real phone line", p: "The Twilio webhook is built and tested. QWELL buys a number, about $1.15 a month plus about $0.01 per text, and approved replies go out through it." },
  { k: "Owner and backup", p: "The General Operations Lead owns it; the Executive Director backs up. Weekly: clear the queue, export gifts, back up the database." },
  { k: "Any small nonprofit", p: "Food banks, shelters, mutual-aid groups: anywhere with more willing people than staff." },
], { h: 2.6 });
s.addText("Porchlight, by QWELL. We leave the light on for everyone who offers to help.",
  { x: M, y: 4.95, w: CW, h: 0.9, fontSize: 24, bold: true, color: C.text1, margin: 0, isTextBox: true });
s.addText("github.com/jupiter-alchemist/HackathonTeamQwell · MIT License · all data fictional",
  { x: M, y: 6.05, w: CW, h: 0.4, fontSize: 13, color: C.text1, margin: 0, isTextBox: true });
s.addNotes("Close: every person who offers to help QWELL gets a welcome, a task that fits, and a reason to come back, even when nobody’s on shift.");

(async () => {
  await pres.writeFile({ fileName: "Porchlight-by-QWELL.pptx" });
  await applyTheme("Porchlight-by-QWELL.pptx", THEME);
  console.log("written");
})();
