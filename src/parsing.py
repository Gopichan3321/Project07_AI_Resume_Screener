"""
parsing.py - read resumes (.txt / .pdf / .docx) and mask personal information.

PII masking happens BEFORE anything is sent to the LLM:
  * privacy: names, emails and phone numbers never leave your machine
  * fairness: the model can't be influenced by a candidate's name (gender, region, religion)
"""
import re
from pathlib import Path


def read_resume(path) -> str:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".pdf":
        from pypdf import PdfReader
        text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
        return re.sub(r"\n  (?=\S)", " ", text)              # re-join wrapped lines
    if ext == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(str(path)).paragraphs)
    raise ValueError(f"Unsupported file type: {ext}")


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(\+?\d{1,3}[\s-]?)?\(?\d{3,5}\)?[\s-]?\d{3,5}[\s-]?\d{3,5}")
URL = re.compile(r"(https?://\S+|linkedin\.com/\S+|github\.com/\S+)", re.I)


def mask_pii(text: str):
    """Returns (masked_text, name). Assumes the name is the first non-empty line (standard resume layout)."""
    lines = [l for l in text.splitlines()]
    first = next((l.strip() for l in lines if l.strip()), "")
    name = first if 1 <= len(first.split()) <= 4 and not any(ch.isdigit() for ch in first) else ""
    masked = text
    if name:
        masked = masked.replace(first, "[CANDIDATE]", 1)
        for part in name.split():
            if len(part) > 2:
                masked = re.sub(rf"\b{re.escape(part)}\b", "[NAME]", masked)
    masked = EMAIL.sub("[EMAIL]", masked)
    masked = URL.sub("[LINK]", masked)
    masked = PHONE.sub(lambda m: "[PHONE]" if len(re.sub(r"\D", "", m.group())) >= 10 else m.group(), masked)
    return masked, name
