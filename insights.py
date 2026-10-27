"""Insights page: how a traditional ATS finds candidates, and how Machines Match does it differently.

Part 1 explains how a traditional ATS works (illustrative numbers, sourced survey figures).
Part 2 compares exact keyword search with Machines Match on the real candidates and job ads in Cosmos DB.
"""

import altair as alt
import pandas as pd
import streamlit as st

from landing import footer
from machines.clients import cosmos_container
from machines.config import get_settings
from machines.matching.ranking import get_match_level

# Chart colours from design/DESIGN.md
ATS_COLOR = "#6f82a5"
OURS_COLOR = "#8b7bff"
BOTH_COLOR = "#2ee6a6"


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
        .mark_text(align="left", dx=4, color="#aab9d2")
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
    steps[0].markdown("**1. Parse**  \nThe CV is converted to text and fields.")
    steps[1].markdown("**2. Knockout questions**  \nWork permit, location, licences.")
    steps[2].markdown("**3. Keyword search**  \nRecruiter searches for exact words.")
    steps[3].markdown("**4. Manual skim**  \nRecruiter reads until the shortlist is full.")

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
    st.altair_chart(funnel_chart(ats, ATS_COLOR), width="stretch")
    st.warning("**650 eligible candidates are never looked at**, not because they were a bad fit, "
               "but because nobody had time to read them.")

    # ------------------------------------------------------------------ 2
    st.subheader("2. The keyword problem")
    st.caption("Illustrative example. Try changing the skills.")

    col_job, col_cv = st.columns(2)
    required = col_job.text_input("Job requires", "Python, SQL, Azure", key="ats_demo_required")
    candidate = col_cv.text_input("Candidate wrote", "PySpark, T-SQL, Azure Data Factory, Databricks", key="ats_demo_candidate")

    req_list = _split(required)
    found = keyword_match(req_list, _split(candidate))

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
    steps[0].markdown("**1. Structure**  \nEvery CV becomes the same format: profile, experience, education, skills.")
    steps[1].markdown("**2. Embed**  \nSkills, experience and the full profile are turned into vectors.")
    steps[2].markdown("**3. Score all**  \nEvery eligible candidate is compared with the job (cosine similarity).")
    steps[3].markdown("**4. Explain**  \nTop 10 with matched and missing skills, not just a number.")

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
    st.altair_chart(funnel_chart(ours, OURS_COLOR), width="stretch")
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

MAX_JOB_OPTIONS = 50


@st.cache_data(ttl=600)
def search_jobs(text: str) -> list[dict]:
    """Job ads whose title contains the text, for the job picker."""
    query = f"""
    SELECT TOP {MAX_JOB_OPTIONS} c.id, c.title, c.employer FROM c
    WHERE CONTAINS(c.title, @text, true)
    """
    return list(cosmos_container(get_settings().cosmos_ads_container).query_items(
        query, parameters=[{"name": "@text", "value": text}], enable_cross_partition_query=True
    ))


@st.cache_data(ttl=600)
def load_job(job_id: str) -> dict:
    query = "SELECT c.id, c.title, c.employer, c.description, c.embedding FROM c WHERE c.id = @id"
    items = cosmos_container(get_settings().cosmos_ads_container).query_items(
        query, parameters=[{"name": "@id", "value": job_id}], enable_cross_partition_query=True
    )
    return next(iter(items))


@st.cache_data(ttl=600)
def score_candidates(job_id: str) -> pd.DataFrame:
    """Every candidate in the pool with its cosine similarity to the ad, computed in Cosmos.

    Name, email and pdf are never selected; the vectors stay in Cosmos.
    """
    query = """
    SELECT c.id, c.skills, c.experience, VectorDistance(c.embedding, @embedding) AS score
    FROM c WHERE IS_DEFINED(c.embedding)
    """
    docs = cosmos_container(get_settings().cosmos_cvs_container).query_items(
        query,
        parameters=[{"name": "@embedding", "value": load_job(job_id)["embedding"]}],
        enable_cross_partition_query=True,
    )
    return pd.DataFrame(list(docs))


def keyword_hits(skills: list, keywords: list[str]) -> list[str]:
    """Exact, case-insensitive keyword match against the candidate's skill list."""
    candidate = {str(s).strip().lower() for s in (skills or [])}
    return [k for k in keywords if k.lower() in candidate]


def _split(text: str) -> list[str]:
    return [s.strip() for s in text.split(",") if s.strip()]


def _render_comparison():
    st.caption("Same candidates, same job ad. Two ways of finding the right people.")

    # Job picker
    search = st.text_input("Search job ads by title", "data", key="ats_job_search")
    try:
        jobs = search_jobs(search.strip())
    except Exception as e:
        st.error(f"Could not load job ads from Cosmos DB: {e}")
        return
    if not jobs:
        st.warning("No job ads match that search.")
        return
    labels = {f"{j['title']} – {j.get('employer') or '?'}": j["id"] for j in jobs}
    choice = st.selectbox("Job ad", list(labels), key="ats_job_choice")
    job = load_job(labels[choice])

    with st.expander("Job description"):
        st.write(job.get("description") or "No description.")

    # Keywords a recruiter would search for
    keywords_text = st.text_input(
        "Keywords the recruiter searches for", placeholder="e.g. Python, SQL, Azure", key=f"ats_keywords_{job['id']}"
    )
    keywords = _split(keywords_text)
    if not keywords:
        st.info("Type the keywords a recruiter would search for in this ad, separated by commas.")
        return

    col_a, col_b = st.columns(2)
    keyword_mode = col_a.radio("Keyword search requires", ["all keywords", "at least one keyword"],
                               horizontal=True, key="ats_keyword_mode")
    top_n = col_b.slider("Machines Match shortlist size", 5, 30, 10, key="ats_top_n")

    # Score everyone
    try:
        df = score_candidates(job["id"])
    except Exception as e:
        st.error(f"Could not load candidates from Cosmos DB: {e}")
        return
    if df.empty:
        st.error("No candidates with embeddings found. Load the CVs into Cosmos first.")
        return

    df = df.rename(columns={"score": "cv_match_score"})
    df["keywords_found"] = df["skills"].apply(lambda s: keyword_hits(s, keywords))
    need = len(keywords) if keyword_mode == "all keywords" else 1
    df["found_by_keywords"] = df["keywords_found"].apply(len) >= need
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
                            scale=alt.Scale(range=[ATS_COLOR, OURS_COLOR, BOTH_COLOR])),
            tooltip=["Method", "Candidates"],
        ).properties(height=160),
        width="stretch",
    )

    # ---- 2. Score distribution --------------------------------------------------
    st.subheader("2. Machines Match score for every candidate")
    st.caption("Every candidate gets a score. Colour shows whether keyword search would have found them.")
    cutoff = df["cv_match_score"].iloc[min(top_n, len(df)) - 1]

    hist = alt.Chart(df.assign(
        keyword_result=df["found_by_keywords"].map({True: "Found by keywords", False: "Not found by keywords"}))
    ).mark_bar(opacity=0.85).encode(
        x=alt.X("cv_match_score:Q", bin=alt.Bin(maxbins=40), title="Machines Match score (cosine similarity)"),
        y=alt.Y("count():Q", stack=True, title="Candidates"),
        color=alt.Color("keyword_result:N", title=None,
                        scale=alt.Scale(domain=["Found by keywords", "Not found by keywords"],
                                        range=[BOTH_COLOR, ATS_COLOR])),
    )
    rule = alt.Chart(pd.DataFrame({"x": [cutoff]})).mark_rule(color=OURS_COLOR, strokeDash=[4, 4]).encode(x="x:Q")
    st.altair_chart((hist + rule).properties(height=260), width="stretch")
    st.caption(f"Dashed line: score of candidate #{top_n}. Everything to the right is in the Machines Match shortlist.")

    # ---- 3. The shortlist -------------------------------------------------------
    st.subheader(f"3. Machines Match top {top_n}")
    shortlist = top.assign(
        candidate=top["id"].str[:8],
        score=top["cv_match_score"].round(3),
        match=top["cv_match_score"].apply(get_match_level),
        keyword_search=top["found_by_keywords"].map({True: "✅ found", False: "❌ missed"}),
        keywords_matched=top["keywords_found"].apply(lambda k: ", ".join(k) or "–"),
        latest_role=top["experience"].apply(
            lambda e: (e[0].get("title") or "–") if isinstance(e, list) and e else "–"),
        top_skills=top["skills"].apply(lambda s: ", ".join((s or [])[:8])),
    )[["rank", "candidate", "score", "match", "keyword_search", "keywords_matched", "latest_role", "top_skills"]]
    st.dataframe(shortlist, hide_index=True, width="stretch")
    st.caption("Candidates are shown by anonymous id during screening.")

    if not missed.empty:
        st.info(f"**{len(missed)} of the top {top_n}** would not have appeared in a keyword search for "
                f"\"{keywords_text}\". Check the match level and skills above to judge why they rank high.")

    # ---- 4. Keyword hits that rank low ------------------------------------------
    st.subheader("4. Found by keywords, but a weak fit")
    weak = df[df["found_by_keywords"] & ~df["in_cv_match_top"]].tail(5)
    if weak.empty:
        st.write("Every keyword hit is also in the Machines Match shortlist.")
    else:
        st.caption("These candidates contain the keywords, but their overall profile matches the job less well.")
        st.dataframe(weak.assign(candidate=weak["id"].str[:8], score=weak["cv_match_score"].round(3),
                                 match=weak["cv_match_score"].apply(get_match_level),
                                 top_skills=weak["skills"].apply(lambda s: ", ".join((s or [])[:8])))
                     [["rank", "candidate", "score", "match", "top_skills"]],
                     hide_index=True, width="stretch")


# =============================================================================
# Entry point
# =============================================================================

def insights_page():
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
    footer()
