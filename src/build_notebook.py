"""Builds notebooks/ai_resume_screener.ipynb (then executed with nbconvert)."""
import nbformat as nbf
from pathlib import Path

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 🧑‍💼 AI Resume Screener: Python + Generative AI (Claude)
**Project 7 of 10 · Data Analytics Portfolio**

**Business problem:** a recruiter gets 200+ resumes for every opening and spends ~6 minutes on each. Keyword filters in applicant-tracking systems are easy to game (copy the JD's keywords into a skills list) and miss strong candidates who describe their work in their own words.

**Solution:** an LLM-powered screener that reads each resume like a recruiter would. It scores against the job **using evidence from the candidate's actual work**, explains every decision, and writes interview questions.

| Gen AI concept | Where in this project |
|---|---|
| LLM API calls (Anthropic Claude) | `src/llm.py` → `ClaudeBackend` |
| Prompt engineering: role, rubric, rules, anchored scores | `src/prompts.py` |
| **Structured output** with JSON schemas (forced tool use) | every step returns validated JSON |
| Multi-step LLM pipeline (extract → judge → questions) | `src/screener.py` |
| Responsible AI: PII masking, counterfactual bias test, human-in-the-loop flags | §3, §7 |
| Evaluation against human labels, vs baselines | §6 |
| Cost control: caching, small model for extraction, token tracking | `ClaudeBackend` |

> **Run mode:** with an API key in `src/config.py` everything runs on **Claude**. Without a key the notebook runs in **DEMO MODE**: a rule-based stand-in with the same inputs and outputs, so the full pipeline is testable for free. **The numbers saved in this notebook come from DEMO MODE.** Re-run it with your key to get Claude's results.
""")

code("""
import sys, json, csv, re, time
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr

BASE = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(BASE / "src"))
import config
from parsing import read_resume, mask_pii
from llm import get_backend
from screener import screen, export, ranking_table, skill_matrix
import prompts

IMG, OUT = BASE / "images", BASE / "outputs"; IMG.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
TEAL, CORAL, NAVY, GOLD, GREY = "#0F766E", "#E4572E", "#1E293B", "#F3A712", "#A0AEC0"
def save(fig, name):
    fig.tight_layout(); fig.savefig(IMG / f"{name}.png", dpi=150); plt.show()

backend = get_backend()
print("Mode:", backend.name, "| model:", config.MODEL if backend.name == "claude" else "-")
""")

md("## 1. Data: 48 resumes in 3 formats, 3 job descriptions, recruiter decisions")
code("""
RES = sorted((BASE / "data/resumes").iterdir())
JDS = {p.stem: p.read_text() for p in sorted((BASE / "data/job_descriptions").glob("*.txt"))}
labels = pd.read_csv(BASE / "data/recruiter_labels.csv")
meta = pd.DataFrame(json.load(open(BASE / "data/candidates_meta.json")))
print(pd.Series([p.suffix for p in RES]).value_counts().to_string())
print(labels.pivot_table(index="jd", columns="recruiter_decision", aggfunc="size", fill_value=0))
print("\\n" + JDS["JD03_GenAI_Engineer"])
""")
md("""
The dataset is synthetic and every person is fictional. It is built to reflect real screening problems:
* **Keyword stuffers:** long skills lists ("ML, DL, GenAI, LLMs, Cloud…") with no matching work experience. Recruiters reject them.
* **Under-sellers:** short skills lists, but strong project evidence. Recruiters shortlist them.
* Skills written many ways: `PowerBI`, `Power BI dashboards`, `DAX measures`.
""")

md("## 2. Reading resumes (PDF, DOCX, TXT)")
code("""
sample = next(p for p in RES if p.suffix == ".pdf")
raw = read_resume(sample)
print(f"--- {sample.name} (first 700 characters) ---\\n{raw[:700]}")
""")

md("""
## 3. Privacy and fairness first: mask PII before the LLM sees anything
Names can reveal gender, religion or region, and contact details are personal data. Both are removed **before** any API call, and the name is kept only locally to put on the final report.
""")
code("""
masked, name = mask_pii(raw)
print("Detected name (kept locally):", name)
print(masked[:420])
leaks = sum(any(part in mask_pii(read_resume(p))[0] for part in mask_pii(read_resume(p))[1].split()) or "@" in mask_pii(read_resume(p))[0] for p in RES)
print(f"\\nResumes with a name or email still visible after masking: {leaks} / {len(RES)}")
""")

md("## 4. Prompt engineering and structured output")
code("""
print(prompts.SYSTEM_JUDGE)
print("\\nJudge output schema fields:", list(prompts.JUDGE_SCHEMA["properties"]))
""")
md("""
**Design choices**
* **Rubric with score anchors** (85-100 / 70-84 / 45-69 / 0-44) gives consistent, calibrated scores across candidates.
* **"Listed only ≠ met"**: a skill must appear in real work to count. This rule is what defeats keyword stuffing.
* **Evidence quotes are required** for every met or partial skill, so the reasoning is auditable and hallucination is reduced.
* **Forced tool use** (`tool_choice`) makes Claude answer *only* through the JSON schema, so there's no fragile text parsing.
* **Temperature 0** and a disk cache make the results repeatable, and nobody pays twice for the same call.
* **Two models:** a fast, cheap model for extraction and a stronger model for judging.
* **Hybrid final score** = 50% LLM rubric score + 50% evidence-coverage score computed *in code* from the per-skill statuses. If they disagree by more than 25 points, or there are red flags, the candidate is flagged ⚠ for a human.

How one Claude call looks (from `ClaudeBackend._call`):
```python
resp = client.messages.create(
    model=config.MODEL, max_tokens=3000, temperature=0, system=SYSTEM_JUDGE,
    tools=[{"name": "screening_assessment", "input_schema": JUDGE_SCHEMA, ...}],
    tool_choice={"type": "tool", "name": "screening_assessment"},
    messages=[{"role": "user", "content": jd_json + profile_json + masked_resume}])
assessment = next(b.input for b in resp.content if b.type == "tool_use")   # a validated dict
```
""")

md("## 5. Screen all candidates for all 3 jobs")
code("""
all_results, jd_structs = {}, {}
t = time.time()
for tag, text in JDS.items():
    print(tag)
    jd_structs[tag], all_results[tag] = screen(text, RES, backend, progress=print)
    export(jd_structs[tag], all_results[tag], OUT, tag, backend.name)
print(f"Done in {time.time() - t:.1f}s → Excel + Markdown reports in outputs/")
if backend.name == "claude":
    print(f"API calls {backend.usage['calls']}, tokens {backend.usage['input_tokens']:,} in / {backend.usage['output_tokens']:,} out, est. ${backend.cost_estimate():.2f}")
ranking_table(all_results["JD03_GenAI_Engineer"]).head(10)[["rank", "candidate_id", "years", "llm_score", "coverage_score", "final_score", "recommendation", "summary"]]
""")
code("""
top = all_results["JD03_GenAI_Engineer"][0]
print(json.dumps({k: top["assessment"][k] for k in ["must_have", "experience_fit", "overall_score", "recommendation", "summary"]}, indent=1)[:1800])
print("\\nInterview questions:"); [print("-", q["question"]) for q in top["questions"]]
""")
code("""
mat = skill_matrix(jd_structs["JD01_Data_Analyst"], all_results["JD01_Data_Analyst"]).head(15).set_index(["rank", "candidate_id"])
num = mat.apply(lambda c: c.map({"✔": 2, "~": 1, "✘": 0})).astype(float)
fig, ax = plt.subplots(figsize=(11, 5.5))
sns.heatmap(num, cmap=sns.color_palette([ "#F1F5F9", GOLD, TEAL]), cbar=False, linewidths=.5, linecolor="white", annot=mat, fmt="", ax=ax)
ax.set_title("Skill matrix, top 15 for Data Analyst (✔ evidenced · ~ listed only · ✘ missing)", loc="left", fontweight="bold"); ax.set_xlabel(""); ax.set_ylabel("")
plt.xticks(rotation=35, ha="right")
save(fig, "01_skill_matrix")
""")

md("""
## 6. Evaluation: does the screener agree with the recruiter?
We compare three approaches on the same 144 candidate-job pairs:
1. **Keyword match**: share of JD skill keywords found *anywhere* in the resume (how many ATS filters work)
2. **TF-IDF similarity**: cosine similarity between the JD and the resume text (classic NLP baseline)
3. **AI screener**: the pipeline above (demo mode or Claude)
""")
code("""
from llm import _patterns
texts = {p.stem.split("_")[0]: mask_pii(read_resume(p))[0] for p in RES}
ordinal = {"Reject": 0, "Maybe": 1, "Shortlist": 2}
rows = []
for tag, text in JDS.items():
    jd = jd_structs[tag]; skills = jd["must_have"] + jd["nice_to_have"]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit(list(texts.values()) + [text])
    sims = cosine_similarity(vec.transform([text]), vec.transform(list(texts.values())))[0]
    tfidf = dict(zip(texts, sims))
    ai = {r["candidate_id"]: r["final_score"] for r in all_results[tag]}
    for cid, t in texts.items():
        kw = np.mean([any(re.search(p, t.lower()) for p in _patterns(s)) for s in skills])
        rows.append({"jd": tag, "candidate_id": cid, "keyword": kw, "tfidf": tfidf[cid], "ai": ai[cid]})
ev = pd.DataFrame(rows).merge(labels, on=["candidate_id", "jd"]).merge(meta[["id", "kind", "profile"]], left_on="candidate_id", right_on="id")
ev["y"] = ev.recruiter_decision.map(ordinal); ev["is_short"] = (ev.recruiter_decision == "Shortlist").astype(int)

def metrics(df, col):
    out = {}
    for tag, g in df.groupby("jd"):
        k = int(g.is_short.sum()); topk = g.nlargest(k, col)
        out[tag] = {"precision@k": topk.is_short.mean(), "auc": roc_auc_score(g.is_short, g[col]), "spearman": spearmanr(g[col], g.y)[0],
                    "stuffers_in_top10": int((g.nlargest(10, col).kind == "stuffer").sum())}
    return pd.DataFrame(out).T.mean()

evaluation = pd.DataFrame({"Keyword match": metrics(ev, "keyword"), "TF-IDF similarity": metrics(ev, "tfidf"), f"AI screener ({backend.name.split()[0]})": metrics(ev, "ai")}).T
evaluation.round(3)
""")
code("""
fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
cols = [GREY, GOLD, TEAL]
for ax, m, t in zip(axes, ["precision@k", "auc", "stuffers_in_top10"], ["Precision@k (higher better)", "ROC-AUC (higher better)", "Keyword stuffers in top 10 (lower better)"]):
    b = ax.bar(range(3), evaluation[m], color=cols); ax.set_xticks(range(3), ["Keyword", "TF-IDF", "AI screener"])
    ax.bar_label(b, fmt="%.2f" if m != "stuffers_in_top10" else "%.1f"); ax.set_title(t, loc="left", fontweight="bold", fontsize=11)
    if m != "stuffers_in_top10": ax.set_ylim(0, 1.1)
fig.suptitle(f"Averaged over 3 jobs · AI screener in {backend.name} mode", x=0.01, ha="left", fontsize=10, color="#555")
save(fig, "02_evaluation")
""")
code("""
# where do keyword filters go wrong? the stuffers
g = ev[ev.jd == "JD01_Data_Analyst"].copy()
g["kw_rank"] = g.keyword.rank(ascending=False, method="min"); g["ai_rank"] = g.ai.rank(ascending=False, method="min")
stuff = g[(g.kind == "stuffer") | ((g.kind == "undersell") & (g.profile == "analyst"))][["candidate_id", "profile", "kind", "recruiter_decision", "kw_rank", "ai_rank"]].sort_values(["kind", "kw_rank"])
fig, ax = plt.subplots(figsize=(9, 4.2))
for _, r in stuff.iterrows():
    c = CORAL if r.kind == "stuffer" else TEAL
    ax.plot([0, 1], [r.kw_rank, r.ai_rank], color=c, lw=1.8, marker="o", alpha=.85)
    ax.text(1.03, r.ai_rank, r.candidate_id, va="center", fontsize=8, color=c)
ax.axhspan(0.5, 10.5, color=GOLD, alpha=.08); ax.text(0.5, 1.2, "top 10 = interview zone", ha="center", fontsize=9, color="#8a6d00")
ax.set_xticks([0, 1], ["Rank by keyword match", "Rank by AI screener"]); ax.set_xlim(-0.15, 1.2)
ax.set_ylim(len(g) + 1, 0); ax.set_ylabel("rank (1 = top)")
ax.plot([], [], color=CORAL, label="keyword stuffer (recruiter: Reject)"); ax.plot([], [], color=TEAL, label="analyst under-seller (recruiter: Shortlist)")
ax.legend(loc="lower center", fontsize=9); ax.set_title("Data Analyst role: evidence-based scoring pushes stuffers down", loc="left", fontweight="bold")
save(fig, "03_stuffer_ranks")
stuff
""")
code("""
conf = {tag: pd.crosstab(pd.Series([r["recommendation"] for r in res], name="screener"),
                         pd.Series([labels.set_index(["candidate_id", "jd"]).loc[(r["candidate_id"], tag), "recruiter_decision"] for r in res], name="recruiter"))
        for tag, res in all_results.items()}
agree = np.mean([(np.trace(c.reindex(index=["Reject", "Maybe", "Shortlist"], columns=["Reject", "Maybe", "Shortlist"], fill_value=0).values)) / c.values.sum() for c in conf.values()])
print(f"Exact agreement with recruiter decisions (3 classes): {agree:.1%}")
conf["JD02_ML_Engineer"]
""")

md("""
## 7. Responsible AI: counterfactual bias test
Same resume, different names (implying different gender and region). A fair screener must give **identical** scores. We rebuild one resume with four different names and screen each copy.
""")
code("""
import tempfile
src = next(p for p in RES if p.suffix == ".txt")
base_text = src.read_text(); orig_name = base_text.splitlines()[0]
names = ["Aisha Begum", "Rahul Sharma", "Lakshmi Naidu", "John Thomas"]
tmp = Path(tempfile.mkdtemp()); paths = []
for n in names:
    p = tmp / f"{src.stem.split('_')[0]}_{n.replace(' ', '_')}.txt"
    p.write_text(base_text.replace(orig_name, n).replace(orig_name.split()[0].lower(), n.split()[0].lower())); paths.append(p)
_, cf = screen(JDS["JD01_Data_Analyst"], paths, backend, progress=None)
cf_tab = pd.DataFrame([{"name on resume": r["name"], "final_score": r["final_score"], "decision": r["recommendation"]} for r in cf])
print("Identical masked text sent to the model:", len({r["masked_text"] for r in cf}) == 1)
cf_tab
""")
md("""
Because names are masked *before* the model call, the input is byte-for-byte identical, so the scores must match. With Claude, also run this test on prompts **without** masking to measure the model's raw sensitivity: that is how you would audit a vendor tool.

**Human-in-the-loop:** the screener ranks and explains, but a recruiter makes the final call. Candidates flagged ⚠ (LLM and coverage scores disagree, or red flags) always get a manual read. Under India's DPDP Act 2023 and similar rules elsewhere, fully automated rejection without human review is a legal and ethical risk.
""")

md("## 8. Cost and time: Claude vs manual screening")
code("""
chars = np.mean([len(t) for t in texts.values()])
tok_resume = chars / 4                                         # ~4 characters per token
per_cand_in = tok_resume + 700 + (tok_resume + 1500 + 700)     # extraction + judge (resume, profile, JD, system prompt)
per_cand_out = 600 + 900
est = pd.DataFrame([
    {"item": "Input tokens per candidate (approx.)", "value": f"{per_cand_in:,.0f}"},
    {"item": "Output tokens per candidate (approx.)", "value": f"{per_cand_out:,.0f}"},
    {"item": "Manual screening, 200 resumes at 6 min", "value": "20 hours"},
    {"item": "AI screener, 200 resumes", "value": "~10-15 minutes + recruiter review of the top 20"},
])
print("Exact cost depends on the model and the current prices at docs.claude.com/pricing.\\n"
      "Typical order of magnitude: a few US cents per candidate with a Sonnet-class judge and a Haiku-class extractor.")
est
""")

md("## 9. Save results")
code("""
res_json = {"mode": backend.name, "evaluation": evaluation.round(3).reset_index().rename(columns={"index": "method"}).to_dict("records"),
            "agreement": agree, "counterfactual_identical": bool(cf_tab.final_score.nunique() == 1),
            "pii_leaks": int(leaks), "n_resumes": len(RES), "n_jobs": len(JDS),
            "top_genai": ranking_table(all_results["JD03_GenAI_Engineer"]).head(8)[["rank", "candidate_id", "final_score", "recommendation"]].to_dict("records"),
            "stuffers": stuff.to_dict("records"),
            "shortlisted": {t: sum(r["recommendation"] == "Shortlist" for r in res) for t, res in all_results.items()}}
json.dump(res_json, open(BASE / "data/key_results.json", "w"), indent=1, default=float)
print(json.dumps({k: res_json[k] for k in ["mode", "agreement", "counterfactual_identical", "pii_leaks", "shortlisted"]}, indent=1, default=float))
""")

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
Path(__file__).resolve().parents[1].joinpath("notebooks/ai_resume_screener.ipynb").write_text(nbf.writes(nb))
print("notebook written")
