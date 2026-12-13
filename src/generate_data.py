"""
generate_data.py - builds the demo dataset for the AI Resume Screener.

  * 3 job descriptions (Data Analyst, ML Engineer, GenAI Engineer)
  * 48 resumes as .txt / .pdf / .docx (mixed formats, like a real inbox)
  * data/recruiter_labels.csv - a recruiter's Shortlist / Maybe / Reject decision
    for every resume against every JD (the "ground truth" for evaluation)

All people are FICTIONAL. Names, emails and phone numbers are made up
(emails use the reserved example.com domain).

Realism built in on purpose:
  * skills are written in many ways ("PowerBI", "Power BI dashboards", "DAX")
  * some candidates are "keyword stuffers": long skills lists, but no evidence
    in their experience. Recruiters reject them, keyword matching does not.
  * some strong candidates under-sell: few listed skills, strong project evidence
  * off-profile candidates (mechanical, HR, front-end) as clear rejects
"""
import csv, json, random
from pathlib import Path

random.seed(11)
ROOT = Path(__file__).resolve().parents[1]
RES, JD = ROOT / "data" / "resumes", ROOT / "data" / "job_descriptions"
RES.mkdir(parents=True, exist_ok=True); JD.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ job descriptions
JDS = {
    "JD01_Data_Analyst": {
        "title": "Data Analyst", "company": "Nimbus Retail Pvt Ltd (fictional)", "location": "Hyderabad (hybrid)",
        "experience": "1-4 years",
        "must": ["SQL", "Excel", "Power BI", "Python (pandas)", "Statistics"],
        "nice": ["DAX", "Tableau", "A/B testing", "Stakeholder communication", "ETL"],
        "about": "Own weekly sales and customer dashboards, answer ad-hoc business questions with SQL, and present insights to category managers.",
    },
    "JD02_ML_Engineer": {
        "title": "Machine Learning Engineer", "company": "FinEdge Analytics (fictional)", "location": "Bengaluru",
        "experience": "2-5 years",
        "must": ["Python", "scikit-learn", "Machine Learning", "SQL", "Model deployment"],
        "nice": ["XGBoost/LightGBM", "Docker", "MLflow", "AWS", "Feature engineering", "Deep Learning"],
        "about": "Build and deploy credit-risk and fraud models, own the feature pipeline, and monitor models in production.",
    },
    "JD03_GenAI_Engineer": {
        "title": "Generative AI Engineer", "company": "Kaveri AI Labs (fictional)", "location": "Pune / remote",
        "experience": "1-4 years",
        "must": ["Python", "LLM APIs", "Prompt engineering", "RAG", "Vector databases"],
        "nice": ["LangChain/LlamaIndex", "Agents", "FastAPI", "Evaluation of LLM outputs", "Fine-tuning"],
        "about": "Build retrieval-augmented assistants and agentic workflows on top of LLM APIs, with strong evaluation and guardrails.",
    },
}
for k, j in JDS.items():
    txt = (f"Job Title: {j['title']}\nCompany: {j['company']}\nLocation: {j['location']}\nExperience: {j['experience']}\n\n"
           f"About the role:\n{j['about']}\n\nMust-have skills:\n" + "\n".join(f"- {s}" for s in j["must"]) +
           "\n\nNice-to-have:\n" + "\n".join(f"- {s}" for s in j["nice"]) + "\n")
    (JD / f"{k}.txt").write_text(txt)

# ------------------------------------------------------------------ candidate building blocks
FIRST = ["Aarav", "Ananya", "Rohit", "Sneha", "Karthik", "Divya", "Vikram", "Pooja", "Arjun", "Meera", "Sai", "Lakshmi", "Rahul", "Keerthi",
         "Naveen", "Harika", "Aditya", "Priya", "Manoj", "Swathi", "Kiran", "Bhavana", "Suresh", "Nikhila", "Ravi", "Tejaswini", "Varun",
         "Shruti", "Abhishek", "Deepika", "Pranav", "Sravani", "Ajay", "Mounika", "Gopal", "Ishita", "Yash", "Revathi", "Imran", "Fatima",
         "Joseph", "Ayesha", "Siddharth", "Hema", "Nitin", "Kavya", "Ramesh", "Anjali"]
LAST = ["Reddy", "Sharma", "Rao", "Iyer", "Naidu", "Kulkarni", "Gupta", "Varma", "Menon", "Patel", "Khan", "Das", "Pillai", "Chowdary", "Joshi", "Singh"]
COLLEGES = ["JNTU Hyderabad", "Osmania University", "Andhra University", "VIT Vellore", "Anna University", "Pune University",
            "IIIT Hyderabad", "NIT Warangal", "Christ University", "Amity University"]
COMPANIES = ["Zentrix Solutions", "Bluepeak Analytics", "Orbit Retail", "Kestrel Fintech", "Lumen Health Tech", "Vayu Logistics",
             "Saffron Insurance", "Tarang Telecom", "Indus EdTech", "Coral Commerce"]

# evidence sentences per skill (what genuine experience looks like)
EVIDENCE = {
    "sql": ["Wrote SQL queries with window functions and CTEs on a 40M-row sales table to build weekly KPIs",
            "Optimised slow MySQL reports with indexes, cutting run time from 12 min to 40 s"],
    "excel": ["Built Excel models with XLOOKUP, pivot tables and Power Query for monthly budget variance",
              "Automated a 15-sheet MIS workbook in Excel, saving 6 hours a week"],
    "powerbi": ["Designed Power BI dashboards with DAX measures (YoY, rolling 12M) used by 30 category managers",
                "Built a star-schema data model in PowerBI and published reports to the Power BI Service"],
    "pandas": ["Cleaned and merged 12 CSV sources with Python pandas; automated the pipeline with scheduled scripts",
               "Used pandas and matplotlib for exploratory analysis of 2M customer transactions"],
    "stats": ["Ran A/B tests on checkout changes (t-tests, confidence intervals) and presented the uplift to leadership",
              "Applied hypothesis testing and regression to explain drivers of store-level sales"],
    "tableau": ["Created Tableau dashboards for regional operations"],
    "ml": ["Trained gradient-boosting (XGBoost, LightGBM) credit-default models; improved AUC from 0.71 to 0.79",
           "Built a churn classifier with scikit-learn pipelines, cross-validation and SHAP explanations"],
    "deploy": ["Deployed models as FastAPI services in Docker on AWS ECS with MLflow model registry",
               "Set up batch scoring jobs and drift monitoring for 3 production models"],
    "dl": ["Fine-tuned a CNN in TensorFlow for document classification (94% accuracy)",
           "Built an LSTM demand-forecasting model in PyTorch"],
    "llm": ["Built a RAG assistant over 3,000 policy PDFs using OpenAI and Claude APIs with a Chroma vector database",
            "Designed prompts with few-shot examples and JSON output schemas; reduced hallucinations with citation checks"],
    "agents": ["Created a LangChain agent with tool calling (SQL + web search) for analyst self-service",
               "Built an evaluation harness for LLM answers (faithfulness, relevance) with 200 golden questions"],
    "vector": ["Implemented semantic search with sentence embeddings in FAISS and Pinecone, hybrid with BM25"],
    "finetune": ["Fine-tuned a small open-source LLM with LoRA for support-ticket classification"],
    "frontend": ["Built React and TypeScript front-ends for an e-commerce site", "Improved Lighthouse performance score from 62 to 91"],
    "mech": ["Designed jigs and fixtures in SolidWorks; reduced machining time by 18%", "Led root-cause analysis on assembly-line defects"],
    "hr": ["Managed end-to-end recruitment for 120 positions per year", "Ran employee engagement surveys and onboarding programmes"],
}
SKILL_WORDS = {
    "sql": ["SQL", "MySQL", "PostgreSQL"], "excel": ["Excel", "Advanced Excel", "MS-Excel"], "powerbi": ["Power BI", "PowerBI", "DAX"],
    "pandas": ["Python", "Pandas", "NumPy"], "stats": ["Statistics", "Hypothesis testing", "A/B testing"], "tableau": ["Tableau"],
    "ml": ["Machine Learning", "scikit-learn", "XGBoost", "LightGBM"], "deploy": ["Docker", "FastAPI", "MLflow", "AWS"],
    "dl": ["Deep Learning", "TensorFlow", "PyTorch"], "llm": ["LLM", "Prompt Engineering", "OpenAI API", "Claude API", "RAG"],
    "agents": ["LangChain", "Agents", "LLM evaluation"], "vector": ["Vector DB", "FAISS", "Pinecone", "Embeddings"],
    "finetune": ["LoRA", "Fine-tuning"], "frontend": ["React", "TypeScript", "CSS"], "mech": ["SolidWorks", "AutoCAD", "Six Sigma"],
    "hr": ["Recruitment", "HRMS", "Payroll"],
}
PROFILES = {  # profile: (core skills, optional skills)
    "analyst": (["sql", "excel", "powerbi", "pandas", "stats"], ["tableau"]),
    "ml": (["pandas", "sql", "ml", "deploy", "stats"], ["dl"]),
    "genai": (["pandas", "llm", "vector", "agents"], ["finetune", "deploy", "ml"]),
    "frontend": (["frontend"], []), "mech": (["mech", "excel"], []), "hr": (["hr", "excel"], []),
}
# role weights for the recruiter's hidden judgement: how much each skill matters per JD
NEEDS = {
    "JD01_Data_Analyst": {"sql": 3, "excel": 2, "powerbi": 3, "pandas": 2, "stats": 2, "tableau": 0.5},
    "JD02_ML_Engineer": {"pandas": 2, "sql": 1.5, "ml": 3, "deploy": 3, "stats": 1, "dl": 1},
    "JD03_GenAI_Engineer": {"pandas": 1.5, "llm": 3, "vector": 2.5, "agents": 2.5, "finetune": 1, "deploy": 1},
}
EXP_RANGE = {"JD01_Data_Analyst": (1, 4), "JD02_ML_Engineer": (2, 5), "JD03_GenAI_Engineer": (1, 4)}

# 48 candidates: (profile, kind). kind: genuine | stuffer | undersell | junior | partial
plan = ([("analyst", "genuine")] * 7 + [("analyst", "stuffer")] * 3 + [("analyst", "undersell")] * 2 + [("analyst", "junior")] * 2 +
        [("ml", "genuine")] * 6 + [("ml", "stuffer")] * 2 + [("ml", "undersell")] * 2 + [("ml", "partial")] * 2 +
        [("genai", "genuine")] * 6 + [("genai", "stuffer")] * 3 + [("genai", "undersell")] * 2 + [("genai", "partial")] * 2 +
        [("frontend", "genuine")] * 3 + [("mech", "genuine")] * 3 + [("hr", "genuine")] * 3)
random.shuffle(plan)


def make_candidate(i, profile, kind):
    core, opt = PROFILES[profile]
    real = list(core) if kind in ("genuine", "undersell") else core[: max(1, len(core) - 2)] if kind == "partial" else core[:2] if kind == "stuffer" else core[:3]
    real += [o for o in opt if random.random() < .5]
    years = {"genuine": random.randint(2, 6), "undersell": random.randint(2, 5), "partial": random.randint(1, 3),
             "stuffer": random.randint(0, 2), "junior": 0}[kind]
    depth = {s: (1.0 if kind in ("genuine", "undersell") else .5 if kind in ("partial", "junior") else .25) for s in real}
    listed = set(real)
    if kind == "stuffer":                       # lists everything, evidence for little
        for p in ("analyst", "ml", "genai"):
            listed |= set(PROFILES[p][0])
    if kind == "undersell":                     # lists only a few words
        listed = set(real[:2])
    return {"id": f"C{i:03d}", "name": f"{FIRST[i % len(FIRST)]} {random.choice(LAST)}", "profile": profile, "kind": kind,
            "years": years, "real": real, "depth": depth, "listed": sorted(listed)}


def resume_text(c):
    lines = [c["name"], f"Email: {c['name'].split()[0].lower()}.{c['id'].lower()}@example.com | Phone: +91 9{random.randint(100000000, 999999999)} | "
             f"{random.choice(['Hyderabad', 'Bengaluru', 'Pune', 'Chennai', 'Vijayawada', 'Visakhapatnam'])}", ""]
    summary = {"analyst": "Data analyst who turns messy business data into decisions.",
               "ml": "Machine learning practitioner focused on models that ship.",
               "genai": "Builder of LLM-powered applications.",
               "frontend": "Front-end developer passionate about fast, accessible UIs.",
               "mech": "Mechanical engineer with manufacturing experience.", "hr": "HR professional with recruitment expertise."}[c["profile"]]
    if c["kind"] == "stuffer":
        summary = "Highly motivated professional skilled in Data Analytics, Machine Learning, Deep Learning, Generative AI, LLMs and Cloud."
    lines += ["SUMMARY", summary, ""]
    words = []
    for s in c["listed"]:
        words += random.sample(SKILL_WORDS[s], k=min(len(SKILL_WORDS[s]), 2 if c["kind"] != "undersell" else 1))
    lines += ["SKILLS", ", ".join(dict.fromkeys(words)), ""]
    lines += ["EXPERIENCE"]
    used = set()
    if c["years"] == 0:
        lines += ["Fresher. No full-time experience."]
    else:
        y_left, first = c["years"], True
        while y_left > 0:
            span = min(y_left, random.randint(1, 3))
            title = {"analyst": "Data Analyst", "ml": "ML Engineer" if first else "Data Scientist", "genai": "AI Engineer",
                     "frontend": "Front-end Developer", "mech": "Production Engineer", "hr": "HR Executive"}[c["profile"]]
            if c["kind"] == "stuffer":
                title = random.choice(["Business Associate", "Operations Executive", "MIS Executive"])
            lines.append(f"{title}, {random.choice(COMPANIES)} ({2025 - c['years'] + (c['years'] - y_left)} - {'Present' if y_left == span else 2025 - y_left + span})")
            ev = []
            for s in c["real"]:
                if random.random() < c["depth"][s]:
                    e = random.choice(EVIDENCE[s]); ev.append(e); used.add(e)
            if c["kind"] == "stuffer":
                ev = ["Prepared daily MIS reports in Excel", "Coordinated with teams to resolve customer escalations"]
            random.shuffle(ev)
            for e in (ev or ["Supported day-to-day team operations"])[:4]:
                lines.append(f"- {e}")
            y_left -= span; first = False
    lines.append("")
    if c["kind"] in ("junior", "partial", "undersell") or random.random() < .4:
        lines += ["PROJECTS"]
        for s in c["real"][:3]:
            fresh = [e for e in EVIDENCE[s] if e not in used]
            if fresh:
                e = random.choice(fresh); used.add(e)
                lines.append(f"- Project: {e[0].lower() + e[1:]}")
        lines.append("")
    deg = {"frontend": "B.Tech Computer Science", "mech": "B.Tech Mechanical Engineering", "hr": "MBA (HR)"}.get(
        c["profile"], random.choice(["B.Tech Computer Science", "B.Sc Statistics", "M.Tech Data Science", "B.Tech ECE", "MBA (Business Analytics)"]))
    lines += ["EDUCATION", f"{deg}, {random.choice(COLLEGES)}, {2025 - c['years'] - random.randint(0, 2)}", ""]
    if c["kind"] == "stuffer":
        lines += ["CERTIFICATIONS", "Online certificate in Data Science, AI and Machine Learning (6 weeks)", ""]
    return "\n".join(lines)


def recruiter_label(c, jd):
    """Hidden human judgement: evidence-weighted skill fit + experience fit, with a little human noise."""
    need = NEEDS[jd]
    fit = sum(w * c["depth"].get(s, 0) for s, w in need.items()) / sum(need.values())
    lo, hi = EXP_RANGE[jd]
    exp = 1.0 if lo <= c["years"] <= hi + 2 else .7 if c["years"] == lo - 1 or c["years"] > hi + 2 else .4
    score = fit * exp + random.uniform(-.06, .06)
    return "Shortlist" if score >= .62 else "Maybe" if score >= .38 else "Reject"


def write_pdf(text, path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    cv = canvas.Canvas(str(path), pagesize=A4); w, h = A4; y = h - 50
    import textwrap
    for raw in text.split("\n"):
        parts = textwrap.wrap(raw, 95, subsequent_indent="  ") or [""]
        for line in parts[:-1]:
            cv.setFont("Helvetica", 10); cv.drawString(45, y, line); y -= 14
        line = parts[-1]
        cv.setFont("Helvetica-Bold" if line.isupper() and line else "Helvetica", 11 if line.isupper() else 10)
        cv.drawString(45, y, line); y -= 14
        if y < 50:
            cv.showPage(); y = h - 50
    cv.save()


def write_docx(text, path):
    import docx
    d = docx.Document()
    for i, line in enumerate(text.split("\n")):
        if i == 0:
            d.add_heading(line, level=1)
        elif line.isupper() and line:
            d.add_heading(line.title(), level=2)
        else:
            d.add_paragraph(line)
    d.save(path)


cands, labels = [], []
for f in RES.glob("*"):
    f.unlink()
for i, (p, k) in enumerate(plan, start=1):
    c = make_candidate(i, p, k)
    text = resume_text(c)
    fmt = ["txt", "pdf", "docx"][i % 3]
    fname = f"{c['id']}_{c['name'].replace(' ', '_')}.{fmt}"
    if fmt == "txt":
        (RES / fname).write_text(text)
    elif fmt == "pdf":
        write_pdf(text, RES / fname)
    else:
        write_docx(text, RES / fname)
    cands.append({"id": c["id"], "file": fname, "profile": p, "kind": k, "years": c["years"]})
    for jd in JDS:
        labels.append({"candidate_id": c["id"], "jd": jd, "recruiter_decision": recruiter_label(c, jd)})

with open(ROOT / "data" / "recruiter_labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["candidate_id", "jd", "recruiter_decision"]); w.writeheader(); w.writerows(labels)
json.dump(cands, open(ROOT / "data" / "candidates_meta.json", "w"), indent=1)
json.dump(JDS, open(JD / "jd_structured.json", "w"), indent=1)
from collections import Counter
print(f"{len(cands)} resumes, {len(JDS)} JDs")
for jd in JDS:
    print(jd, Counter(l["recruiter_decision"] for l in labels if l["jd"] == jd))
