"""
screener.py - the AI Resume Screener pipeline.

  resume file -> text -> PII masking -> LLM extraction (structured profile)
  JD text     -> LLM requirements (must-have / nice-to-have / experience range)
  profile + JD -> LLM judge (rubric score, evidence per skill, strengths, gaps)
              -> evidence-coverage score computed in code -> final hybrid score
              -> ranking + skill matrix + interview questions -> Excel + Markdown report

CLI:
  python src/screener.py --jd data/job_descriptions/JD01_Data_Analyst.txt --resumes data/resumes
  python src/screener.py --jd ... --resumes ... --demo        # force offline demo mode
"""
import argparse, json, re, time
from pathlib import Path
import pandas as pd
import config
from parsing import read_resume, mask_pii
from llm import get_backend

STATUS_VAL = {"met": 1.0, "partial": 0.4, "missing": 0.0}
EXP_MULT = {"in_range": 1.0, "slightly_below": .85, "slightly_above": .95, "far_below": .55, "far_above": .85}


def coverage_score(a):
    """Deterministic, auditable score from the per-skill statuses (must-haves count double)."""
    must = [STATUS_VAL[c["status"]] for c in a["must_have"]]
    nice = [STATUS_VAL[c["status"]] for c in a["nice_to_have"]]
    raw = (2 * sum(must) + sum(nice)) / max(2 * len(must) + len(nice), 1)
    return round(100 * raw * EXP_MULT.get(a["experience_fit"], 1.0), 1)


def decide(score):
    return "Shortlist" if score >= config.SHORTLIST_AT else "Maybe" if score >= config.MAYBE_AT else "Reject"


def screen_one(path, jd, backend):
    raw = read_resume(path)
    masked, name = mask_pii(raw)
    profile = backend.extract_resume(masked)
    a = backend.judge(jd, profile, masked)
    cov = coverage_score(a)
    final = round(config.W_LLM * a["overall_score"] + config.W_COVERAGE * cov, 1)
    return {"candidate_id": Path(path).stem.split("_")[0], "file": Path(path).name, "name": name,  # name stays local, never sent to the LLM
            "years": profile["total_years_experience"], "current_title": profile.get("current_title", ""),
            "llm_score": a["overall_score"], "coverage_score": cov, "final_score": final,
            "recommendation": decide(final), "llm_recommendation": a["recommendation"],
            "needs_human_check": abs(a["overall_score"] - cov) > 25 or bool(a.get("red_flags")),
            "assessment": a, "profile": profile, "masked_text": masked}


def screen(jd_text, resume_paths, backend=None, n_questions_for=5, progress=print):
    backend = backend or get_backend()
    jd = backend.parse_jd(jd_text)
    results, t = [], time.time()
    for i, p in enumerate(resume_paths, 1):
        results.append(screen_one(p, jd, backend))
        if progress and (i % 10 == 0 or i == len(resume_paths)):
            progress(f"  screened {i}/{len(resume_paths)} resumes ({time.time() - t:.0f}s)")
    results.sort(key=lambda r: -r["final_score"])
    for rank, r in enumerate(results, 1):
        r["rank"] = rank
        r["questions"] = backend.interview_questions(jd, r["assessment"])["questions"] if rank <= n_questions_for and r["recommendation"] != "Reject" else []
    return jd, results


def ranking_table(results):
    return pd.DataFrame([{k: r[k] for k in ["rank", "candidate_id", "name", "current_title", "years", "llm_score", "coverage_score",
                                             "final_score", "recommendation", "needs_human_check"]} |
                         {"summary": r["assessment"]["summary"], "gaps": "; ".join(r["assessment"]["gaps"][:3])} for r in results])


def skill_matrix(jd, results):
    icon = {"met": "✔", "partial": "~", "missing": "✘"}
    rows = []
    for r in results:
        row = {"rank": r["rank"], "candidate_id": r["candidate_id"]}
        for c in r["assessment"]["must_have"] + r["assessment"]["nice_to_have"]:
            row[c["skill"]] = icon[c["status"]]
        rows.append(row)
    return pd.DataFrame(rows)


def export(jd, results, out_dir, tag, backend_name):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    rank, mat = ranking_table(results), skill_matrix(jd, results)
    qs = pd.DataFrame([{"rank": r["rank"], "candidate_id": r["candidate_id"], "purpose": q["purpose"], "question": q["question"]}
                       for r in results for q in r["questions"]])
    xlsx = out_dir / f"{tag}_screening.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        rank.to_excel(w, "Ranking", index=False); mat.to_excel(w, "Skill Matrix", index=False); qs.to_excel(w, "Interview Questions", index=False)
        pd.DataFrame([{"field": k, "value": json.dumps(v) if isinstance(v, list) else v} for k, v in jd.items()] +
                     [{"field": "mode", "value": backend_name}]).to_excel(w, "Job Requirements", index=False)
        for ws in w.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(c.value or "")) for c in col[:40]) + 2))
    md = [f"# Screening report: {jd['title']}", f"_Mode: {backend_name}_  ", f"_Experience range: {jd['min_years']:.0f}-{jd['max_years']:.0f} years_", "",
          "| Rank | Candidate | Final | Decision | Summary |", "|---|---|---|---|---|"]
    for r in results[:10]:
        md.append(f"| {r['rank']} | {r['candidate_id']} | {r['final_score']:.0f} | {r['recommendation']}{' ⚠' if r['needs_human_check'] else ''} | {r['assessment']['summary']} |")
    for r in [x for x in results if x["questions"]][:5]:
        md += ["", f"## #{r['rank']} {r['candidate_id']}: {r['recommendation']} ({r['final_score']:.0f})",
               "**Strengths:** " + "; ".join(r["assessment"]["strengths"]), "", "**Gaps:** " + ("; ".join(r["assessment"]["gaps"]) or "none"), "",
               "**Interview questions:**"] + [f"{i}. {q['question']} _({q['purpose'].replace('_', ' ')})_" for i, q in enumerate(r["questions"], 1)]
    (out_dir / f"{tag}_report.md").write_text("\n".join(md))
    return xlsx


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd", required=True); ap.add_argument("--resumes", required=True)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "outputs")); ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    be = get_backend(force_demo=a.demo)
    print(f"Mode: {be.name}")
    files = sorted(p for p in Path(a.resumes).iterdir() if p.suffix.lower() in (".pdf", ".docx", ".txt"))
    jd, res = screen(Path(a.jd).read_text(), files, be)
    x = export(jd, res, a.out, Path(a.jd).stem, be.name)
    print(ranking_table(res).head(10)[["rank", "candidate_id", "final_score", "recommendation", "summary"]].to_string(index=False))
    print(f"\nSaved {x}")
    if be.name == "claude":
        print(f"API calls: {be.usage['calls']} (cache hits {be.usage['cache_hits']}), tokens in/out: {be.usage['input_tokens']:,}/{be.usage['output_tokens']:,}, est. cost ${be.cost_estimate():.2f}")
