// build_ppt.js - presentation for Project 7: AI Resume Screener (Python + Gen AI)
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.join(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "key_results.json")));
const IMG = f => path.join(ROOT, "images", f);
const OUT = path.join(ROOT, "presentation", "AI_Resume_Screener_Presentation.pptx");
fs.mkdirSync(path.dirname(OUT), { recursive: true });

const THEME = {
  name: "Teal Talent", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1E293B", lt1: "FFFFFF", dk2: "0B3B3C", lt2: "EEF6F5",
    accent1: "0F766E", accent2: "E4572E", accent3: "F3A712", accent4: "7C8A99", accent5: "BFE3DF", accent6: "1E293B",
    hlink: "1C6FB5", folHlink: "6B4E9B" },
};
const HEAD = "Cambria";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "AI Resume Screener"; pres.author = "Data Analytics Portfolio";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Title Dark", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 7.8, h: 1.8, fontSize: 44, bold: true, color: C.background1, fontFace: HEAD, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 7.8, h: 1.2, fontSize: 19, color: C.accent5, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, fontFace: HEAD, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Project 7 · AI Resume Screener · Python + Generative AI (Claude)", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent4, align: "right" },
});
pres.defineSlideMaster({
  title: "Closing Dark", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.background1, fontFace: HEAD, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});

const chartBase = () => ({
  catAxisLabelColor: "1E293B", valAxisLabelColor: "7C8A99", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 12, dataLabelColor: "1E293B",
  valGridLine: { color: "E2E8F0", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false, showTitle: true,
  titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: "1E293B",
});
function card(slide, x, y, w, h, head, lines, name, size = 15, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill || C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: name + " card" });
  slide.addText([{ text: head, options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
    ...lines.map((t, i) => ({ text: t, options: { bullet: true, fontSize: size, color: C.text1, paraSpaceBefore: 8, breakLine: i < lines.length - 1 } }))],
  { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: h - 0.4, valign: "top", isTextBox: true, objectName: name + " text" });
}
function badge(slide, x, y, label, fill, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.55, h: 0.55, fill: { color: fill }, line: { type: "none" }, objectName: name });
  slide.addText(String(label), { x, y, w: 0.55, h: 0.55, align: "center", valign: "middle", bold: true, fontSize: 15, color: C.background1, margin: 0, isTextBox: true });
}
const EV = R.evaluation, kw = EV[0], tf = EV[1], ai = EV[2];

// 1 title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "Title Dark", sectionTitle: "Introduction" });
s.addText("AI Resume Screener", { placeholder: "title" });
s.addText("Python + Generative AI (Anthropic Claude)  ·  structured output, evidence-based scoring, responsible AI  ·  Portfolio Project 7", { placeholder: "body" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.3, y: 1.9, w: 3.4, h: 3.4, fill: { color: "155E5A" }, line: { type: "none" }, rectRadius: 0.15, objectName: "hero" });
s.addText([{ text: "200 resumes", options: { fontSize: 26, bold: true, color: C.background1, fontFace: HEAD, breakLine: true } },
  { text: "20 hours by hand", options: { fontSize: 16, color: C.accent5, breakLine: true } }, { text: " ", options: { fontSize: 12, breakLine: true } },
  { text: "~15 minutes", options: { fontSize: 26, bold: true, color: C.accent3, fontFace: HEAD, breakLine: true } },
  { text: "with the AI screener + human review", options: { fontSize: 16, color: C.accent5 } }],
{ x: 9.5, y: 2.1, w: 3.0, h: 3.0, align: "center", valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Recruiters drown in resumes. This project builds an LLM screener that reads like a recruiter, explains itself, and keeps a human in the loop.");

// 2 problem
s = pres.addSlide({ masterName: "Content", sectionTitle: "Introduction" });
s.addText("Keyword filters reward copy-paste, not skill", { placeholder: "title" });
[["6 min", "per resume, manual first read", C.text2], ["200+", "applications per opening", C.text2], ["Easy to game", "paste the JD's keywords into a skills list", C.accent2]].forEach(([n, l, col], i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.55, w: 3.8, h: 1.8, fill: { color: C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "pain " + i });
  s.addText(n, { x: x + 0.25, y: 1.7, w: 3.3, h: 0.85, fontSize: 34, bold: true, color: col, fontFace: HEAD, margin: 0, isTextBox: true });
  s.addText(l, { x: x + 0.25, y: 2.55, w: 3.3, h: 0.6, fontSize: 15, color: C.text1, margin: 0, isTextBox: true });
});
card(s, 0.6, 3.65, 5.9, 3.05, "What goes wrong today", ["Keyword stuffers pass ATS filters", "Strong candidates who describe work in their own words get filtered out", "No explanation of why someone was rejected"], "wrong");
card(s, 6.8, 3.65, 5.9, 3.05, "What the AI screener does", ["Reads every resume against the job's must-haves", "Counts a skill only with evidence from real work", "Explains each score, writes interview questions, flags doubtful cases for a human"], "does", 15, "E6F4F1");
s.addNotes("The core insight: what a candidate did matters more than which keywords they listed.");

// 3 architecture
pres.addSection({ title: "How it works" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("A four-step LLM pipeline with structured output", { placeholder: "title" });
const steps = [["Parse", "PDF · DOCX · TXT\nto plain text", "pypdf, python-docx"], ["Mask PII", "Name, email, phone\nremoved", "regex, before any API call"],
  ["Extract", "Skills + evidence\nstrength, years", "Claude Haiku, JSON schema"], ["Judge", "Rubric score, per-skill\nevidence, gaps", "Claude Sonnet, JSON schema"],
  ["Rank & explain", "Hybrid score, skill\nmatrix, questions", "Excel + Markdown + app"]];
steps.forEach(([h, d, t], i) => {
  const x = 0.6 + i * 2.5;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.7, w: 2.2, h: 2.5, fill: { color: i === 3 ? C.accent1 : C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "pipe " + i });
  s.addText([{ text: h, options: { bold: true, fontSize: 18, color: i === 3 ? C.background1 : C.text2, breakLine: true } },
    { text: d, options: { fontSize: 14, color: i === 3 ? C.background1 : C.text1, breakLine: true } },
    { text: t, options: { fontSize: 12, italic: true, color: i === 3 ? C.accent5 : C.accent4 } }],
  { x: x + 0.15, y: 1.85, w: 1.9, h: 2.2, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 6 });
  if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.23, y: 2.8, w: 0.25, h: 0.3, fill: { color: C.accent4 }, line: { type: "none" }, objectName: "arrow " + i });
});
card(s, 0.6, 4.55, 5.9, 2.15, "Hybrid final score", ["50% LLM rubric score + 50% evidence-coverage score computed in code", "Disagreement > 25 pts or red flags → ⚠ human check"], "hybrid", 14);
card(s, 6.8, 4.55, 5.9, 2.15, "Built to be cheap and repeatable", ["Temperature 0 + disk cache: same input, same answer, no second charge", "Small model to extract, stronger model to judge"], "cheap", 14);
s.addNotes("Walk the pipeline left to right. Emphasise that PII is removed before anything leaves the machine.");

// 4 prompt engineering
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("Prompt engineering that defeats keyword stuffing", { placeholder: "title" });
const rules = [["Score anchors", "85-100 / 70-84 / 45-69 / 0-44 with a definition for each, so scores stay consistent"],
  ["Listed only ≠ met", "A skill counts only if it appears in real work or project bullets"],
  ["Quote the evidence", "Every met or partial skill must quote the resume; no quote means missing"],
  ["Ignore protected traits", "Name, gender, age, religion, location and college prestige are excluded"]];
rules.forEach(([h, d], i) => {
  const y = 1.55 + i * 1.3;
  badge(s, 0.6, y + 0.1, i + 1, C.accent1, "rule " + i);
  s.addText([{ text: h, options: { bold: true, fontSize: 17, color: C.text2, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1 } }],
    { x: 1.35, y, w: 5.0, h: 1.1, valign: "top", margin: 0, isTextBox: true });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.8, y: 1.55, w: 5.9, h: 5.15, fill: { color: "1E293B" }, line: { type: "none" }, rectRadius: 0.1, objectName: "code card" });
s.addText([
  { text: "resp = client.messages.create(", options: { breakLine: true } },
  { text: "  model=MODEL, temperature=0,", options: { breakLine: true } },
  { text: "  system=SYSTEM_JUDGE,", options: { breakLine: true } },
  { text: "  tools=[{\"name\": \"screening_assessment\",", options: { breakLine: true } },
  { text: "          \"input_schema\": JUDGE_SCHEMA}],", options: { breakLine: true } },
  { text: "  tool_choice={\"type\": \"tool\",", options: { breakLine: true } },
  { text: "               \"name\": \"screening_assessment\"},", options: { breakLine: true } },
  { text: "  messages=[{\"role\": \"user\", \"content\": ...}])", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "# forced tool use → always valid JSON:", options: { color: "94A3B8", breakLine: true } },
  { text: "# must_have[{skill, status, evidence}],", options: { color: "94A3B8", breakLine: true } },
  { text: "# experience_fit, overall_score,", options: { color: "94A3B8", breakLine: true } },
  { text: "# recommendation, strengths, gaps, summary", options: { color: "94A3B8" } }],
{ x: 7.05, y: 1.75, w: 5.4, h: 4.75, fontFace: "Courier New", fontSize: 13, color: "E2E8F0", valign: "top", margin: 0, isTextBox: true, objectName: "code" });
s.addNotes("Structured output via forced tool use is the key engineering choice: no regex parsing of free text, and the schema doubles as documentation.");

// 5 responsible AI
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("Responsible AI is built in, not bolted on", { placeholder: "title" });
[[`${R.pii_leaks} / ${R.n_resumes}`, "resumes with a name or email left after masking", C.accent1],
 [R.counterfactual_identical ? "Identical" : "Different", "scores for the same resume under 4 different names", C.accent1],
 ["⚠ flag", "LLM and code scores disagree, or red flags → recruiter reads it", C.accent3]].forEach(([n, l, col], i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.55, w: 3.8, h: 1.9, fill: { color: C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "rai " + i });
  s.addText(n, { x: x + 0.25, y: 1.7, w: 3.3, h: 0.85, fontSize: 32, bold: true, color: col, fontFace: HEAD, margin: 0, isTextBox: true });
  s.addText(l, { x: x + 0.25, y: 2.55, w: 3.3, h: 0.7, fontSize: 14, color: C.text1, margin: 0, isTextBox: true });
});
card(s, 0.6, 3.75, 5.9, 2.95, "Counterfactual bias test", ["Same resume as Aisha Begum, Rahul Sharma, Lakshmi Naidu and John Thomas", "Masking makes the model input byte-for-byte identical, so scores match", "With Claude, also test without masking to audit raw model sensitivity"], "cf", 14);
card(s, 6.8, 3.75, 5.9, 2.95, "Human in the loop", ["The AI ranks and explains; a recruiter decides", "No automatic rejection emails", "Every score is traceable to quoted evidence (audit trail under India's DPDP Act 2023)"], "hitl", 14);
s.addNotes("Fairness and privacy are design requirements here, not afterthoughts.");

// 6 evaluation
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Evidence-based scoring beats keyword and TF-IDF baselines", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "Precision@k", labels: ["Keyword match", "TF-IDF", "AI screener"], values: [kw["precision@k"], tf["precision@k"], ai["precision@k"]] }], {
  ...chartBase(), x: 0.6, y: 1.5, w: 4.7, h: 4.3, barDir: "col", chartColors: ["7C8A99", "F3A712", "0F766E"], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0.00", valAxisMinVal: 0, valAxisMaxVal: 1.1, valAxisLabelFormatCode: "0.0", title: "Precision@k: real shortlist in the top k", objectName: "prec chart" });
s.addChart(pres.charts.BAR, [{ name: "Stuffers", labels: ["Keyword match", "TF-IDF", "AI screener"], values: [kw.stuffers_in_top10, tf.stuffers_in_top10, ai.stuffers_in_top10] }], {
  ...chartBase(), x: 5.5, y: 1.5, w: 4.0, h: 4.3, barDir: "col", chartColors: ["7C8A99", "F3A712", "0F766E"], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 3.5, title: "Keyword stuffers in the top 10", objectName: "stuff chart" });
card(s, 9.8, 1.5, 2.9, 4.3, "Read this right", [`${(R.agreement * 100).toFixed(0)}% exact agreement with recruiter labels`, "48 resumes × 3 jobs = 144 pairs", "Scores shown are from DEMO MODE"], "eval", 14);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 6.0, w: 12.1, h: 0.75, fill: { color: "FEF3E2" }, line: { type: "none" }, rectRadius: 0.08, objectName: "demo note" });
s.addText("These results are from the offline demo mode (rule-based, built around the same evidence rules). Run the notebook with your Claude API key to measure the LLM itself on the same benchmark.",
  { x: 0.8, y: 6.05, w: 11.7, h: 0.65, fontSize: 13, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Be upfront: the demo numbers show the evaluation framework works. The real claim about Claude needs a run with the key.");

// 7 stuffers
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Keyword stuffers fall out of the interview zone", { placeholder: "title" });
s.addImage({ path: IMG("03_stuffer_ranks.png"), x: 0.6, y: 1.5, w: 8.2, h: 3.87, objectName: "stuffer chart", altText: "Slope chart of candidate ranks under keyword matching versus the AI screener" });
card(s, 9.1, 1.5, 3.6, 5.2, "What changed", ["Stuffers list every buzzword but have no matching work, so they drop down the ranking", "Analyst under-sellers with strong project evidence stay in the top 10", "Same data, different question: \"what did they do?\" not \"what did they list?\""], "stuff", 14);
s.addNotes("This one chart is the strongest argument for evidence-based scoring.");

// 8 output
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("What the recruiter gets: ranking, evidence, questions", { placeholder: "title" });
s.addImage({ path: IMG("01_skill_matrix.png"), x: 0.6, y: 1.6, w: 7.6, h: 3.8, objectName: "matrix", altText: "Skill matrix of the top 15 data analyst candidates" });
card(s, 8.5, 1.5, 4.2, 5.2, "Per job, automatically", ["Excel: ranking, skill matrix, interview questions, job requirements", "Markdown report: top 10 with 2-line summaries", "Streamlit app: upload a JD and resumes, download Excel", "⚠ flags for doubtful cases"], "out", 14);
s.addText("✔ evidenced in work · ~ listed only · ✘ missing", { x: 0.6, y: 5.6, w: 7.6, h: 0.4, fontSize: 13, color: C.accent4, margin: 0, isTextBox: true });
s.addNotes("Show the Excel live if possible: the Ranking and Skill Matrix sheets.");

// 9 recommendations
s = pres.addSlide({ masterName: "Closing Dark", sectionTitle: "Results" });
s.addText("Rollout plan", { placeholder: "title" });
[["Pilot on one live role", "Run the screener alongside recruiters for 2-3 openings and compare shortlists before relying on it."],
  ["Calibrate with real labels", "Use 100+ past hiring decisions to tune thresholds (70 / 45) and the 50/50 score weighting."],
  ["Audit for bias every quarter", "Counterfactual tests with and without masking; compare shortlist rates across groups."],
  ["Keep humans deciding", "AI ranks and explains; recruiters own every rejection. Log evidence for every decision."]].forEach(([h, d], i) => {
  const x = 0.6 + (i % 2) * 6.15, yy = 1.55 + Math.floor(i / 2) * 2.65;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: yy, w: 5.95, h: 2.4, fill: { color: "155E5A" }, line: { type: "none" }, rectRadius: 0.12, objectName: "rec " + i });
  badge(s, x + 0.3, yy + 0.3, i + 1, C.accent3, "rec badge " + i);
  s.addText(h, { x: x + 1.05, y: yy + 0.28, w: 4.6, h: 0.6, fontSize: 19, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
  s.addText(d, { x: x + 0.3, y: yy + 1.0, w: 5.35, h: 1.25, fontSize: 15, color: C.accent5, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("A responsible rollout: pilot, calibrate, audit, and keep humans accountable.");

// 10 skills
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Gen AI skills shown in this project", { placeholder: "title" });
[["LLM APIs", "Anthropic SDK, retries, caching, token cost"], ["Prompt engineering", "Rubrics, rules, anchors, XML-tagged inputs"], ["Structured output", "JSON schemas via forced tool use"],
  ["LLM evaluation", "Precision@k, AUC, baselines, human labels"], ["Responsible AI", "PII masking, bias test, human in the loop"], ["Shipping", "CLI, Streamlit app, Excel reports"]].forEach(([h, d], i) => {
  const col = i % 3, row = Math.floor(i / 3), x = 0.6 + col * 4.1, yy = 1.8 + row * 2.2;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: yy, w: 3.8, h: 1.8, fill: { color: C.background2 }, line: { type: "none" }, rectRadius: 0.12, objectName: "skill " + i });
  badge(s, x + 0.25, yy + 0.25, i + 1, i % 2 ? C.accent2 : C.accent1, "skill badge " + i);
  s.addText(h, { x: x + 0.95, y: yy + 0.25, w: 2.7, h: 0.55, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  s.addText(d, { x: x + 0.25, y: yy + 0.95, w: 3.3, h: 0.7, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("Map these to Gen AI engineer job descriptions, which is fitting for this project.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
