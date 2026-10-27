"""
"Insights" tab for the Job Match app.

Usage in app.py:

    from machines.ats_tab import render_ats_tab

    tab_jobs, tab_candidates, tab_ats = st.tabs(["Find jobs", "Find candidates", "Insights"])
    ...
    with tab_ats:
        render_ats_tab()

Part 1 explains how a traditional ATS works (illustrative numbers, sourced survey figures).
Part 2 compares exact keyword search with Machines Match on the real candidates and job ads in Cosmos DB.

Reads the project's .env.local: COSMOS_ENDPOINT, COSMOS_KEY, COSMOS_DATABASE,
COSMOS_CVS_CONTAINER (candidates) and COSMOS_ADS_CONTAINER (job ads).
"""

import os

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from azure.cosmos import CosmosClient

from pathlib import Path

# Load the project's settings from .env.local next to this file,
# so it works no matter which folder the app is started from.
_HERE = Path(__file__).resolve().parent
_ENV_FILE = _HERE / ".env.local"
try:
    from dotenv import dotenv_values
    # Read the file directly, so empty variables set elsewhere in the app can't hide its values
    _FILE_SETTINGS = {k: v for k, v in dotenv_values(_ENV_FILE).items() if v}
    _DOTENV_OK = True
except ImportError:
    _FILE_SETTINGS = {}
    _DOTENV_OK = False


def setting(name: str, default: str | None = None) -> str | None:
    """A value from .env.local first, then from the environment, then the default."""
    value = _FILE_SETTINGS.get(name) or os.getenv(name) or default
    return value.strip() if isinstance(value, str) else value


# =============================================================================
# Part 1: How a traditional ATS works
# =============================================================================

def funnel_chart(df: pd.DataFrame, color: str) -> alt.Chart:
    """Horizontal bar 'funnel': one bar per step, widest at the top."""
    return (
        alt.Chart(df)
        .mark_bar(color=color, cornerRadiusEnd=4)
        .encode(
            x=alt.X("Candidates:Q", title="Candidates"),
            y=alt.Y("Step:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)),
            tooltip=["Step", "Candidates", "What happens"],
        )
        .properties(height=220)
    ) + (
        alt.Chart(df)
        .mark_text(align="left", dx=4)
        .encode(x="Candidates:Q", y=alt.Y("Step:N", sort=None), text="Candidates:Q")
    )


def keyword_match(required: list[str], candidate_skills: list[str]) -> list[str]:
    """Exact keyword matching, the way a simple ATS filter works."""
    skills = {s.lower() for s in candidate_skills}
    return [r for r in required if r.lower() in skills]


def _render_explainer():
    # ------------------------------------------------------------------ 1
    st.subheader("1. How a traditional ATS works")

    steps = st.columns(4)
    steps[0].markdown("**① Parse**  \nThe CV is converted to text and fields.")
    steps[1].markdown("**② Knockout questions**  \nWork permit, location, licences.")
    steps[2].markdown("**③ Keyword search**  \nRecruiter searches for exact words.")
    steps[3].markdown("**④ Manual skim**  \nRecruiter reads until the shortlist is full.")

    st.info(
        "**Myth vs reality.** You often hear that \"75% of CVs are rejected by the ATS\". "
        "That figure has no verifiable source. Recruiters say most systems do **not** "
        "auto-reject on keywords; the real problem is **volume**: a popular data role can get "
        "2,000+ applications, so recruiters stop reading once they have enough candidates."
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Recruiters whose ATS does not auto-reject on format or keywords", "92%")
    c2.metric("Use knockout filters (permit, licence, location)", "100%")
    c3.metric("Ignore the ATS's automated fit score", "56%")
    st.caption("Source: Enhancv interviews with 25 US recruiters (2025). Small, qualitative sample "
               "from a company selling CV tools, so treat it as indicative.")

    st.markdown("##### Example: 1,000 applications, traditional process")
    st.caption("Illustrative numbers to show the shape of the problem, not measured data.")
    ats = pd.DataFrame({
        "Step": ["Applications", "Pass knockout questions", "Actually read by a recruiter", "Shortlisted"],
        "Candidates": [1000, 800, 150, 10],
        "What happens": [
            "Everyone who applied",
            "Fail permit / location / licence",
            "Recruiter runs out of time; late or oddly worded CVs are never opened",
            "Chosen from the CVs that happened to be read",
        ],
    })
    st.altair_chart(funnel_chart(ats, "#9ca3af"), width="stretch")
    st.warning("**650 eligible candidates are never looked at**, not because they were a bad fit, "
               "but because nobody had time to read them.")

    # ------------------------------------------------------------------ 2
    st.subheader("2. The keyword problem")
    st.caption("Illustrative example. Try changing the skills.")

    col_job, col_cv = st.columns(2)
    required = col_job.text_input("Job requires", "Python, SQL, Azure", key="ats_demo_required")
    candidate = col_cv.text_input("Candidate wrote", "PySpark, T-SQL, Azure Data Factory, Databricks", key="ats_demo_candidate")

    req_list = [s.strip() for s in required.split(",") if s.strip()]
    cv_list = [s.strip() for s in candidate.split(",") if s.strip()]
    found = keyword_match(req_list, cv_list)

    k1, k2 = st.columns(2)
    with k1:
        st.markdown("**Exact keyword search (ATS)**")
        st.metric("Keywords found", f"{len(found)} / {len(req_list)}")
        if len(found) < len(req_list):
            st.error("Ranked low or missed: the words don't match exactly.")
        else:
            st.success("All keywords found.")
    with k2:
        st.markdown("**Meaning-based matching (Machines Match)**")
        st.markdown(
            "Embeddings place *PySpark* close to *Python*, *T-SQL* close to *SQL* and "
            "*Azure Data Factory* close to *Azure*, even across Swedish and English."
        )
        st.success("Recognised as a strong match, with the evidence shown.")

    # ------------------------------------------------------------------ 3
    st.subheader("3. How Machines Match does it")

    steps = st.columns(4)
    steps[0].markdown("**① Structure**  \nEvery CV becomes the same format: profile, experience, education, skills.")
    steps[1].markdown("**② Embed**  \nSkills, experience and the full profile are turned into vectors.")
    steps[2].markdown("**③ Score all**  \nEvery eligible candidate is compared with the job (cosine similarity).")
    steps[3].markdown("**④ Explain**  \nTop 10 with matched and missing skills, not just a number.")

    st.markdown("##### Example: the same 1,000 applications with Machines Match")
    st.caption("Illustrative numbers.")
    ours = pd.DataFrame({
        "Step": ["Applications", "Pass knockout questions", "Scored by Machines Match", "Top 10 shown with evidence"],
        "Candidates": [1000, 800, 800, 10],
        "What happens": [
            "Everyone who applied",
            "Same legal filters as before",
            "Every eligible CV is compared, regardless of when it arrived or how it is worded",
            "Ranked by fit, each with matched and missing skills",
        ],
    })
    st.altair_chart(funnel_chart(ours, "#6366f1"), width="stretch")
    st.success("**All 800 eligible candidates are considered**, and the recruiter starts with the 10 best.")

    # ------------------------------------------------------------------ 4
    st.subheader("4. Side by side")
    st.table(pd.DataFrame({
        "": ["Who gets considered", "How skills are matched", "Synonyms and Swedish/English",
             "Why a candidate ranks high", "Name and gender influence the score", "Final decision"],
        "Traditional ATS": ["Whoever the recruiter has time to read", "Exact keywords",
                            "Missed", "Not shown", "Possible during manual skim", "Recruiter"],
        "Machines Match": ["Every eligible candidate", "Meaning (embeddings)",
                     "Understood", "Matched and missing skills shown",
                     "No: tested with identical CVs under different names", "Recruiter"],
    }))
    st.caption("Machines Match supports the recruiter; it ranks and explains, it does not decide who is hired.")

    with st.expander("Sources"):
        st.markdown(
            "- [Study reveals ATS rarely auto-rejects CVs, debunks 75% myth – IT Brief UK]"
            "(https://itbrief.co.uk/story/study-reveals-ats-rarely-auto-rejects-cvs-debunks-75-myth)\n"
            "- [The 75% ATS rejection myth shattered – press release via WBOC]"
            "(https://www.wboc.com/online_features/press_releases/the-75-ats-rejection-myth-shattered-92-of-recruiters-confirm-applicant-tracking-systems-do-not/article_f141f112-dc9e-5082-9be5-1ea7b6444456.html)"
        )

# =============================================================================
# Part 2: Keyword search vs Machines Match on our real data
# =============================================================================

# ---- Field names: change here if your documents use other names -------------
CANDIDATE_EMBEDDING = "profile_embedding"
JOB_EMBEDDING = "embedding"


# ---- Data loading -----------------------------------------------------------
@st.cache_resource
def get_database():
    endpoint = setting("COSMOS_ENDPOINT") or setting("COSMOS_URL")
    key = setting("COSMOS_KEY")
    if not endpoint or not key:
        if not _DOTENV_OK:
            raise RuntimeError("python-dotenv is not installed in this environment. Run: pip install python-dotenv")
        if not _ENV_FILE.exists():
            raise RuntimeError(f"File not found: `{_ENV_FILE}`")
        missing = [n for n, v in (("COSMOS_ENDPOINT", endpoint), ("COSMOS_KEY", key)) if not v]
        raise RuntimeError(f"{', '.join(missing)} is empty in `{_ENV_FILE}`. "
                           f"Found these settings in the file: {', '.join(sorted(_FILE_SETTINGS)) or 'none'}")
    client = CosmosClient(endpoint, credential=key)
    return client.get_database_client(setting("COSMOS_DATABASE", "Machines_db"))


CANDIDATE_CONTAINER = setting("COSMOS_CVS_CONTAINER") or setting("CANDIDATE_CONTAINER", "cvs")
JOB_CONTAINER = setting("COSMOS_ADS_CONTAINER") or setting("JOB_CONTAINER", "ads")


@st.cache_data(ttl=600)
def load_candidates() -> pd.DataFrame:
    container = get_database().get_container_client(CANDIDATE_CONTAINER)
    query = f"SELECT c.id, c.skills, c.experience, c.{CANDIDATE_EMBEDDING}, c.embedding FROM c"
    docs = list(container.query_items(query, enable_cross_partition_query=True))
    for d in docs:
        d["emb"] = d.get(CANDIDATE_EMBEDDING) or d.get("embedding")
    df = pd.DataFrame(docs)
    if df.empty:
        return df
    return df[df["emb"].apply(lambda e: isinstance(e, list) and len(e) > 0)].reset_index(drop=True)


@st.cache_data(ttl=600)
def load_job_list() -> pd.DataFrame:
    container = get_database().get_container_client(JOB_CONTAINER)
    query = "SELECT c.id, c.title, c.employer, c.municipality FROM c"
    return pd.DataFrame(list(container.query_items(query, enable_cross_partition_query=True)))


@st.cache_data(ttl=600)
def load_job(job_id: str) -> dict:
    container = get_database().get_container_client(JOB_CONTAINER)
    query = (f"SELECT c.id, c.title, c.employer, c.description, c.must_have_skills, "
             f"c.{JOB_EMBEDDING} AS emb FROM c WHERE c.id = @id")
    items = list(container.query_items(query, parameters=[{"name": "@id", "value": job_id}],
                                       enable_cross_partition_query=True))
    return items[0]


# ---- Matching ---------------------------------------------------------------
def cosine_scores(job_vector: list, candidate_vectors: pd.Series) -> np.ndarray:
    matrix = np.array(candidate_vectors.tolist(), dtype=float)
    job = np.array(job_vector, dtype=float)
    return (matrix @ job) / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(job))


def keyword_hits(skills: list, keywords: list[str]) -> list[str]:
    """Exact, case-insensitive keyword match against the candidate's skill list."""
    candidate = {str(s).strip().lower() for s in (skills or [])}
    return [k for k in keywords if k.lower() in candidate]


def _render_comparison():
    st.caption("Same candidates, same job ad. Two ways of finding the right people.")

    try:
        candidates = load_candidates()
        jobs = load_job_list()
    except Exception as e:
        st.error(f"Could not load data from Cosmos DB: {e}")
        return

    if candidates.empty:
        st.error("No candidates with embeddings found. Run the embedding step and upload to Cosmos first.")
        return

    # Job picker
    jobs["label"] = jobs["title"].fillna("?") + " – " + jobs["employer"].fillna("?")
    search = st.text_input("Search job ads", "data", key="ats_job_search")
    options = jobs[jobs["label"].str.contains(search, case=False, na=False)]
    if options.empty:
        st.warning("No job ads match that search.")
        return
    choice = st.selectbox("Job ad", options["label"].tolist(), key="ats_job_choice")
    job = load_job(options.loc[options["label"] == choice, "id"].iloc[0])

    with st.expander("Job description"):
        st.write(job.get("description") or "No description.")

    # Dimension check: CVs and jobs must come from the same embedding model
    if len(job["emb"]) != len(candidates["emb"].iloc[0]):
        st.error(f"Embedding size mismatch: job has {len(job['emb'])} numbers, candidates have "
                 f"{len(candidates['emb'].iloc[0])}. They must use the same embedding model.")
        return

    # Keywords a recruiter would search for
    default_keywords = ", ".join(job.get("must_have_skills") or []) or "Python, SQL, Azure"
    keywords_text = st.text_input("Keywords the recruiter searches for", default_keywords, key=f"ats_keywords_{job['id']}")
    keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]

    col_a, col_b = st.columns(2)
    keyword_mode = col_a.radio("Keyword search requires", ["all keywords", "at least one keyword"],
                               horizontal=True, key="ats_keyword_mode")
    top_n = col_b.slider("Machines Match shortlist size", 5, 30, 10, key="ats_top_n")

    # Score everyone
    df = candidates.copy()
    df["cv_match_score"] = cosine_scores(job["emb"], df["emb"])
    df["keywords_found"] = df["skills"].apply(lambda s: keyword_hits(s, keywords))
    df["n_found"] = df["keywords_found"].apply(len)
    need = len(keywords) if keyword_mode == "all keywords" else 1
    df["found_by_keywords"] = df["n_found"] >= need
    df = df.sort_values("cv_match_score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    df["in_cv_match_top"] = df["rank"] <= top_n

    top = df[df["in_cv_match_top"]]
    missed = top[~top["found_by_keywords"]]

    # ---- 1. Headline numbers ----------------------------------------------------
    st.subheader("1. Who does each method find?")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Candidates in the pool", len(df))
    m2.metric("Found by keyword search", int(df["found_by_keywords"].sum()))
    m3.metric(f"Machines Match top {top_n}", len(top))
    m4.metric(f"Top {top_n} missed by keywords", len(missed),
              help="Strong matches that an exact keyword search would not return.")

    counts = pd.DataFrame({
        "Method": ["Keyword search", f"Machines Match top {top_n}", "Both"],
        "Candidates": [int(df["found_by_keywords"].sum()), len(top),
                       int((df["found_by_keywords"] & df["in_cv_match_top"]).sum())],
    })
    st.altair_chart(
        alt.Chart(counts).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("Candidates:Q"),
            y=alt.Y("Method:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)),
            color=alt.Color("Method:N", legend=None,
                            scale=alt.Scale(range=["#9ca3af", "#6366f1", "#10b981"])),
            tooltip=["Method", "Candidates"],
        ).properties(height=160),
        width="stretch",
    )

    # ---- 2. Score distribution --------------------------------------------------
    st.subheader("2. Machines Match score for every candidate")
    st.caption("Every candidate gets a score. Colour shows whether keyword search would have found them.")
    cutoff = df.loc[df["rank"] == top_n, "cv_match_score"].iloc[0] if len(df) >= top_n else df["cv_match_score"].min()

    hist = alt.Chart(df.assign(
        keyword_result=np.where(df["found_by_keywords"], "Found by keywords", "Not found by keywords"))
    ).mark_bar(opacity=0.85).encode(
        x=alt.X("cv_match_score:Q", bin=alt.Bin(maxbins=40), title="Machines Match score (cosine similarity)"),
        y=alt.Y("count():Q", stack=True, title="Candidates"),
        color=alt.Color("keyword_result:N", title=None,
                        scale=alt.Scale(domain=["Found by keywords", "Not found by keywords"],
                                        range=["#10b981", "#9ca3af"])),
    )
    rule = alt.Chart(pd.DataFrame({"x": [cutoff]})).mark_rule(color="#6366f1", strokeDash=[4, 4]).encode(x="x:Q")
    st.altair_chart((hist + rule).properties(height=260), width="stretch")
    st.caption(f"Dashed line: score of candidate #{top_n}. Everything to the right is in the Machines Match shortlist.")

    # ---- 3. The shortlist -------------------------------------------------------
    st.subheader(f"3. Machines Match top {top_n}")
    shortlist = top.assign(
        candidate=top["id"].str[:8],
        score=top["cv_match_score"].round(3),
        keyword_search=np.where(top["found_by_keywords"], "✅ found", "❌ missed"),
        keywords_matched=top["keywords_found"].apply(lambda k: ", ".join(k) or "–"),
        latest_role=top["experience"].apply(
            lambda e: (e[0].get("title") or "–") if isinstance(e, list) and e else "–"),
        top_skills=top["skills"].apply(lambda s: ", ".join((s or [])[:8])),
    )[["rank", "candidate", "score", "keyword_search", "keywords_matched", "latest_role", "top_skills"]]
    st.dataframe(shortlist, hide_index=True, width="stretch")
    st.caption("Candidates are shown by anonymous id during screening.")

    if not missed.empty:
        st.success(f"**{len(missed)} of the top {top_n}** would not have appeared in a keyword search for "
                   f"\"{keywords_text}\". Their CVs describe the same skills in other words.")

    # ---- 4. Keyword hits that rank low ------------------------------------------
    st.subheader("4. Found by keywords, but a weak fit")
    weak = df[df["found_by_keywords"] & ~df["in_cv_match_top"]].tail(5)
    if weak.empty:
        st.write("Every keyword hit is also in the Machines Match shortlist.")
    else:
        st.caption("These candidates contain the keywords, but their overall profile matches the job less well.")
        st.dataframe(weak.assign(candidate=weak["id"].str[:8], score=weak["cv_match_score"].round(3),
                                 top_skills=weak["skills"].apply(lambda s: ", ".join((s or [])[:8])))
                     [["rank", "candidate", "score", "top_skills"]],
                     hide_index=True, width="stretch")


# =============================================================================
# Entry point
# =============================================================================

def render_ats_tab():
    st.title("Insights")
    st.caption("How a traditional ATS finds candidates, and how Machines Match does it differently.")
    view = st.segmented_control(
        "View",
        ["ATS", "Machines Match"],
        default="ATS",
        label_visibility="collapsed",
        key="ats_view",
    ) or "ATS"
    if view == "ATS":
        _render_explainer()
    else:
        _render_comparison()