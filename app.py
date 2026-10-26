"""Streamlit UI for the CV → job matching pipeline.

Run from the repo root: streamlit run app.py
"""

import html
import sys
from collections import Counter
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from machines.config import get_settings  # noqa: E402
from machines.cv_llm import embedding_text, extract_cv  # noqa: E402
from machines.cv_reader import read_cv  # noqa: E402
from machines.ingestion.store import upload_cv_pdf, upsert_cvs  # noqa: E402
from machines.matching.candidate_agent import (  # noqa: E402
    CATEGORIES,
    Comparison,
    assess_candidates,
    compare_candidates,
)
from machines.matching.candidates import filter_candidates, match_candidates  # noqa: E402
from machines.matching.jobs import match_cv  # noqa: E402
from machines.matching.skill_gap import compare_skills  # noqa: E402
from machines.models import CandidateCV, Education, Experience  # noqa: E402

MAX_MATCHES = 1000
REGIONS = [
    "Stockholms län",
    "Uppsala län",
    "Södermanlands län",
    "Östergötlands län",
    "Jönköpings län",
    "Kronobergs län",
    "Kalmar län",
    "Gotlands län",
    "Blekinge län",
    "Skåne län",
    "Hallands län",
    "Västra Götalands län",
    "Värmlands län",
    "Örebro län",
    "Västmanlands län",
    "Dalarnas län",
    "Gävleborgs län",
    "Västernorrlands län",
    "Jämtlands län",
    "Västerbottens län",
    "Norrbottens län",
]


def place_of(job: dict) -> str:
    return (
        ", ".join(p for p in (job.get("municipality"), job.get("region")) if p)
        or "Location not specified"
    )


# Small inline SVG icons (lucide-style) for places where Streamlit's :material: icons can't go
_SVG = (
    "<svg width='{s}' height='{s}' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
    "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{p}</svg>"
)
ICON_PATHS = {
    "building": "<rect x='4' y='2' width='16' height='20' rx='2'/><path d='M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01'/>",
    "pin": "<path d='M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z'/><circle cx='12' cy='10' r='3'/>",
    "search": "<circle cx='11' cy='11' r='8'/><path d='m21 21-4.3-4.3'/>",
    "file": "<path d='M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z'/><path d='M14 2v4a2 2 0 0 0 2 2h4M10 13H8M16 17H8M16 13h-2'/>",
    "cards": "<rect x='3' y='3' width='14' height='14' rx='2'/><path d='M7 21h12a2 2 0 0 0 2-2V7'/><path d='M7 8h6M7 12h6'/>",
    "check": "<circle cx='12' cy='12' r='10'/><path d='m9 12 2 2 4-4'/>",
}


def icon(name: str, size: int = 16) -> str:
    return _SVG.format(s=size, p=ICON_PATHS[name])


LOGO_COLORS = [
    "#3b5bfd",
    "#7c3aed",
    "#0ea5b7",
    "#16a34a",
    "#db2777",
    "#ea580c",
    "#0891b2",
]
LEVEL_COLORS = {
    "Strong match": "#2ee6a6",
    "Good match": "#5aa8ff",
    "Weak match": "#f5b544",
}


APP_CSS = """
<style>
:root { color-scheme: dark; }
.stApp {
  background: radial-gradient(ellipse at 5% 0%, rgba(57, 91, 173, .18), transparent 34%),
              radial-gradient(ellipse at 95% 0%, rgba(112, 59, 197, .16), transparent 32%),
              linear-gradient(145deg, #071326 0%, #08142a 56%, #0a1023 100%);
  color: #eef3ff;
}
[data-testid="stHeader"] { background: rgba(6, 14, 30, .65); }
.block-container { max-width: 1640px; padding-top: 2rem; padding-bottom: 3rem; }
h1 { font-size: clamp(2rem, 3vw, 2.8rem) !important; font-weight: 820 !important; letter-spacing: -.045em; }
h2 { font-size: 1.55rem !important; font-weight: 780 !important; letter-spacing: -.025em; }
[data-testid="stCaptionContainer"], [data-testid="stFileUploader"] small { color: #aab9d2 !important; }
/* Real Streamlit panel: widgets live inside this container, so the panel stays intact. */
.st-key-upload_panel, .st-key-upload_panel_candidates {
  background: linear-gradient(135deg, rgba(15, 32, 59, .96), rgba(13, 24, 47, .96));
  border: 1px solid #2b456c; border-radius: 18px; padding: 1.1rem 1.25rem 1rem;
  margin: 1.2rem 0 1.1rem;
}
.st-key-upload_panel [data-testid="stFileUploader"] section,
.st-key-upload_panel_candidates [data-testid="stFileUploader"] section {
  background: rgba(7, 20, 40, .62); border: 1px dashed #3b5a85; border-radius: 13px;
  padding: .75rem 1rem; min-height: 94px;
}
.st-key-upload_panel_candidates [data-testid="stTextAreaRootElement"],
.st-key-upload_panel_candidates textarea {
  background: rgba(7, 20, 40, .62) !important; color: #eef3ff !important; border-color: #3b5a85 !important;
}
.st-key-compare_panel details { border-color: #2d476b !important; border-radius: 14px; }
.st-key-compare_panel summary { background: rgba(14, 29, 53, .9) !important; color: #eef3ff !important; }
.st-key-upload_panel [data-testid="stFileUploaderDropzoneInstructions"],
.st-key-upload_panel_candidates [data-testid="stFileUploaderDropzoneInstructions"] { color: #c6d5ed; }
.st-key-upload_panel [data-testid="stFileUploader"] section > button { border-radius: 9px; }
.stButton > button, .stLinkButton > a, [data-testid="stPopover"] > button {
  border-radius: 11px; border: 1px solid #355078; color: #edf4ff;
  background: rgba(14, 29, 53, .9); min-height: 43px; font-weight: 650;
  transition: border-color .15s ease, transform .15s ease, filter .15s ease;
}
.stButton > button:hover, .stLinkButton > a:hover, [data-testid="stPopover"] > button:hover {
  border-color: #82b4ff; color: white; transform: translateY(-1px);
}
.stButton > button[kind="primary"], .stLinkButton > a[kind="primary"] {
  border: 0; background: linear-gradient(110deg, #4b4bff, #8738ed 58%, #d82cb2);
  color: white; box-shadow: 0 7px 20px rgba(92, 70, 255, .2);
}
[data-testid="stPopoverBody"], [data-testid="stDialog"] > div > div {
  background: #0d1a31; border: 1px solid #2a4367; border-radius: 16px;
}
[data-testid="stProgress"] > div { background: #293750; border-radius: 999px; height: 8px; }
[data-testid="stProgress"] > div > div { background: linear-gradient(90deg, #11dda5, #27c9d5); border-radius: 999px; }
[data-testid="stAlert"] { border-radius: 12px; }
[role="tablist"] [data-testid="stTab"] { color: #9fb0cc; font-weight: 650; }
[role="tablist"] [data-testid="stTab"][aria-selected="true"] { color: #eef3ff; }
[role="tablist"] [data-testid="stTab"][data-selected] .react-aria-SelectionIndicator { background-color: #82b4ff; }
/* Card widths are controlled by the grid columns; never use a horizontal flex row here. */
[class*="st-key-card_"] {
  background: linear-gradient(150deg, rgba(15, 31, 56, .98), rgba(8, 19, 37, .98));
  border: 1px solid #2d476b !important; border-radius: 16px !important;
  padding: 1.1rem 1.05rem 1rem !important; min-height: 315px;
  box-shadow: 0 10px 24px rgba(0,0,0,.12);
}
[class*="st-key-card_"] [data-testid="stMarkdownContainer"] p { line-height: 1.45; }
[class*="st-key-card_"] [data-testid="stCaptionContainer"] { min-height: 3.1rem; }
[class*="st-key-card_"] [data-testid="stProgress"] { margin-top: .3rem; }
[class*="st-key-card_"] [data-testid="stHorizontalBlock"] { gap: .55rem; margin-top: .7rem; }
[class*="st-key-card_"] .stButton > button, [class*="st-key-card_"] .stLinkButton > a { width: 100%; padding-left: .35rem; padding-right: .35rem; }
.match-meta { color: #b6c5dd; padding: .3rem 0 1rem; font-size: .95rem; }
.search-pill { display:inline-block; padding:.22rem .65rem; margin:0 .25rem; border-radius:999px; background:#10284b; border:1px solid #244c80; color:#a9d6ff; }
.success-strip { display:flex; align-items:center; gap:.7rem; margin-top:.8rem; padding:.7rem .85rem;
  border-radius:11px; color:#35f0b1; font-weight:700; background:rgba(4, 87, 70, .2); border:1px solid #087b65; }
.title-accent { background: linear-gradient(90deg, #4f8dff, #7aa7ff 60%, #9a7bff);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.match-meta { display:flex; align-items:center; flex-wrap:wrap; gap:.45rem; }
.match-meta .new { color:#37efb0; font-weight:700; }
.matches-head { display:flex; align-items:center; gap:.6rem; font-size:1.55rem; font-weight:780; letter-spacing:-.025em; }
.card-head { display:flex; justify-content:space-between; align-items:flex-start; gap:.75rem; }
.card-title { font-size:1.05rem; font-weight:760; line-height:1.35; }
.top-badge { display:inline-flex; align-items:center; gap:.35rem; margin-bottom:.5rem; padding:3px 10px;
  border-radius:999px; background:rgba(14,211,155,.15); border:1px solid #087d65; color:#39efb4;
  font-size:.78rem; font-weight:750; }
.logo { flex:0 0 40px; width:40px; height:40px; border-radius:10px; display:flex; align-items:center;
  justify-content:center; color:white; font-weight:800; font-size:1.15rem; }
.card-meta { display:flex; flex-wrap:wrap; align-items:flex-start; gap:.35rem .6rem; margin:.65rem 0 .2rem;
  color:#c3d0e6; font-size:.9rem; }
.card-meta span { display:inline-flex; align-items:flex-start; gap:.4rem; }
.card-meta svg { flex:0 0 auto; margin-top:.15rem; color:#9fb0cc; }
.score-row { display:flex; justify-content:space-between; font-weight:750; margin-top:.9rem; }
.score-bar { height:8px; border-radius:999px; background:#293750; margin:.45rem 0 .2rem; overflow:hidden; }
.score-bar > div { height:100%; border-radius:999px; }
.card-skills { color:#c3d0e6; font-size:.85rem; line-height:1.4; margin-top:.45rem; }
/* Find jobs: gradient; card Apply: solid blue; Description: outlined */
.st-key-find button { background: linear-gradient(100deg, #5b4dff, #a23cf0 55%, #ec4899) !important; }
[class*="st-key-card_"] .stLinkButton > a[kind="primary"] { background:#2f5bff; box-shadow:0 6px 16px rgba(47,91,255,.25); }
[class*="st-key-card_"] .stButton > button { background: transparent; }
/* Pin the button row to the bottom so buttons line up across cards */
[class*="st-key-card_"] > div:last-child { margin-top: auto; }
@media (max-width: 900px) { .block-container { padding-left: 1rem; padding-right: 1rem; } }
</style>
"""


@st.dialog("Job description", width="large")
def show_description(job: dict) -> None:
    st.subheader(job.get("title") or "Untitled position")
    st.caption(f"{job.get('employer') or 'Okänd arbetsgivare'} · {place_of(job)}")
    if "matched" in job:
        matched_col, missing_col = st.columns(2)
        matched_col.markdown("**Your matching skills**  \n" + ("  \n".join(f"✅ {m}" for m in job["matched"]) or "–"))
        missing_col.markdown("**Missing skills**  \n" + ("  \n".join(f"❌ {m}" for m in job["missing"]) or "–"))
    with st.container(height=380, border=True):
        st.markdown(
            (job.get("description") or "No description available.").replace(
                "\n", "  \n"
            )
        )
    st.link_button("↗  Apply for this job", job["url"], type="primary", width="stretch")


def skills_html(job: dict) -> str:
    """Matched and missing skill counts (M2-6); the Description dialog lists them."""
    if "matched" not in job:
        return ""
    return (
        f"<div class='card-skills'>✅ {len(job['matched'])} matching skills"
        f" · ❌ {len(job['missing'])} missing</div>"
    )


def job_card(job: dict, index: int) -> None:
    score = max(0.0, min(float(job.get("score", 0)), 1.0))
    title = html.escape(job.get("title") or "Untitled position")
    employer_raw = job.get("employer") or "Okänd arbetsgivare"
    employer = html.escape(employer_raw)
    level = job.get("match_level", "Match")
    color = LEVEL_COLORS.get(level, "#8ea0bd")
    badge = (
        "<div class='top-badge'>★ Top match</div>"
        if index == 0
        else ""
    )

    with st.container(border=True, key=f"card_{job['id']}"):
        st.html(
            f"""
            <div class='card-head'>
              <div>{badge}<div class='card-title'>{title}</div></div>
            </div>
            <div class='card-meta'>
              <span>{icon("building")}{employer}</span><span>•</span>
              <span>{icon("pin")}{html.escape(place_of(job))}</span>
            </div>
            <div class='score-row' style='color:{color}'>
              <span>{html.escape(level)} ({score:.2f})</span><span>{score:.0%}</span>
            </div>
            <div class='score-bar'><div style='width:{score:.0%};background:{color}'></div></div>
            {skills_html(job)}
            """
        )
        desc_col, apply_col = st.columns(2, gap="small")
        if desc_col.button(
            "Description",
            key=f"desc_{job['id']}",
            icon=":material/description:",
            width="stretch",
        ):
            show_description(job)
        apply_col.link_button(
            "Apply",
            job["url"],
            type="primary",
            icon=":material/chevron_right:",
            width="stretch",
        )


def _table_rows(items: list, model: type) -> list[dict]:
    # One blank row when the LLM found nothing, so the table still shows its columns
    return [item.model_dump() for item in items] or [dict.fromkeys(model.model_fields, "")]


def _from_rows(rows: list[dict], model: type, required: str) -> list:
    """Edited table rows back to models; rows without the required field are dropped."""
    cleaned = [
        {k: (v.strip() or None) if isinstance(v, str) else None for k, v in row.items()}
        for row in rows
    ]
    return [model(**row) for row in cleaned if row.get(required)]


def _split(text: str, sep: str) -> list[str]:
    return [part.strip() for part in text.split(sep) if part.strip()]


def review_cv(cv: CandidateCV, expanded: bool) -> tuple[CandidateCV, bool, bool] | None:
    """Show the extracted CV for the user to check and complete.

    Returns the corrected CV, the candidate-pool opt-in and the PDF opt-in once the user confirms it.
    """
    missing = [
        label
        for label, value in [
            ("name", cv.name),
            ("email", cv.email),
            ("profile", cv.profile),
            ("experience", cv.experience),
            ("education", cv.education),
            ("skills", cv.skills),
            ("languages", cv.languages),
        ]
        if not value
    ]
    with (
        st.expander("Check your details", icon=":material/fact_check:", expanded=expanded),
        st.form("review_cv", border=False),
    ):
        st.caption("This is what we read from your CV. Correct or add anything that is wrong or missing.")
        if missing:
            st.warning(f"Nothing found for: {', '.join(missing)}. Add it below if your CV has it.")
        name_col, email_col = st.columns(2)
        name = name_col.text_input("Name", cv.name or "")
        email = email_col.text_input("Email", cv.email or "")
        profile = st.text_area("Profile", cv.profile or "", height=100)
        skills = st.text_input("Skills (comma-separated)", ", ".join(cv.skills))
        languages = st.text_input("Languages (comma-separated)", ", ".join(cv.languages))
        search_terms = st.text_input(
            "Job search terms (comma-separated)",
            ", ".join(cv.search_terms),
            help="What we search Arbetsförmedlingen for, e.g. job titles.",
        )
        st.markdown("**Experience**")
        experience = st.data_editor(
            _table_rows(cv.experience, Experience), num_rows="dynamic", width="stretch"
        )
        st.markdown("**Education**")
        education = st.data_editor(
            _table_rows(cv.education, Education), num_rows="dynamic", width="stretch"
        )
        projects = st.text_area("Projects (one per line)", "\n".join(cv.projects), height=100)
        letter_summary = cv.cover_letter_summary
        if letter_summary is not None:
            letter_summary = st.text_area(
                "Cover letter summary",
                letter_summary,
                height=100,
                help="Used for matching together with your CV.",
            )
        add_to_pool = st.checkbox(
            "Add my CV to the candidate pool",
            help="Employers can then find your CV in the Find candidates tab.",
            key=f"add_to_pool_{cv.id}",  # unticked again for every new CV
        )
        store_pdf = st.checkbox(
            "Let employers who accept me view my original CV",
            help="Only together with the candidate pool. We store your PDF privately, under an anonymous name.",
            key=f"store_pdf_{cv.id}",
        )
        confirmed = st.form_submit_button(
            "Looks correct, find jobs", type="primary", icon=":material/check:"
        )
    if not confirmed:
        return None
    if not _split(search_terms, ","):
        st.error("Add at least one job search term.")
        return None
    if store_pdf and not add_to_pool:
        st.error("Your original CV can only be shared when you add your CV to the candidate pool.")
        return None
    corrected = CandidateCV(
        id=cv.id,
        pdf=cv.pdf,
        name=name.strip() or None,
        email=email.strip() or None,
        profile=profile.strip() or None,
        experience=_from_rows(experience, Experience, "title"),
        education=_from_rows(education, Education, "degree"),
        skills=_split(skills, ","),
        languages=_split(languages, ","),
        projects=_split(projects, "\n"),
        search_terms=_split(search_terms, ","),
        cover_letter_summary=(letter_summary or "").strip() or None,
    )
    return corrected, add_to_pool, store_pdf


DEFAULT_REGION = "Hela Sverige"
PAGE_SIZES = [8, 12, 24, 48]  # multiples of the four cards per row
DEFAULT_PAGE_SIZE = 12
CV_MODE, TERM_MODE = "CV", "Search term"


def find_jobs_tab() -> None:
    default_min_score = get_settings().min_similarity
    active_filters = sum(
        [
            st.session_state.get("region", DEFAULT_REGION) != DEFAULT_REGION,
            st.session_state.get("min_score", default_min_score) != default_min_score,
            st.session_state.get("remote_only", False),
        ]
    )

    with st.container(border=True, key="upload_panel"):
        # Deselecting the active option returns None; treat that as the default
        mode = (
            st.segmented_control(
                "Search by",
                [CV_MODE, TERM_MODE],
                default=CV_MODE,
                key="search_mode",
                label_visibility="collapsed",
            )
            or CV_MODE
        )
        cv_col, filters_col, find_col = st.columns(
            [5.8, 1.25, 1.25], vertical_alignment="bottom", gap="medium"
        )
        uploaded, letter, term = None, None, ""
        if mode == CV_MODE:
            uploaded = cv_col.file_uploader("CV (PDF)", type=["pdf"])
            letter = cv_col.file_uploader("Cover letter (PDF, optional)", type=["pdf"])
        else:
            term = cv_col.text_input(
                "Search term",
                placeholder="e.g. data engineer, sjuksköterska, lagerarbetare",
                label_visibility="collapsed",
                key="term",
            ).strip()
        with filters_col.popover(
            f"Filters ({active_filters})" if active_filters else "Filters",
            icon=":material/tune:",
            key="filters",
            width="stretch",
        ):
            region = st.selectbox("Region", [DEFAULT_REGION, *REGIONS], key="region")
            min_score = st.slider(
                "Minimum match score",
                0.30,
                0.80,
                default_min_score,
                0.01,
                help="Weak ≥ 0.35 · Good ≥ 0.50 · Strong ≥ 0.60",
                key="min_score",
            )
            remote_only = st.checkbox("Remote only", key="remote_only")
        find = find_col.button(
            "Find jobs",
            type="primary",
            icon=":material/search:",
            disabled=uploaded is None and not term,
            width="stretch",
            key="find",
        )
        # Filled later, so the progress, the "Done" strip and the review stay inside the panel
        status_slot = st.empty()
        strip_slot = st.empty()
        review_slot = st.container()

    if find and term:
        with status_slot.status("Searching JobTech, embedding new ads and ranking…") as status:
            # No LLM step: the term is both the JobTech query and the vector search input
            st.session_state.result = match_cv(
                term,
                [term],
                region=None if region == DEFAULT_REGION else region,
                remote_only=remote_only,
                top_k=MAX_MATCHES,
                min_score=min_score,
            )
            st.session_state.result_mode = TERM_MODE
            st.session_state.pop("shown", None)
            status.update(label="Done", state="complete")
        status_slot.empty()

    # The CV is extracted again when either file changes
    files = (uploaded.file_id, letter.file_id if letter else None) if uploaded else None
    if find and uploaded:
        with status_slot.status("Reading your CV…", expanded=True) as status:
            # The upload is a file object; a temp file can't be reopened by name on Windows
            cv_text = read_cv(uploaded)
            letter_text = read_cv(letter) if letter else None
            if not cv_text or (letter and not letter_text):
                pdf = "CV" if not cv_text else "cover letter"
                status.update(label=f"Could not read any text from the {pdf} PDF", state="error")
                return  # not st.stop(), which would also blank the other tab
            st.write("Extracting your details…")
            st.session_state.cv = extract_cv(cv_text, letter_text)
            st.session_state.cv_file = files
            st.session_state.pop("result", None)
        status_slot.empty()

    # Only review the CV extracted from the files that are uploaded now
    cv = st.session_state.get("cv")
    if uploaded is None or st.session_state.get("cv_file") != files:
        cv = None
    if cv is not None:
        with review_slot:
            reviewed = review_cv(cv, expanded=st.session_state.get("result") is None)
        if reviewed is not None:
            cv, add_to_pool, store_pdf = reviewed
            st.session_state.cv = cv
            with status_slot.status("Matching your CV…", expanded=True) as status:
                if add_to_pool:
                    # Only with the second opt-in (M2-9); otherwise pdf stays None
                    pdf = upload_cv_pdf(cv, uploaded.getvalue()) if store_pdf else None
                    cv = cv.model_copy(update={"pdf": pdf})
                    st.write("Adding your CV to the candidate pool…")
                    upsert_cvs([cv], source="platform")
                st.write("Searching JobTech, embedding new ads and ranking…")
                # Only the matching-relevant fields go to Azure, never name or email
                st.session_state.result = match_cv(
                    embedding_text(cv),
                    cv.search_terms,
                    region=None if region == DEFAULT_REGION else region,
                    remote_only=remote_only,
                    top_k=MAX_MATCHES,
                    min_score=min_score,
                )
                st.session_state.result_mode = CV_MODE
                st.session_state.pop("shown", None)
                status.update(label="Done", state="complete", expanded=False)
            status_slot.empty()
            st.rerun()  # redraw with the review collapsed above the results

    # Only show the results of the mode that is selected now
    result = st.session_state.get("result")
    result_mode = st.session_state.get("result_mode")
    if result_mode != mode:
        result = None
    if result is not None:
        strip_slot.html(
            f"<div class='success-strip'>{icon('check', 20)}<span>Done</span>"
            f"<span style='margin-left:auto;color:#9fe9cf;font-weight:600'>"
            f"{len(result.jobs)} matches found</span></div>"
        )
    elif cv is not None:
        strip_slot.html(
            f"<div class='success-strip'>{icon('check', 20)}<span>CV read</span>"
            f"<span style='margin-left:auto;font-weight:600'>Check your details below</span></div>"
        )
    elif uploaded is not None:
        strip_slot.html(
            f"<div class='success-strip'>{icon('file', 18)}<span>{html.escape(uploaded.name)}</span>"
            f"<span style='margin-left:auto;font-weight:600'>Ready to match</span></div>"
        )

    if result is not None:
        st.html(
            f"<div class='match-meta'>{icon('search')} Search terms "
            + "".join(
                f"<span class='search-pill'>{html.escape(term)}</span>"
                for term in result.search_terms
            )
            + " • "
            f"{result.fetched} ads fetched • <span class='new'>{result.stored} new</span> ads stored</div>"
        )
        if not result.jobs:
            st.info(
                "No matching jobs found. Try a lower minimum score, another region, or turn off the remote filter."
            )
        else:
            head, size_col = st.columns([5, 1.7], vertical_alignment="center")
            head.html(
                f"<div class='matches-head'>{icon('cards', 26)}{len(result.jobs)} matches</div>"
            )
            page_size = size_col.selectbox(
                "Jobs per page",
                PAGE_SIZES,
                index=PAGE_SIZES.index(DEFAULT_PAGE_SIZE),
                format_func=lambda n: f"Show {n} at a time",
                label_visibility="collapsed",
                key="page_size",
                on_change=lambda: st.session_state.pop("shown", None),
            )
            # result.jobs is already sorted by match score, best first
            shown = min(st.session_state.get("shown", page_size), len(result.jobs))
            jobs = result.jobs[:shown]
            # Compare skills only for the cards on screen, so "Load more" pays for its own jobs
            todo = [job for job in jobs if "skills_checked" not in job]
            if result_mode == CV_MODE and todo:
                with st.spinner(f"Comparing your skills with {len(todo)} jobs…"):
                    # Only the skills list goes to the chat model
                    compare_skills(st.session_state.cv.skills, todo)
                for job in todo:
                    job["skills_checked"] = True
            # Four equal-width cards per row. This prevents Streamlit's horizontal flex layout from shrinking cards.
            for start in range(0, len(jobs), 4):
                cols = st.columns(4, gap="medium")
                for col, (index, job) in zip(
                    cols, enumerate(jobs[start : start + 4], start=start)
                ):
                    with col:
                        job_card(job, index)
            left = len(result.jobs) - shown
            if left:
                st.button(
                    f"Load {min(page_size, left)} more ({left} left)",
                    icon=":material/expand_more:",
                    on_click=lambda: st.session_state.update(shown=shown + page_size),
                    key="load_more",
                )
    else:
        st.markdown(
            "<div style='margin-top:1rem;color:#8295b5;font-size:.94rem'>Your best matches will appear here once you "
            + ("upload a CV" if mode == CV_MODE else "type a search term")
            + " and select <b>Find jobs</b>.</div>",
            unsafe_allow_html=True,
        )


MAX_CANDIDATES = 50
SHOW_TOP = [5, 10, 20, 50]
ALL_CATEGORIES = "All categories"


def _candidate_label(index: int) -> str:
    # Anonymous label; the real name stays hidden until the employer accepts (M3-8)
    return f"Candidate {index + 1}"


def ai_level(ai_score: int | None) -> str:
    if ai_score is None:
        return "Not assessed"
    if ai_score >= 75:
        return "Strong match"
    if ai_score >= 50:
        return "Good match"
    return "Weak match"


@st.dialog("Candidate CV", width="large")
def show_candidate_cv(candidate: dict, index: int) -> None:
    st.subheader(_candidate_label(index))
    st.caption(
        f"AI fit {candidate.get('ai_score', '–')}/100 · similarity {candidate['score']:.2f} · "
        f"{candidate.get('category') or 'Uncategorised'} · {'Kaggle dataset' if candidate.get('source') == 'kaggle' else 'Uploaded on the platform'}"
    )
    if candidate.get("ai_summary"):
        st.markdown(candidate["ai_summary"])
    meets_col, missing_col = st.columns(2)
    if candidate.get("matched"):
        meets_col.markdown("**Meets**  \n" + "  \n".join(f"✅ {m}" for m in candidate["matched"]))
    if candidate.get("missing"):
        missing_col.markdown("**Missing**  \n" + "  \n".join(f"❌ {m}" for m in candidate["missing"]))
    with st.container(height=420, border=True):
        if candidate.get("profile"):
            st.markdown(f"**Profile**  \n{candidate['profile']}")
        if candidate.get("experience"):
            st.markdown("**Experience**")
            for job in candidate["experience"]:
                meta = " · ".join(p for p in (job.get("company"), job.get("period")) if p)
                st.markdown(f"- **{job['title']}**" + (f" — {meta}" if meta else ""))
                if job.get("description"):
                    st.caption(job["description"])
        if candidate.get("education"):
            st.markdown("**Education**")
            for edu in candidate["education"]:
                meta = " · ".join(p for p in (edu.get("school"), edu.get("period")) if p)
                st.markdown(f"- {edu['degree']}" + (f" — {meta}" if meta else ""))
        for label, field in [("Skills", "skills"), ("Languages", "languages")]:
            if candidate.get(field):
                st.markdown(f"**{label}**  \n{', '.join(candidate[field])}")
        if candidate.get("projects"):
            st.markdown("**Projects**")
            for project in candidate["projects"]:
                st.markdown(f"- {project}")


def candidate_card(candidate: dict, index: int) -> None:
    ai_score = candidate.get("ai_score")
    fit = (ai_score or 0) / 100
    level = ai_level(ai_score)
    color = LEVEL_COLORS.get(level, "#8ea0bd")
    label = _candidate_label(index)
    roles = ", ".join(job["title"] for job in candidate.get("experience") or []) or "No roles listed"
    summary = candidate.get("ai_summary") or ", ".join((candidate.get("skills") or [])[:8])
    source = "Kaggle" if candidate.get("source") == "kaggle" else "Uploaded"
    category = candidate.get("category") or "Uncategorised"

    with st.container(border=True, key=f"card_cand_{candidate['id']}"):
        st.html(
            f"""
            <div class='card-head'>
              <div><div class='card-title'>{label}</div></div>
              <div class='logo' style='background:{LOGO_COLORS[index % len(LOGO_COLORS)]}'>{index + 1}</div>
            </div>
            <div class='card-meta'><span>{icon("building")}{html.escape(roles)}</span></div>
            <div class='card-meta'><span>{html.escape(summary)}</span></div>
            <div class='card-meta'><span class='search-pill' style='margin:0'>{html.escape(category)}</span>
              <span class='search-pill' style='margin:0'>{source}</span>
              <span>Similarity {candidate['score']:.2f}</span></div>
            <div class='score-row' style='color:{color}'>
              <span>{html.escape(level)}</span><span>AI fit {ai_score if ai_score is not None else '–'}/100</span>
            </div>
            <div class='score-bar'><div style='width:{fit:.0%};background:{color}'></div></div>
            """
        )
        if st.button(
            "View CV",
            key=f"cv_{candidate['id']}",
            icon=":material/description:",
            width="stretch",
        ):
            show_candidate_cv(candidate, index)


RATING_ICONS = {"strong": "✅ Strong", "partial": "🟡 Partial", "not shown": "❌ Not shown"}


def show_comparison(comparison: Comparison, label_a: str, label_b: str) -> None:
    winner = {"A": label_a, "B": label_b}.get(comparison.verdict)
    if winner:
        st.success(f"**{winner} is likely the better match for this job.**", icon=":material/balance:")
    else:
        st.info("**Too close to call.** Compare the evidence below.", icon=":material/balance:")
    reason = comparison.reason.replace("Candidate A", label_a).replace("Candidate B", label_b)
    st.markdown(reason)
    st.dataframe(
        [
            {
                "Requirement": check.requirement,
                label_a: RATING_ICONS[check.a],
                label_b: RATING_ICONS[check.b],
            }
            for check in comparison.requirements
        ],
        hide_index=True,
        width="stretch",
    )
    ask_a_col, ask_b_col = st.columns(2)
    for col, label, questions in [
        (ask_a_col, label_a, comparison.ask_a),
        (ask_b_col, label_b, comparison.ask_b),
    ]:
        if questions:
            col.markdown(f"**Ask {label}**  \n" + "  \n".join(f"• {q}" for q in questions))
    st.caption(
        "The AI read the two CVs in both orders and only names a winner when both readings agree. "
        "“Not shown” means the CV does not mention it. The AI suggests; you decide."
    )


def compare_box(candidates: list[dict]) -> None:
    indexes = list(range(len(candidates)))
    with (
        st.container(key="compare_panel"),
        st.expander("Compare two candidates", icon=":material/compare_arrows:"),
    ):
        a_col, b_col, button_col = st.columns([2, 2, 1.3], vertical_alignment="bottom")
        a = a_col.selectbox("First candidate", indexes, index=0, format_func=_candidate_label, key="compare_a")
        b = b_col.selectbox(
            "Second candidate", indexes, index=min(1, len(indexes) - 1),
            format_func=_candidate_label, key="compare_b",
        )
        if button_col.button(
            "Compare", type="primary", icon=":material/balance:", disabled=a == b,
            width="stretch", key="compare",
        ):
            with st.spinner("AI is comparing the two CVs against your ad…"):
                st.session_state.comparison = (
                    a, b,
                    compare_candidates(st.session_state.candidate_query, candidates[a], candidates[b]),
                )
        if "comparison" in st.session_state:
            a, b, comparison = st.session_state.comparison
            show_comparison(comparison, _candidate_label(a), _candidate_label(b))


def find_candidates_tab() -> None:
    with st.container(border=True, key="upload_panel_candidates"):
        st.html(f"<div class='panel-label'>{icon('file', 18)}Job ad or requirements</div>")
        ad_text = st.text_area(
            "Job ad",
            height=200,
            placeholder="Paste your job ad or describe the role, e.g. 'Data engineer with Python, SQL and Azure'.",
            label_visibility="collapsed",
            key="ad_text",
        )
        ad_pdf = st.file_uploader(
            "Or upload the job ad as a PDF (any text above is added to it)",
            type=["pdf"],
            key="ad_pdf",
        )
        find = st.button(
            "Find candidates",
            type="primary",
            icon=":material/search:",
            disabled=not ad_text.strip() and ad_pdf is None,
            key="find_candidates",
        )
        status_slot = st.empty()

    if find:
        with status_slot.status("Searching the candidate pool…", expanded=True) as status:
            pdf_text = read_cv(ad_pdf) if ad_pdf else ""
            if ad_pdf and not pdf_text and not ad_text.strip():
                status.update(label="Could not read any text from the PDF", state="error")
                return
            # Job ads hold no candidate data, so the text goes straight to Azure
            query = "\n\n".join(t for t in (pdf_text, ad_text.strip()) if t)
            candidates = match_candidates(query, top_k=MAX_CANDIDATES)
            if candidates:
                st.write(f"AI is reading the top {len(candidates)} CVs against your ad…")
                candidates = assess_candidates(query, candidates)
            st.session_state.candidates = candidates
            st.session_state.candidate_query = query
            st.session_state.pop("comparison", None)
            status.update(label="Done", state="complete", expanded=False)

    candidates = st.session_state.get("candidates")
    if candidates is None:
        st.markdown(
            "<div style='margin-top:1rem;color:#8295b5;font-size:.94rem'>The best-matching candidates will appear here once you paste or upload a job ad and select <b>Find candidates</b>.</div>",
            unsafe_allow_html=True,
        )
        return
    if not candidates:
        st.info("No matching candidates found. Try describing the role in more detail.")
        return

    compare_box(candidates)

    head, filters_col, top_col = st.columns([4, 1.25, 2.2], vertical_alignment="center")
    active_filters = sum(
        [
            st.session_state.get("cand_category", ALL_CATEGORIES) != ALL_CATEGORIES,
            st.session_state.get("cand_min_fit", 0) > 0,
        ]
    )
    with filters_col.popover(
        f"Filters ({active_filters})" if active_filters else "Filters",
        icon=":material/tune:",
        key="candidate_filters",
        width="stretch",
    ):
        counts = Counter(cv.get("category") for cv in candidates)
        category = st.selectbox(
            "Category",
            [ALL_CATEGORIES, *CATEGORIES],
            format_func=lambda c: c if c == ALL_CATEGORIES else f"{c} ({counts[c]})",
            help="Job family the AI assigned from each candidate's experience.",
            key="cand_category",
        )
        min_fit = st.slider(
            "Minimum AI fit", 0, 100, 0, 5,
            help="Good ≥ 50 · Strong ≥ 75", key="cand_min_fit",
        )
    filtered = filter_candidates(
        candidates, None if category == ALL_CATEGORIES else category, min_fit
    )
    head.html(
        f"<div class='matches-head'>{icon('cards', 26)}"
        + (f"{len(filtered)} of {len(candidates)}" if active_filters else str(len(candidates)))
        + " candidates</div>"
    )
    show_top = top_col.segmented_control(
        "Show top", SHOW_TOP, default=10, key="show_top", width="stretch"
    ) or 10
    if not filtered:
        st.info("No candidates match these filters. Try another category or a lower minimum AI fit.")
    shown = filtered[:show_top]
    for start in range(0, len(shown), 4):
        cols = st.columns(4, gap="medium")
        for col, (index, candidate) in zip(cols, shown[start : start + 4]):
            with col:
                candidate_card(candidate, index)


st.set_page_config(page_title="Job Match", page_icon="💼", layout="wide")
st.markdown(APP_CSS, unsafe_allow_html=True)
st.markdown(
    "<h1>💼 <span class='title-accent'>Job Match</span></h1>",
    unsafe_allow_html=True,
)
st.markdown(
    "<p style='color:#b6c5dd;margin-top:-.6rem;font-size:1.02rem'>Find jobs from Arbetsförmedlingen (JobTech) with your CV, or find candidates for a role.</p>",
    unsafe_allow_html=True,
)

jobs_tab, candidates_tab = st.tabs(
    [":material/work: Find jobs", ":material/group: Find candidates"]
)
with jobs_tab:
    find_jobs_tab()
with candidates_tab:
    find_candidates_tab()
