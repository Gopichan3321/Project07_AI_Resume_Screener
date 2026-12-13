"""
llm.py - two interchangeable back-ends with the same methods:

  ClaudeBackend : real Anthropic Claude API calls with forced tool use
                  (structured JSON), retries, disk cache and token tracking
  DemoBackend   : rule-based stand-in used when no API key is set, so the whole
                  pipeline, notebook and app run offline for free. It is NOT an LLM:
                  it matches a skills lexicon and checks whether each skill appears
                  in an experience or project bullet.

Both return dicts that follow the schemas in prompts.py.
"""
import hashlib, json, os, re, time
import config
from prompts import (SYSTEM_EXTRACT, SYSTEM_JD, SYSTEM_JUDGE, SYSTEM_QUESTIONS,
                     RESUME_SCHEMA, JD_SCHEMA, JUDGE_SCHEMA, QUESTIONS_SCHEMA)


# ============================================================================ Claude
class ClaudeBackend:
    name = "claude"

    def __init__(self, api_key=config.API_KEY, model=config.MODEL, fast_model=config.FAST_MODEL):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model, self.fast_model = model, fast_model
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0, "cache_hits": 0}
        os.makedirs(config.CACHE_DIR, exist_ok=True)

    def _call(self, system, user, tool_name, schema, model, max_tokens=2000):
        key = hashlib.sha256(json.dumps([model, system, user, schema], sort_keys=True).encode()).hexdigest()[:24]
        cache = os.path.join(config.CACHE_DIR, f"{tool_name}_{key}.json")
        if os.path.exists(cache):
            self.usage["cache_hits"] += 1
            return json.load(open(cache))
        import anthropic
        tool = {"name": tool_name, "description": f"Return the {tool_name.replace('_', ' ')} as structured data.", "input_schema": schema}
        for attempt in range(config.MAX_RETRIES):
            try:
                resp = self.client.messages.create(
                    model=model, max_tokens=max_tokens, temperature=config.TEMPERATURE, system=system,
                    tools=[tool], tool_choice={"type": "tool", "name": tool_name},
                    messages=[{"role": "user", "content": user}])
                break
            except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError) as e:
                wait = 2 ** attempt * 5
                print(f"  API busy ({type(e).__name__}), retrying in {wait}s ...")
                time.sleep(wait)
        else:
            raise RuntimeError("Claude API failed after retries")
        self.usage["calls"] += 1
        self.usage["input_tokens"] += resp.usage.input_tokens
        self.usage["output_tokens"] += resp.usage.output_tokens
        out = next(b.input for b in resp.content if b.type == "tool_use")
        json.dump(out, open(cache, "w"), indent=1)
        return out

    def extract_resume(self, masked_text):
        return self._call(SYSTEM_EXTRACT, f"<resume>\n{masked_text}\n</resume>", "resume_profile", RESUME_SCHEMA, self.fast_model)

    def parse_jd(self, jd_text):
        return self._call(SYSTEM_JD, f"<job_description>\n{jd_text}\n</job_description>", "job_requirements", JD_SCHEMA, self.fast_model)

    def judge(self, jd, profile, masked_text):
        user = (f"<job_requirements>\n{json.dumps(jd, indent=1)}\n</job_requirements>\n\n"
                f"<candidate_profile>\n{json.dumps(profile, indent=1)}\n</candidate_profile>\n\n"
                f"<resume_text>\n{masked_text}\n</resume_text>\n\n"
                "Assess this candidate against the job using the rubric. Cover every must-have and nice-to-have skill.")
        return self._call(SYSTEM_JUDGE, user, "screening_assessment", JUDGE_SCHEMA, self.model, max_tokens=3000)

    def interview_questions(self, jd, assessment, n=5):
        user = (f"<job_requirements>\n{json.dumps(jd)}\n</job_requirements>\n<assessment>\n{json.dumps(assessment)}\n</assessment>\n"
                f"Write {n} interview questions.")
        return self._call(SYSTEM_QUESTIONS, user, "interview_questions", QUESTIONS_SCHEMA, self.model)

    def cost_estimate(self, in_per_m=3.0, out_per_m=15.0):
        """Rough cost in USD. Check current per-token prices on docs.claude.com/pricing."""
        return self.usage["input_tokens"] / 1e6 * in_per_m + self.usage["output_tokens"] / 1e6 * out_per_m


# ============================================================================ Demo (offline)
LEXICON = {  # canonical skill -> regex patterns
    "SQL": [r"\bsql\b", r"mysql", r"postgre"], "Excel": [r"excel", r"xlookup", r"pivot table"],
    "Power BI": [r"power ?bi", r"\bdax\b"], "DAX": [r"\bdax\b"], "Tableau": [r"tableau"],
    "Python": [r"python", r"pandas", r"numpy"], "Python (pandas)": [r"pandas"],
    "Statistics": [r"statistic", r"hypothesis", r"a/b test", r"t-test", r"regression", r"confidence interval"],
    "A/B testing": [r"a/b test"], "Stakeholder communication": [r"presented", r"leadership", r"stakeholder", r"category managers"],
    "ETL": [r"\betl\b", r"pipeline", r"power query", r"merged \d+ .*sources"],
    "scikit-learn": [r"scikit", r"sklearn"], "Machine Learning": [r"machine learning", r"xgboost", r"lightgbm", r"classifier", r"scikit", r"\bauc\b"],
    "Model deployment": [r"deploy", r"production model", r"batch scoring", r"fastapi", r"model registry"],
    "XGBoost/LightGBM": [r"xgboost", r"lightgbm", r"gradient.boost"], "Docker": [r"docker"], "MLflow": [r"mlflow"], "AWS": [r"\baws\b"],
    "Feature engineering": [r"feature (engineering|pipeline)"], "Deep Learning": [r"deep learning", r"\bcnn\b", r"lstm", r"tensorflow", r"pytorch"],
    "LLM APIs": [r"openai", r"claude api", r"\bllm", r"claude"], "Prompt engineering": [r"prompt"], "RAG": [r"\brag\b", r"retrieval"],
    "Vector databases": [r"vector", r"faiss", r"pinecone", r"chroma", r"embedding"], "LangChain/LlamaIndex": [r"langchain", r"llamaindex"],
    "Agents": [r"\bagents?\b", r"tool calling"], "FastAPI": [r"fastapi"], "Evaluation of LLM outputs": [r"evaluation harness", r"faithfulness", r"golden questions", r"llm evaluation"],
    "Fine-tuning": [r"fine-?tun", r"lora"], "React": [r"react"], "SolidWorks": [r"solidworks"], "Recruitment": [r"recruit"],
}


def _patterns(skill):
    if skill in LEXICON:
        return LEXICON[skill]
    return [re.escape(w.lower()) for w in re.split(r"[/()]", skill) if w.strip()]


class DemoBackend:
    name = "demo (rule-based, no LLM)"
    usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0, "cache_hits": 0}

    @staticmethod
    def _sections(text):
        bullets, listed = [], []
        for line in text.splitlines():
            s = line.strip()
            (bullets if s.startswith("-") else listed).append(s)
        return bullets, listed

    def _evidence(self, skill, text):
        bullets, listed = self._sections(text)
        pats = _patterns(skill)
        hits = [b for b in bullets if any(re.search(p, b.lower()) for p in pats)]
        if hits:
            strong = any(re.search(r"\d", h) for h in hits)
            return ("strong" if strong else "some"), hits[0].lstrip("- ")[:140]
        if any(re.search(p, l.lower()) for p in pats for l in listed):
            return "listed_only", "appears only in the skills or summary section"
        return None, ""

    def extract_resume(self, masked_text):
        t = masked_text
        years = 0.0
        for a, b in re.findall(r"\((\d{4})\s*-\s*(\d{4}|Present)\)", t):
            years += (2025 if b == "Present" else int(b)) - int(a)
        skills = []
        for sk in LEXICON:
            strength, ev = self._evidence(sk, t)
            if strength:
                skills.append({"name": sk, "evidence_strength": strength, "evidence": ev})
        listed_only = sum(s["evidence_strength"] == "listed_only" for s in skills)
        flags = ["many skills listed without supporting experience (possible keyword stuffing)"] if listed_only >= 8 else []
        title = re.search(r"EXPERIENCE\s*\n(.+?),", t)
        edu = re.search(r"EDUCATION\s*\n(.+)", t)
        return {"current_title": title.group(1) if title else "Fresher", "total_years_experience": years,
                "education": [{"degree": edu.group(1).split(",")[0] if edu else "", "institution": "", "year": ""}],
                "skills": skills, "projects": [], "certifications": [], "red_flags": flags}

    def parse_jd(self, jd_text):
        def block(h):
            m = re.search(rf"{h}:?\s*\n((?:- .+\n?)+)", jd_text)
            return [x[2:].strip() for x in m.group(1).strip().splitlines()] if m else []
        exp = re.search(r"(\d+)\s*-\s*(\d+)\s*years", jd_text)
        title = re.search(r"Job Title:\s*(.+)", jd_text)
        return {"title": title.group(1).strip() if title else "Role", "min_years": float(exp.group(1)) if exp else 0,
                "max_years": float(exp.group(2)) if exp else 99, "must_have": block("Must-have skills"),
                "nice_to_have": block("Nice-to-have"), "responsibilities": []}

    def judge(self, jd, profile, masked_text):
        def cover(skills):
            out = []
            for sk in skills:
                strength, ev = self._evidence(sk, masked_text)
                status = {"strong": "met", "some": "met", "listed_only": "partial"}.get(strength, "missing")
                out.append({"skill": sk, "status": status, "evidence": ev if status != "missing" else ""})
            return out
        must, nice = cover(jd["must_have"]), cover(jd["nice_to_have"])
        y, lo, hi = profile["total_years_experience"], jd["min_years"], jd["max_years"]
        fit = ("in_range" if lo <= y <= hi + 1 else "slightly_below" if y >= lo - 1 and y < lo else
               "slightly_above" if y <= hi + 3 else "far_below" if y < lo else "far_above")
        val = {"met": 1, "partial": .35, "missing": 0}
        m = sum(val[c["status"]] for c in must) / max(len(must), 1)
        n = sum(val[c["status"]] for c in nice) / max(len(nice), 1)
        exp_mult = {"in_range": 1, "slightly_below": .85, "slightly_above": .95, "far_below": .6, "far_above": .85}[fit]
        score = round(100 * (0.75 * m + 0.25 * n) * exp_mult)
        rec = "Shortlist" if score >= config.SHORTLIST_AT else "Maybe" if score >= config.MAYBE_AT else "Reject"
        met = [c["skill"] for c in must if c["status"] == "met"]
        gaps = [c["skill"] for c in must if c["status"] != "met"]
        return {"must_have": must, "nice_to_have": nice, "experience_fit": fit, "overall_score": score, "recommendation": rec,
                "strengths": [f"Evidence of {s}" for s in met[:4]], "gaps": [f"No work evidence of {g}" for g in gaps],
                "red_flags": profile.get("red_flags", []),
                "summary": f"Meets {len(met)}/{len(must)} must-haves with evidence; experience {fit.replace('_', ' ')} ({y:.0f} yrs)."
                           + (f" Gaps: {', '.join(gaps[:3])}." if gaps else "")}

    def interview_questions(self, jd, assessment, n=5):
        qs = []
        for c in assessment["must_have"]:
            if c["status"] == "met" and len(qs) < 3:
                qs.append({"question": f"Walk me through the work behind: \"{c['evidence'][:90]}\". What was your exact role and what would you do differently?", "purpose": "verify_claim"})
        for c in assessment["must_have"]:
            if c["status"] != "met" and len(qs) < n:
                qs.append({"question": f"The role needs {c['skill']}. Tell me about the closest thing you've done and how you would get up to speed.", "purpose": "probe_gap"})
        qs.append({"question": f"In your first 30 days as {jd['title']}, which problem would you tackle first and why?", "purpose": "role_scenario"})
        return {"questions": qs[:n]}

    def cost_estimate(self, *a, **k):
        return 0.0


def get_backend(force_demo=False):
    if force_demo or config.DEMO_MODE:
        return DemoBackend()
    return ClaudeBackend()
