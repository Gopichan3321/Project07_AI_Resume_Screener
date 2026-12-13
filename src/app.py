"""
app.py - Streamlit UI for the AI Resume Screener.

  pip install streamlit
  streamlit run src/app.py

Paste or upload a job description, upload resumes (PDF / DOCX / TXT), click Screen.
Runs on Claude if API_KEY is set in config.py, otherwise in demo mode.
"""
import sys, tempfile
from pathlib import Path
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import config
from llm import get_backend
from screener import screen, ranking_table, skill_matrix, export

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="AI Resume Screener", page_icon="🧑‍💼", layout="wide")
st.title("🧑‍💼 AI Resume Screener")
backend = get_backend()
st.caption(f"Mode: **{backend.name}**" + ("  ·  add your key in `src/config.py` to use Claude" if config.DEMO_MODE else f"  ·  model {config.MODEL}"))

left, right = st.columns([1, 1])
with left:
    samples = sorted((ROOT / "data" / "job_descriptions").glob("*.txt"))
    pick = st.selectbox("Sample job description", ["(paste your own)"] + [p.stem for p in samples])
    default = (ROOT / "data" / "job_descriptions" / f"{pick}.txt").read_text() if pick != "(paste your own)" else ""
    jd_text = st.text_area("Job description", default, height=300)
with right:
    files = st.file_uploader("Resumes (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"], accept_multiple_files=True)
    use_samples = st.checkbox("Use the 48 sample resumes instead", value=not files)

if st.button("Screen candidates", type="primary", disabled=not jd_text.strip()):
    tmp = Path(tempfile.mkdtemp())
    if use_samples or not files:
        paths = sorted((ROOT / "data" / "resumes").iterdir())
    else:
        paths = []
        for f in files:
            p = tmp / f.name; p.write_bytes(f.getbuffer()); paths.append(p)
    bar = st.progress(0.0, "Screening ...")
    jd, results = screen(jd_text, paths, backend, progress=lambda m: bar.progress(min(1.0, int(m.split()[1].split("/")[0]) / len(paths)), m))
    bar.empty()

    c1, c2, c3 = st.columns(3)
    rec = [r["recommendation"] for r in results]
    c1.metric("Shortlist", rec.count("Shortlist")); c2.metric("Maybe", rec.count("Maybe")); c3.metric("Reject", rec.count("Reject"))
    st.subheader("Ranking")
    st.dataframe(ranking_table(results), use_container_width=True, hide_index=True)
    st.subheader("Skill matrix (✔ met · ~ listed only · ✘ missing)")
    st.dataframe(skill_matrix(jd, results), use_container_width=True, hide_index=True)
    st.subheader("Top candidates")
    for r in results[:5]:
        with st.expander(f"#{r['rank']} {r['candidate_id']} · {r['final_score']:.0f} · {r['recommendation']}"):
            a = r["assessment"]
            st.write(a["summary"])
            st.markdown("**Must-have evidence**")
            for c in a["must_have"]:
                st.markdown(f"- {'✔' if c['status'] == 'met' else '~' if c['status'] == 'partial' else '✘'} **{c['skill']}**: {c['evidence'] or '-'}")
            if r["questions"]:
                st.markdown("**Interview questions**")
                for q in r["questions"]:
                    st.markdown(f"- {q['question']}")
    x = export(jd, results, tmp, "screening", backend.name)
    st.download_button("Download Excel report", x.read_bytes(), file_name="screening.xlsx")
    if backend.name == "claude":
        st.caption(f"API calls {backend.usage['calls']} · est. cost ${backend.cost_estimate():.2f}")
