"""
prompts.py - system prompts and JSON schemas for every LLM step.

Structured output: each step forces Claude to answer through a "tool" whose
input_schema is the JSON schema below, so we always get valid, typed JSON back.
"""

SYSTEM_EXTRACT = """You are an expert technical recruiter's assistant. You extract facts from a resume into structured JSON.

Rules:
- Use ONLY what the resume says. Never guess or infer skills that are not written.
- For every skill, decide the evidence strength:
  * "strong": the skill is used in a concrete work or project bullet with an outcome (numbers, scale, deployment)
  * "some": the skill appears in a work or project bullet but without detail
  * "listed_only": the skill appears only in a skills list or summary
- Quote short evidence (max 20 words) exactly from the resume.
- Count total years of professional experience from the job dates (internships count as 0.5). A fresher has 0.
- The candidate's name and contact details have been removed on purpose. Ignore placeholders like [NAME]."""

SYSTEM_JD = """You turn a job description into structured hiring requirements. Use only what the JD states."""

SYSTEM_JUDGE = """You are a fair, evidence-driven hiring screener. You compare ONE candidate profile against ONE job description.

Scoring rubric (overall_score, 0-100):
- 85-100: meets all must-haves with strong evidence, relevant experience in range, several nice-to-haves
- 70-84: meets most must-haves with real evidence; minor gaps that are trainable
- 45-69: partial fit: some must-haves only listed or missing, or experience clearly outside the range
- 0-44: poor fit: most must-haves missing or not evidenced

Rules:
- A skill that is ONLY listed (no work or project evidence) counts as "partial", never "met".
- Long skill lists without matching experience are a red flag (keyword stuffing).
- Judge only job-relevant evidence. Ignore name, gender, age, religion, location, college prestige and employment gaps.
- Every "met" or "partial" status must quote evidence from the candidate profile. If there is none, the status is "missing".
- Be calibrated and consistent: two candidates with the same evidence must get the same score."""

SYSTEM_QUESTIONS = """You write sharp, practical interview questions for a shortlisted candidate.
Probe the candidate's specific claims (to verify depth) and the specific gaps against the job. No generic questions."""

EVIDENCE = {"type": "string", "enum": ["strong", "some", "listed_only"]}

RESUME_SCHEMA = {
    "type": "object",
    "properties": {
        "current_title": {"type": "string"},
        "total_years_experience": {"type": "number"},
        "education": {"type": "array", "items": {"type": "object", "properties": {
            "degree": {"type": "string"}, "institution": {"type": "string"}, "year": {"type": "string"}}, "required": ["degree"]}},
        "skills": {"type": "array", "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "evidence_strength": EVIDENCE, "evidence": {"type": "string"}},
            "required": ["name", "evidence_strength", "evidence"]}},
        "projects": {"type": "array", "items": {"type": "string"}},
        "certifications": {"type": "array", "items": {"type": "string"}},
        "red_flags": {"type": "array", "items": {"type": "string"}, "description": "e.g. keyword stuffing, unexplained claims"},
    },
    "required": ["current_title", "total_years_experience", "skills", "education"],
}

JD_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "min_years": {"type": "number"}, "max_years": {"type": "number"},
        "must_have": {"type": "array", "items": {"type": "string"}},
        "nice_to_have": {"type": "array", "items": {"type": "string"}},
        "responsibilities": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "min_years", "max_years", "must_have", "nice_to_have"],
}

COVERAGE_ITEM = {"type": "object", "properties": {
    "skill": {"type": "string"}, "status": {"type": "string", "enum": ["met", "partial", "missing"]}, "evidence": {"type": "string"}},
    "required": ["skill", "status", "evidence"]}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "must_have": {"type": "array", "items": COVERAGE_ITEM},
        "nice_to_have": {"type": "array", "items": COVERAGE_ITEM},
        "experience_fit": {"type": "string", "enum": ["in_range", "slightly_below", "slightly_above", "far_below", "far_above"]},
        "overall_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "recommendation": {"type": "string", "enum": ["Shortlist", "Maybe", "Reject"]},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "red_flags": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string", "description": "2 sentences a hiring manager can read in 10 seconds"},
    },
    "required": ["must_have", "nice_to_have", "experience_fit", "overall_score", "recommendation", "strengths", "gaps", "summary"],
}

QUESTIONS_SCHEMA = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": {"type": "object", "properties": {
        "question": {"type": "string"}, "purpose": {"type": "string", "enum": ["verify_claim", "probe_gap", "role_scenario"]}},
        "required": ["question", "purpose"]}}},
    "required": ["questions"],
}
