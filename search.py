"""Chat-style search pages for both lenses: the robot greets, reports its steps, shows the CV review and the ranked results.

Find jobs: a typed job title is the search term (M2-1); an attached CV (plus an optional second PDF as
cover letter) goes through extraction and review first (M2-2, M2-3). Find candidates: the typed text
and/or an attached PDF is the job ad (M3-1, M3-3), with filters (M3-5) and a two-candidate comparison (M3-7).
The input is a search box, not a conversation.
"""

import html
import io
from collections import Counter
from pathlib import Path

import streamlit as st

from machines.config import get_settings
from machines.cv_llm import embedding_text, extract_cv
from machines.cv_reader import read_cv
from machines.ingestion.store import cv_pdf_url, upload_cv_pdf, upsert_cvs
from machines.matching.candidate_agent import (
    CATEGORIES,
    Comparison,
    assess_candidates,
    compare_candidates,
)
from machines.matching.candidates import (
    accepted_contact,
    filter_candidates,
    match_candidates,
)
from machines.matching.jobs import match_cv
from machines.matching.skill_gap import compare_skills
from machines.models import CandidateCV, Education, Experience

ASSETS = Path(__file__).parent / "assets"
ROBOT = ASSETS / "robot.png"
AVATAR = str(ASSETS / "robot_avatar.png")
USER_AVATAR = ":material/person:"

MAX_MATCHES = 1000
MAX_CANDIDATES = 50
PAGE_SIZES = [
    6,
    12,
    24,
    48,
]  # cards per load below the top match; multiples of three per row
DEFAULT_PAGE_SIZE = 12
DEFAULT_REGION = "Hela Sverige"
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
LEVEL_COLORS = {
    "Strong match": "#2ee6a6",
    "Good match": "#5aa8ff",
    "Weak match": "#f5b544",
}

SEARCH_CSS = """
<style>
/* Chat messages: the robot's on the left in a card, the user's on the right */
[data-testid="stChatMessage"] { background:transparent; padding:.4rem 0; gap:.9rem; }
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] { background:linear-gradient(180deg, #0f1f38, #0b1a30);
  border:1px solid #2d476b; border-radius:16px; padding:1rem 1.2rem; }
/* The user's avatar is an icon (Custom), the robot's an image */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"]) { flex-direction:row-reverse; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"]) [data-testid="stChatMessageContent"] {
  margin-left:auto; background:#10284b; border-color:#244c80; }
[data-testid="stChatMessageAvatarImage"] img { border-radius:12px; }
.mm-file { display:inline-flex; align-items:center; gap:.55rem; padding:.45rem .8rem; margin:.15rem .3rem .15rem 0;
  border-radius:10px; background:#0a172a; border:1px solid #244c80; color:#a9d6ff; font-weight:600; font-size:.9rem; }
.mm-file small { color:#6f82a5; font-weight:500; }
/* Welcome */
.st-key-welcome { margin-top:2.5rem; padding:1.5rem; border-radius:20px; border:1px solid #1c3052;
  background:radial-gradient(ellipse at 25% 50%, rgba(75,75,255,.14), transparent 55%), #0a1529; }
.mm-greeting .mm-bot { color:#d7baff; font-weight:700; font-size:.9rem; margin-bottom:.4rem; }
.mm-greeting h2 { font-size:clamp(1.5rem, 2.6vw, 2.1rem) !important; line-height:1.2 !important; margin:0 0 .6rem !important; }
.mm-greeting p { color:#aab9d2; font-size:1.02rem; margin:0; }
/* CV review form: a subtle border so the fields stand out from the message card */
.st-key-anchor_review [data-testid="stTextInputRootElement"],
.st-key-anchor_review [data-testid="stTextAreaRootElement"] { border-color:#244c80; }
.st-key-anchor_review [data-testid="stTextInputRootElement"]:focus-within,
.st-key-anchor_review [data-testid="stTextAreaRootElement"]:focus-within { border-color:#8738ed; }
/* Pills */
.mm-pills { display:flex; flex-wrap:wrap; gap:.4rem; margin:.35rem 0; }
.mm-pill { display:inline-block; padding:.2rem .65rem; border-radius:999px; font-size:.8rem; font-weight:600;
  background:#10284b; border:1px solid #244c80; color:#a9d6ff; }
.mm-pill.ok { background:#062822; border-color:#2ee6a666; color:#2ee6a6; }
.mm-pill.miss { background:transparent; border-color:#f5b54466; color:#f5b544; }
.mm-level { display:inline-block; padding:.2rem .7rem; border-radius:999px; font-size:.8rem; font-weight:700;
  background:#0a172a; border:1px solid currentColor; font-variant-numeric:tabular-nums; white-space:nowrap; flex-shrink:0; }
.mm-meta { color:#aab9d2; font-size:.9rem; }
.mm-meta b { color:#5aa8ff; font-weight:600; }
.mm-skills { font-size:.86rem; line-height:1.55; margin-top:.5rem; color:#aab9d2; }
.mm-skills .ok { color:#2ee6a6; } .mm-skills .miss { color:#f5b544; }
.mm-bar { height:6px; border-radius:999px; background:#10284b; margin:.55rem 0 .2rem; overflow:hidden; }
.mm-bar > div { height:100%; border-radius:999px; background:linear-gradient(90deg, #5aa8ff, #2ee6a6); }
/* Cards */
[class*="st-key-topcard_"] { padding:1.6rem 1.7rem !important; border-radius:20px !important; border:1px solid #2d476b !important;
  background:radial-gradient(ellipse at 0% 100%, rgba(46,230,166,.10), transparent 45%),
             linear-gradient(160deg, #13284a, #0b1a30) !important; }
[class*="st-key-card_"] { padding:1.1rem 1.15rem !important; border-radius:16px !important; border:1px solid #2d476b !important;
  background:linear-gradient(180deg, #0f1f38, #081325) !important; min-height:15.5rem; }
[class*="st-key-card_"]:hover, [class*="st-key-topcard_"]:hover { border-color:#5aa8ff66 !important; }
[class*="st-key-card_"] > div:last-child { margin-top:auto; }
.mm-badge { display:inline-flex; gap:.35rem; align-items:center; padding:.25rem .7rem; border-radius:999px; font-size:.78rem;
  font-weight:700; background:#062822; border:1px solid #2ee6a666; color:#2ee6a6; }
.mm-top-title { font-family:'Plus Jakarta Sans', sans-serif; font-size:clamp(1.4rem, 2.4vw, 1.9rem); font-weight:800;
  letter-spacing:-.025em; line-height:1.2; margin:.8rem 0 .35rem; }
.mm-card-title { font-weight:700; font-size:1.05rem; line-height:1.3; margin:.55rem 0 .15rem; }
.mm-card-head { display:flex; justify-content:space-between; align-items:center; gap:.5rem; }
.mm-card-head .mm-meta { min-width:0; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; }
.mm-section { display:flex; align-items:center; gap:.6rem; margin:2rem 0 .3rem; font-family:'Plus Jakarta Sans', sans-serif;
  font-size:1.3rem; font-weight:800; letter-spacing:-.02em; }
/* Divider before each batch of loaded cards */
.mm-loaded { display:flex; align-items:center; gap:.8rem; margin:1.4rem 0 .3rem; color:#5aa8ff; font-size:.78rem;
  font-weight:700; letter-spacing:.05em; text-transform:uppercase; white-space:nowrap; }
.mm-loaded::before, .mm-loaded::after { content:""; flex:1; height:1px; background:linear-gradient(90deg, transparent, #2d476b); }
.mm-loaded::after { background:linear-gradient(90deg, #2d476b, transparent); }
/* Scroll targets stop below the sticky nav bar (static on phones) */
[class*="st-key-anchor_"] { scroll-margin-top:5.5rem; }
@media (max-width: 760px) { [class*="st-key-anchor_"] { scroll-margin-top:1rem; } }
/* Candidate cards: identifier and score, role, evidence, then the actions at the bottom */
[class*="st-key-actions_"] { gap:.6rem; padding-top:.8rem; border-top:1px solid #1c3052; }
.mm-cand-label { color:#5aa8ff; font-size:.75rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; }
.mm-badge + .mm-cand-label { margin-left:.6rem; }
.mm-cand-tags { color:#aab9d2; font-size:.88rem; margin-top:.15rem; }
.mm-req-head { color:#d7e3fd; font-size:.75rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase;
  margin:.9rem 0 .5rem; padding-top:.9rem; border-top:1px solid #1c3052; }
.mm-req { font-size:.9rem; font-weight:600; } .mm-req.ok { color:#2ee6a6; } .mm-req.miss { color:#f5b544; margin-top:.35rem; }
[class*="st-key-why_"] { padding:.75rem .9rem; border-radius:12px; background:#10284b80; border:1px solid #1c3052; }
.mm-why-head { color:#d7e3fd; font-size:.85rem; font-weight:700; margin-bottom:.3rem; }
[class*="st-key-why_"] p { color:#aab9d2; font-size:.9rem; line-height:1.45; margin:0; }
[class*="st-key-why_"] .stButton > button { border:0; background:transparent; padding:0; min-height:0; }
[class*="st-key-why_"] .stButton > button p { color:#5aa8ff; font-size:.88rem; }
/* Grid cards keep the summary to four lines; the full text is in the assessment dialog */
[class*="st-key-card_cand_"] [class*="st-key-why_"] p { display:-webkit-box; -webkit-line-clamp:4;
  -webkit-box-orient:vertical; overflow:hidden; }
.mm-req.none { color:#aab9d2; margin-top:.35rem; }
[class*="st-key-invite_"] { padding:.75rem .9rem; border-radius:12px; background:#062822; border:1px solid #2ee6a640; }
.mm-invite-head { color:#2ee6a6; font-size:.9rem; font-weight:700; }
.mm-invite-text { color:#aab9d2; font-size:.82rem; margin-top:.15rem; }
/* Contact details of an invited candidate (M3-8) */
[class*="st-key-contact_"] { padding:.75rem .9rem; border-radius:12px; background:#062822; border:1px solid #2ee6a666; gap:.45rem; }
.mm-contact-head { color:#2ee6a6; font-size:.75rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; }
.mm-contact-name { color:#eef3ff; font-weight:700; font-size:1.02rem; margin:.15rem 0; }
.mm-contact a { color:#5aa8ff; overflow-wrap:anywhere; }
/* Bottom bar: the input, then the filters; the background fades in at the top so the chat scrolls under it */
[data-testid="stBottom"] > div { background:linear-gradient(180deg, transparent, #071326 2rem); }
[data-testid="stBottomBlockContainer"] { padding-top:2rem; padding-bottom:1rem; }
/* The input and the filter row under it share one centred 600px column */
[data-testid="stChatInput"], .st-key-bottom_filters { max-width:600px; margin-inline:auto; }
[data-testid="stChatInput"] > div { padding:.45rem .40rem; }
.mm-chips { display:flex; flex-wrap:wrap; gap:.35rem; align-items:center; color:#6f82a5; font-size:.8rem; }
</style>
"""


def place_of(item: dict) -> str:
    return (
        ", ".join(p for p in (item.get("municipality"), item.get("region")) if p)
        or "Location not specified"
    )


def _pills(items: list[str], kind: str = "") -> str:
    return "".join(
        f"<span class='mm-pill {kind}'>{html.escape(i)}</span>" for i in items
    )


def _skills_line(job: dict) -> str:
    """'✓ 5 matching skills' / '✗ 2 missing (Go, Redis)' for a grid card."""
    if "matched" not in job:
        return ""
    missing = job["missing"]
    names = ", ".join(missing)
    names = (
        f" ({html.escape(names if len(names) <= 45 else names[:44].rstrip(', ') + '…')})"
        if missing
        else ""
    )
    return (
        f"<div class='mm-skills'><span class='ok'>✓ {len(job['matched'])} matching skills</span><br>"
        f"<span class='miss'>✗ {len(missing)} missing{names}</span></div>"
    )


def _level(job: dict) -> str:
    level = job.get("match_level", "Match")
    color = LEVEL_COLORS.get(level, "#8ea0bd")
    return f"<span class='mm-level' style='color:{color}'>{html.escape(level)} {job['score']:.2f}</span>"


def _bar(fraction: float) -> str:
    return f"<div class='mm-bar'><div style='width:{max(0.0, min(fraction, 1.0)):.0%}'></div></div>"


def _robot_says(text: str) -> None:
    """A robot message; the text is ours, so it may hold HTML (escape anything the user typed)."""
    with st.chat_message("assistant", avatar=AVATAR):
        st.markdown(text, unsafe_allow_html=True)


def _user_says(query: dict) -> None:
    with st.chat_message("user", avatar=USER_AVATAR):
        if query.get("text"):
            text = query["text"]
            st.markdown(text if len(text) <= 400 else text[:400] + "…")
        if query.get("files"):
            st.html(
                "".join(
                    f"<span class='mm-file'>📄 {html.escape(name)} <small>{size // 1024} KB</small></span>"
                    for name, size in query["files"]
                )
            )


def _scroll_to_pending(chat: dict) -> None:
    """Scroll to the start of what the last action added (chat["scroll"] names its anchor_ container)."""
    target = chat.pop("scroll", None)
    if target:
        st.session_state.scrolls = st.session_state.get("scrolls", 0) + 1
        st.html(
            # The counter makes the HTML differ each time, so the script runs again
            f"<script>/* {st.session_state.scrolls} */ setTimeout(() => document.querySelector("
            f"'.st-key-anchor_{target}')?.scrollIntoView({{behavior: 'smooth', block: 'start'}}), 150);</script>",
            unsafe_allow_javascript=True,
        )


def _welcome(greeting: str, text: str, suggestions: list[str], key: str) -> str | None:
    with st.container(key="welcome"):
        image_col, text_col = st.columns(
            [1, 1.5], vertical_alignment="center", gap="large"
        )
        image_col.image(ROBOT, alt="The Machines Match robot holding a laptop")
        with text_col:
            st.html(
                f"<div class='mm-greeting'><div class='mm-bot'>Machines Match AI</div>"
                f"<h2>{greeting}</h2><p>{text}</p></div>"
            )
            return st.pills("Try starting with", suggestions, key=key)


# --- Find jobs -------------------------------------------------------------------------------

FILTER_DEFAULTS = {
    "region": DEFAULT_REGION,
    "remote_only": False,
    "page_size": DEFAULT_PAGE_SIZE,
}


def _jobs_filters() -> dict:
    return {
        "region": None
        if st.session_state.region == DEFAULT_REGION
        else st.session_state.region,
        "min_score": st.session_state.min_score,
        "remote_only": st.session_state.remote_only,
    }


def _jobs_bottom_bar():
    with st.bottom:
        prompt = st.chat_input(
            "Type a job title, or attach your CV (PDF). A second PDF is read as your cover letter.",
            accept_file="multiple",
            file_type=["pdf"],
            key="jobs_input",
        )
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            gap="small",
            key="bottom_filters",
        ):
            with st.popover("Filters", icon=":material/tune:"):
                st.selectbox("Region", [DEFAULT_REGION, *REGIONS], key="region")
                st.slider(
                    "Minimum match",
                    0.30,
                    0.80,
                    step=0.01,
                    key="min_score",
                    help="Weak ≥ 0.38 · Good ≥ 0.50 · Strong ≥ 0.60",
                )
                st.toggle("Remote only", key="remote_only")
                st.selectbox(
                    "Jobs per load",
                    PAGE_SIZES,
                    key="page_size",
                    on_change=lambda: st.session_state.jobs_chat.pop("shown", None),
                )
            chips = [
                st.session_state.region,
                f"Min match {st.session_state.min_score:.2f}",
            ]
            if st.session_state.remote_only:
                chips.append("Remote only")
            st.html(f"<div class='mm-chips'>{_pills(chips)}</div>")
    return prompt


def _start_jobs_query(chat: dict, prompt) -> None:
    files = prompt.files[:2] if "files" in prompt and prompt.files else []
    chat.clear()
    if files:
        # The file bytes stay in this session only: needed again if the candidate opts in to storing the PDF (M2-9)
        chat["query"] = {
            "kind": "cv",
            "files": [(f.name, f.size) for f in files],
            "pdfs": [f.getvalue() for f in files],
        }
    elif prompt.text.strip():
        chat["query"] = {"kind": "term", "text": prompt.text.strip()}


def _review_cv(cv: CandidateCV) -> tuple[CandidateCV, bool, bool] | None:
    """The extracted CV as an editable form; returns the corrected CV and both opt-ins once confirmed."""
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
    with st.form("review_cv", border=False):
        if missing:
            st.warning(
                f"Nothing found for: {', '.join(missing)}. Add it below if your CV has it."
            )
        name_col, email_col = st.columns(2)
        name = name_col.text_input("Name", cv.name or "")
        email = email_col.text_input("Email", cv.email or "")
        profile = st.text_area("Profile", cv.profile or "", height=100)
        skills = st.text_input("Skills (comma-separated)", ", ".join(cv.skills))
        lang_col, terms_col = st.columns(2)
        languages = lang_col.text_input(
            "Languages (comma-separated)", ", ".join(cv.languages)
        )
        search_terms = terms_col.text_input(
            "Job search terms (comma-separated)",
            ", ".join(cv.search_terms),
            help="What we search Platsbanken for, e.g. job titles.",
        )
        exp_col, edu_col = st.columns(2)
        with exp_col:
            st.markdown("**Experience**")
            experience = st.data_editor(
                _table_rows(cv.experience, Experience),
                num_rows="dynamic",
                width="stretch",
            )
        with edu_col:
            st.markdown("**Education**")
            education = st.data_editor(
                _table_rows(cv.education, Education),
                num_rows="dynamic",
                width="stretch",
            )
        projects = st.text_area(
            "Projects (one per line)", "\n".join(cv.projects), height=90
        )
        letter_summary = cv.cover_letter_summary
        if letter_summary is not None:
            letter_summary = st.text_area(
                "Cover letter summary",
                letter_summary,
                height=90,
                help="Used for matching together with your CV.",
            )
        with st.container(border=True):
            add_to_pool = st.checkbox(
                "Add my CV to the anonymous candidate pool",
                help="Employers can then find your skills and experience. Your name and email stay hidden.",
                key=f"add_to_pool_{cv.id}",  # unticked again for every new CV
            )
            store_pdf = st.checkbox(
                "Let employers who invite me to an interview view my original CV",
                help="Only together with the candidate pool. We store your PDF privately, under an anonymous name.",
                key=f"store_pdf_{cv.id}",
            )
        confirmed = st.form_submit_button(
            "Looks correct, find jobs", type="primary", icon=":material/arrow_forward:"
        )
    if not confirmed:
        return None
    if not _split(search_terms, ","):
        st.error("Add at least one job search term.")
        return None
    if store_pdf and not add_to_pool:
        st.error(
            "Your original CV can only be shared when you add your CV to the candidate pool."
        )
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


def _table_rows(items: list, model: type) -> list[dict]:
    # One blank row when the LLM found nothing, so the table still shows its columns
    return [item.model_dump() for item in items] or [
        dict.fromkeys(model.model_fields, "")
    ]


def _from_rows(rows: list[dict], model: type, required: str) -> list:
    """Edited table rows back to models; rows without the required field are dropped."""
    cleaned = [
        {k: (v.strip() or None) if isinstance(v, str) else None for k, v in row.items()}
        for row in rows
    ]
    return [model(**row) for row in cleaned if row.get(required)]


def _split(text: str, sep: str) -> list[str]:
    return [part.strip() for part in text.split(sep) if part.strip()]


def _extract(chat: dict) -> bool:
    """Read and structure the CV with visible steps. False when a PDF has no text."""
    with st.chat_message("assistant", avatar=AVATAR):
        with st.status(":shimmer[Reading your CV]", type="step") as step:
            texts = [read_cv(io.BytesIO(pdf)) for pdf in chat["query"]["pdfs"]]
            if not all(texts):
                step.update(
                    label="I couldn't read any text from one of the PDFs", state="error"
                )
                return False
            step.update(
                label="Read your CV" + (" and cover letter" if len(texts) > 1 else ""),
                state="complete",
            )
        with st.status(
            ":shimmer[Extracting your skills and experience]", type="step"
        ) as step:
            chat["cv"] = extract_cv(texts[0], texts[1] if len(texts) > 1 else None)
            step.update(
                label=f"Found {len(chat['cv'].skills)} skills", state="complete"
            )
    return True


def _run_job_search(chat: dict, filters: dict) -> None:
    profile_text, search_terms, skills = chat["profile"]
    with st.chat_message("assistant", avatar=AVATAR):
        with st.status(
            ":shimmer[Searching Platsbanken and ranking the ads]", type="step"
        ) as step:
            chat["result"] = match_cv(
                profile_text,
                search_terms,
                region=filters["region"],
                remote_only=filters["remote_only"],
                top_k=MAX_MATCHES,
                min_score=filters["min_score"],
            )
            step.update(
                label=f"Found {len(chat['result'].jobs)} matching ads", state="complete"
            )
    chat["filters"] = filters
    chat["scroll"] = "results"
    chat.pop("shown", None)


def _no_results(chat: dict) -> None:
    """The robot suggests filter changes; each one reruns the search with the new filters."""
    fixes = []
    if st.session_state.min_score > 0.30:
        lower = round(max(0.30, st.session_state.min_score - 0.05), 2)
        fixes.append((f"Lower minimum match to {lower:.2f}", "min_score", lower))
    if st.session_state.region != DEFAULT_REGION:
        fixes.append(("Search all of Sweden", "region", DEFAULT_REGION))
    if st.session_state.remote_only:
        fixes.append(("Include on-site jobs", "remote_only", False))
    with st.chat_message("assistant", avatar=AVATAR):
        st.markdown("**No live jobs matched this search.**")
        if fixes:
            st.markdown("Try one of these and I'll search again:")
            with st.container(horizontal=True):
                for label, key, value in fixes:
                    st.button(
                        label,
                        key=f"fix_{key}",
                        on_click=st.session_state.__setitem__,
                        args=(key, value),
                    )
        else:
            st.markdown(
                "Try another job title"
                + (", or edit your job search terms above." if chat.get("cv") else ".")
            )


@st.dialog("Job description", width="large")
def _show_description(job: dict) -> None:
    st.subheader(job.get("title") or "Untitled position")
    st.caption(f"{job.get('employer') or 'Okänd arbetsgivare'} · {place_of(job)}")
    if "matched" in job:
        matched_col, missing_col = st.columns(2)
        matched_col.markdown(
            "**Your matching skills**  \n"
            + ("  \n".join(f"✅ {m}" for m in job["matched"]) or "–")
        )
        missing_col.markdown(
            "**Missing skills**  \n"
            + ("  \n".join(f"❌ {m}" for m in job["missing"]) or "–")
        )
    with st.container(height=380, border=True):
        st.markdown(
            (job.get("description") or "No description available.").replace(
                "\n", "  \n"
            )
        )
    st.link_button(
        "Apply on Platsbanken",
        job["url"],
        type="primary",
        icon=":material/open_in_new:",
        width="stretch",
    )


def _top_job_card(job: dict) -> None:
    skills = ""
    if "matched" in job:
        skills = (
            f"<div class='mm-meta' style='margin-top:1rem'><span style='color:#2ee6a6'>✓ {len(job['matched'])} matching skills</span></div>"
            f"<div class='mm-pills'>{_pills(job['matched'], 'ok')}</div>"
            f"<div class='mm-meta'><span style='color:#f5b544'>✗ {len(job['missing'])} missing skills</span></div>"
            f"<div class='mm-pills'>{_pills(job['missing'], 'miss')}</div>"
        )
    with st.container(key=f"topcard_{job['id']}"):
        st.html(
            f"<div class='mm-card-head'><span class='mm-badge'>★ Top match</span>{_level(job)}</div>"
            f"<div class='mm-top-title'>{html.escape(job.get('title') or 'Untitled position')}</div>"
            f"<div class='mm-meta'><b>{html.escape(job.get('employer') or 'Okänd arbetsgivare')}</b> · "
            f"{html.escape(place_of(job))}</div>{_bar(job['score'])}{skills}"
        )
        with st.container(horizontal=True, horizontal_alignment="right"):
            if st.button(
                "Description", key=f"desc_{job['id']}", icon=":material/description:"
            ):
                _show_description(job)
            st.link_button(
                "Apply on Platsbanken",
                job["url"],
                type="primary",
                icon=":material/open_in_new:",
            )


def _job_card(job: dict) -> None:
    with st.container(key=f"card_{job['id']}"):
        st.html(
            f"<div class='mm-card-head'>{_level(job)}<span class='mm-meta'>{html.escape(place_of(job))}</span></div>"
            f"<div class='mm-card-title'>{html.escape(job.get('title') or 'Untitled position')}</div>"
            f"<div class='mm-meta'><b>{html.escape(job.get('employer') or 'Okänd arbetsgivare')}</b></div>"
            f"{_skills_line(job)}"
        )
        with st.container(horizontal=True):
            if st.button("Description", key=f"desc_{job['id']}", width="stretch"):
                _show_description(job)
            st.link_button(
                "Apply", job["url"], icon=":material/open_in_new:", width="stretch"
            )


def _grid(items: list[dict], card) -> None:
    # Three equal-width cards per row
    for start in range(0, len(items), 3):
        cols = st.columns(3, gap="medium")
        for col, item in zip(cols, items[start : start + 3]):
            with col:
                card(item)


def _loaded_batches(items: list, size: int, card, noun: str, prepare=None) -> None:
    """The cards one load at a time; each later load starts with a divider that the page scrolls to."""
    for start in range(0, len(items), size):
        batch = items[start : start + size]
        if start:
            with st.container(key=f"anchor_more_{start // size}"):
                st.html(f"<div class='mm-loaded'>{len(batch)} more {noun} loaded</div>")
        if prepare:
            prepare(batch)
        _grid(batch, card)


def _load_more(chat: dict, shown: int, size: int, left: int, key: str) -> None:
    with st.container(horizontal_alignment="center"):
        st.button(
            f"Load {min(size, left)} more ({left} left)",
            icon=":material/expand_more:",
            # shown is always a whole number of loads, so the new load is batch shown // size
            on_click=lambda: chat.update(
                shown=shown + size, scroll=f"more_{shown // size}"
            ),
            key=key,
        )


def _job_results(chat: dict) -> None:
    result = chat["result"]
    if not result.jobs:
        with st.container(key="anchor_results"):
            _no_results(chat)
        return
    size = st.session_state.page_size
    shown = chat.get("shown", size)
    jobs = result.jobs[: 1 + shown]  # already sorted, best first
    with st.container(key="anchor_results"):
        _robot_says(
            f"I found **{len(result.jobs)}** matching jobs on Platsbanken. Here are the best ones.  \n"
            f"<span class='mm-meta'>Searched for {html.escape(', '.join(f'“{t}”' for t in result.search_terms))} · "
            f"{result.fetched} ads fetched · {result.stored} new</span>"
        )
    skills = chat["profile"][2]

    def compare(batch: list[dict]) -> None:
        todo = [job for job in batch if "skills_checked" not in job]
        if skills and todo:
            with st.spinner(f"Comparing your skills with {len(todo)} jobs…"):
                # Only the skills list goes to the chat model
                compare_skills(skills, todo)
        for job in todo:
            job["skills_checked"] = True

    compare(jobs[: 1 + size])
    _top_job_card(jobs[0])
    if len(jobs) > 1:
        st.html(
            f"<div class='mm-section'>More matches <span class='mm-pill'>{len(result.jobs) - 1}</span></div>"
        )
        _loaded_batches(jobs[1:], size, _job_card, "jobs", prepare=compare)
    left = len(result.jobs) - len(jobs)
    if left:
        _load_more(chat, shown, size, left, key="load_more")


def find_jobs_page() -> None:
    st.html(SEARCH_CSS)
    # Re-assign the filter keys so they survive visits to other pages, where the widgets aren't drawn
    for key, default in (
        FILTER_DEFAULTS | {"min_score": get_settings().min_similarity}
    ).items():
        st.session_state[key] = st.session_state.get(key, default)
    chat = st.session_state.setdefault("jobs_chat", {})
    _jobs_chat(chat)
    _scroll_to_pending(chat)


def _jobs_chat(chat: dict) -> None:
    prompt = _jobs_bottom_bar()
    if prompt:
        _start_jobs_query(chat, prompt)
    if not chat.get("query"):
        choice = _welcome(
            "Hi! Attach your CV, or type a job title, and I'll find live jobs that fit you.",
            "I compare what your experience means with every ad from Arbetsförmedlingen's Platsbanken, "
            "not just the keywords. Use the paperclip below to attach your CV as a PDF.",
            ["Data engineer", "Sjuksköterska", "Lagerarbetare"],
            key="jobs_suggestion",
        )
        if not choice:
            return
        chat["query"] = {"kind": "term", "text": choice}

    query = chat["query"]
    _user_says(query)
    if query["kind"] == "term":
        chat.setdefault("profile", (query["text"], [query["text"]], []))
    else:
        if "cv" not in chat:
            if not _extract(chat):
                return
            chat["scroll"] = "review"
        confirmed = "profile" in chat
        with (
            st.container(key="anchor_review"),
            st.chat_message("assistant", avatar=AVATAR),
        ):
            if not confirmed:
                st.markdown(
                    "Here's what I read from your CV. Correct anything that's wrong before I search Platsbanken."
                )
            with st.expander(
                "Your details" if confirmed else "Check your details",
                expanded=not confirmed,
            ):
                reviewed = _review_cv(chat["cv"])
        if reviewed:
            cv, add_to_pool, store_pdf = reviewed
            if add_to_pool:
                # Only with the second opt-in (M2-9); otherwise pdf stays None
                pdf = upload_cv_pdf(cv, query["pdfs"][0]) if store_pdf else None
                cv = cv.model_copy(update={"pdf": pdf})
                upsert_cvs([cv], source="platform")
            chat["cv"] = cv
            # Only the matching-relevant fields go to Azure, never name or email
            chat["profile"] = (embedding_text(cv), cv.search_terms, cv.skills)
            chat.pop("filters", None)  # search (again) with the corrected details
        if "profile" not in chat:
            return

    filters = _jobs_filters()
    if chat.get("filters") != filters:
        _run_job_search(chat, filters)
        st.rerun()  # redraw without the step list
    _job_results(chat)


# --- Find candidates -------------------------------------------------------------------------


def _candidate_label(index: int) -> str:
    # Anonymous label; the real name stays hidden (M3-8)
    return f"Candidate {index + 1}"


def _ai_level(ai_score: int | None) -> str:
    if ai_score is None:
        return "Not assessed"
    if ai_score >= 75:
        return "Strong match"
    if ai_score >= 50:
        return "Good match"
    return "Weak match"


def _fit(candidate: dict) -> str:
    level = _ai_level(candidate.get("ai_score"))
    color = LEVEL_COLORS.get(level, "#8ea0bd")
    score = candidate.get("ai_score")
    return f"<span class='mm-level' style='color:{color}'>{level} · {score if score is not None else '–'}/100</span>"


@st.dialog("Full assessment", width="large")
def _show_assessment(candidate: dict, index: int) -> None:
    st.subheader(_candidate_label(index))
    st.caption(
        f"AI fit {candidate.get('ai_score', '–')}/100 · similarity {candidate['score']:.2f} · {_category(candidate)}"
    )
    if candidate.get("ai_summary"):
        st.markdown(candidate["ai_summary"])
    meets_col, missing_col = st.columns(2)
    if candidate.get("matched"):
        meets_col.markdown(
            "**Meets**  \n" + "  \n".join(f"✅ {m}" for m in candidate["matched"])
        )
    if candidate.get("missing"):
        missing_col.markdown(
            "**Missing**  \n" + "  \n".join(f"❌ {m}" for m in candidate["missing"])
        )
    st.caption("The AI suggests; you decide.")


@st.dialog("Candidate CV", width="large")
def _show_candidate_cv(candidate: dict, index: int) -> None:
    st.subheader(_candidate_label(index))
    st.caption(
        f"{_category(candidate)} · "
        f"{'Kaggle dataset' if candidate.get('source') == 'kaggle' else 'Uploaded on the platform'}"
    )
    _contact_block(candidate["id"], "dialog")
    with st.container(height=420, border=True):
        if candidate.get("profile"):
            st.markdown(f"**Profile**  \n{candidate['profile']}")
        if candidate.get("experience"):
            st.markdown("**Experience**")
            for job in candidate["experience"]:
                meta = " · ".join(
                    p for p in (job.get("company"), job.get("period")) if p
                )
                st.markdown(f"- **{job['title']}**" + (f" — {meta}" if meta else ""))
                if job.get("description"):
                    st.caption(job["description"])
        if candidate.get("education"):
            st.markdown("**Education**")
            for edu in candidate["education"]:
                meta = " · ".join(
                    p for p in (edu.get("school"), edu.get("period")) if p
                )
                st.markdown(f"- {edu['degree']}" + (f" — {meta}" if meta else ""))
        for label, field in [("Skills", "skills"), ("Languages", "languages")]:
            if candidate.get(field):
                st.markdown(f"**{label}**  \n{', '.join(candidate[field])}")
        if candidate.get("projects"):
            st.markdown("**Projects**")
            for project in candidate["projects"]:
                st.markdown(f"- {project}")


def _category(candidate: dict) -> str:
    # Job family the AI agent assigned while scoring (M3-5)
    return candidate.get("category") or "Uncategorised"


def _role(candidate: dict) -> str:
    experience = candidate.get("experience") or []
    return experience[0]["title"] if experience else "No roles listed"


def _picked(candidates: list[dict]) -> list[int]:
    """Ranks of the candidates ticked for comparison (M3-7), best first."""
    return [
        rank
        for rank, cv in enumerate(candidates)
        if st.session_state.get(f"pick_{cv['id']}")
    ]


def _compare_toggle(candidate: dict) -> None:
    key = f"pick_{candidate['id']}"
    # At most two: once two are ticked, the other boxes are disabled
    full = len(_picked(st.session_state.candidates_chat["candidates"])) >= 2
    st.checkbox("Compare", key=key, disabled=full and not st.session_state.get(key))


@st.dialog("Invite candidate to interview?", icon=":material/send:")
def _invite_dialog(candidate: dict, index: int) -> None:
    st.markdown(
        f"You are about to select **{_candidate_label(index)}** for the interview stage."
    )
    st.markdown(":material/contact_mail: **You'll see their contact details**")
    st.caption(
        "Their name and email appear on the card, and their original CV if they chose to share it."
    )
    st.markdown(":material/schedule: **What happens next**")
    st.caption(
        "You contact the candidate yourself to arrange the interview. "
        "No message is sent to them automatically, and no interview is scheduled."
    )
    with st.container(horizontal=True):
        if st.button("Cancel", width="stretch"):
            st.rerun()
        if st.button(
            "Confirm invite", type="primary", icon=":material/send:", width="stretch"
        ):
            # Name, email and pdf live only here, never in the candidate dicts that go to the AI agent
            st.session_state.setdefault("invited", {})[candidate["id"]] = (
                accepted_contact(candidate["id"])
            )
            st.rerun()


def _contact_block(cv_id: str, where: str) -> None:
    """Name, email and original CV of an invited candidate (M3-8); nothing for the others."""
    contact = st.session_state.get("invited", {}).get(cv_id)
    if not contact:
        return
    with st.container(key=f"contact_{where}_{cv_id}"):
        email = contact.get("email")
        st.html(
            "<div class='mm-contact'><div class='mm-contact-head'>✓ Invited to interview</div>"
            f"<div class='mm-contact-name'>{html.escape(contact.get('name') or 'No name given')}</div>"
            + (
                f"<a href='mailto:{html.escape(email, quote=True)}'>{html.escape(email)}</a>"
                if email
                else "No email given"
            )
            + "</div>"
        )
        if contact.get("pdf"):
            st.link_button(
                "Original CV",
                cv_pdf_url(contact["pdf"]),
                key=f"pdf_{where}_{cv_id}",
                icon=":material/picture_as_pdf:",
            )
        else:
            st.caption("The candidate did not share their original CV.")


def _card_head(candidate: dict, index: int, badge: str = "") -> str:
    """Identifier and score, the latest role, then category and the first matched requirements."""
    tags = " · ".join([_category(candidate), *(candidate.get("matched") or [])[:3]])
    return (
        f"<div class='mm-card-head'><span>{badge}<span class='mm-cand-label'>{_candidate_label(index)}</span></span>"
        f"{_fit(candidate)}</div>"
        f"<div class='mm-card-title'>{html.escape(_role(candidate))}</div>"
        f"<div class='mm-cand-tags'>{html.escape(tags)}</div>"
    )


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}{'' if n == 1 else 's'}"


def _requirements(candidate: dict, pills: bool = False) -> str:
    matched, missing = candidate.get("matched") or [], candidate.get("missing") or []
    return (
        "<div class='mm-req-head'>Requirement match</div>"
        f"<div class='mm-req ok'>✓ {_count(len(matched), 'requirement')} met</div>"
        f"{_bar(len(matched) / max(len(matched) + len(missing), 1))}"
        + (f"<div class='mm-pills'>{_pills(matched, 'ok')}</div>" if pills else "")
        + (
            f"<div class='mm-req miss'>! {_count(len(missing), 'requirement')} missing</div>"
            if missing
            else "<div class='mm-req none'>No requirements missing</div>"
        )
        + (f"<div class='mm-pills'>{_pills(missing, 'miss')}</div>" if pills else "")
    )


def _why(candidate: dict, index: int) -> None:
    with st.container(key=f"why_{candidate['id']}", gap="small"):
        st.html(
            "<div class='mm-why-head'>Why this candidate matches</div>"
            f"<p>{html.escape(candidate.get('ai_summary') or 'Not assessed by the AI.')}</p>"
        )
        if st.button(
            "View full assessment",
            key=f"assess_{candidate['id']}",
            type="tertiary",
            icon=":material/arrow_forward:",
            icon_position="right",
        ):
            _show_assessment(candidate, index)


def _card_actions(candidate: dict, index: int) -> None:
    """Reviewing (compare, CV) above the one decision (invite), at the bottom of every card."""
    with st.container(key=f"actions_{candidate['id']}"):
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
        ):
            _compare_toggle(candidate)
            if st.button(
                "View CV", key=f"cv_{candidate['id']}", icon=":material/description:"
            ):
                _show_candidate_cv(candidate, index)
        if candidate["id"] in st.session_state.get("invited", {}):
            _contact_block(candidate["id"], "card")
        else:
            with st.container(key=f"invite_{candidate['id']}", gap="small"):
                st.html(
                    "<div class='mm-invite-head'>Invite to interview</div>"
                    "<div class='mm-invite-text'>Shows their name and email so you can contact them.</div>"
                )
                if st.button(
                    "Invite to interview",
                    key=f"invbtn_{candidate['id']}",
                    type="primary",
                    icon=":material/send:",
                    width="stretch",
                ):
                    _invite_dialog(candidate, index)


def _top_candidate_card(item: tuple[int, dict]) -> None:
    index, candidate = item
    with st.container(key=f"topcard_{candidate['id']}"):
        st.html(
            _card_head(
                candidate, index, badge="<span class='mm-badge'>★ Top candidate</span>"
            )
            + _requirements(candidate, pills=True)
        )
        _why(candidate, index)
        _card_actions(candidate, index)


def _candidate_card(item: tuple[int, dict]) -> None:
    index, candidate = item
    with st.container(key=f"card_cand_{candidate['id']}", height="stretch"):
        st.html(_card_head(candidate, index) + _requirements(candidate))
        _why(candidate, index)
        _card_actions(candidate, index)


RATING_ICONS = {
    "strong": "✅ Strong",
    "partial": "🟡 Partial",
    "not shown": "❌ Not shown",
}


def _show_comparison(comparison: Comparison, label_a: str, label_b: str) -> None:
    winner = {"A": label_a, "B": label_b}.get(comparison.verdict)
    if winner:
        st.success(
            f"**{winner} is likely the better match for this job.**",
            icon=":material/balance:",
        )
    else:
        st.info(
            "**Too close to call.** Compare the evidence below.",
            icon=":material/balance:",
        )
    st.markdown(
        comparison.reason.replace("Candidate A", label_a).replace(
            "Candidate B", label_b
        )
    )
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
            col.markdown(
                f"**Ask {label}**  \n" + "  \n".join(f"• {q}" for q in questions)
            )
    st.caption(
        "The AI read the two CVs in both orders and only names a winner when both readings agree. "
        "“Not shown” means the CV does not mention it. The AI suggests; you decide."
    )


@st.dialog("Compare candidates", width="large")
def _comparison_dialog(chat: dict, ad_text: str, a: int, b: int) -> None:
    # Keep the last comparison, so reopening the same pair needs no new AI call
    if chat.get("comparison", ())[:2] != (a, b):
        candidates = chat["candidates"]
        with st.spinner("Comparing the two CVs against your ad…"):
            chat["comparison"] = (
                a,
                b,
                compare_candidates(ad_text, candidates[a], candidates[b]),
            )
    _show_comparison(chat["comparison"][2], _candidate_label(a), _candidate_label(b))


ALL_CATEGORIES = "All categories"
CANDIDATE_FILTER_DEFAULTS = {"cand_category": ALL_CATEGORIES, "cand_min_fit": 0}


def _candidates_bottom_bar(candidates: list[dict] | None) -> tuple:
    """The input, then the filters and the Compare button once two cards are ticked; returns (prompt, compare clicked)."""
    compare = False
    with st.bottom:
        prompt = st.chat_input(
            "Paste the job ad or requirements, or attach it as a PDF",
            accept_file=True,
            file_type=["pdf"],
            key="candidates_input",
        )
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            gap="small",
            key="bottom_filters",
        ):
            with st.popover("Filters", icon=":material/tune:"):
                counts = Counter(cv.get("category") for cv in candidates or [])
                st.selectbox(
                    "Category",
                    [ALL_CATEGORIES, *CATEGORIES],
                    format_func=lambda c: (
                        f"{c} ({counts[c]})"
                        if candidates and c != ALL_CATEGORIES
                        else c
                    ),
                    help="Job family the AI assigned from each candidate's experience.",
                    key="cand_category",
                )
                st.slider(
                    "Minimum AI fit",
                    0,
                    100,
                    step=5,
                    key="cand_min_fit",
                    help="Good ≥ 50 · Strong ≥ 75",
                )
            chips = [
                st.session_state.cand_category,
                f"Min AI fit {st.session_state.cand_min_fit}",
            ]
            st.html(f"<div class='mm-chips'>{_pills(chips)}</div>")
            picked = _picked(candidates or [])
            if picked:
                compare = st.button(
                    f"Compare selected ({len(picked)})",
                    type="primary",
                    icon=":material/balance:",
                    disabled=len(picked) < 2,
                    help=" and ".join(_candidate_label(i) for i in picked)
                    + ("" if len(picked) == 2 else " · tick one more"),
                    key="compare",
                )
    return prompt, compare


def find_candidates_page() -> None:
    st.html(SEARCH_CSS)
    # Re-assign the filter keys so they survive visits to other pages, where the widgets aren't drawn
    for key, default in CANDIDATE_FILTER_DEFAULTS.items():
        st.session_state[key] = st.session_state.get(key, default)
    chat = st.session_state.setdefault("candidates_chat", {})
    _candidates_chat(chat)
    _scroll_to_pending(chat)


def _candidates_chat(chat: dict) -> None:
    prompt, compare = _candidates_bottom_bar(chat.get("candidates"))
    if prompt:
        chat.clear()  # also drops the last comparison
        for key in [k for k in st.session_state if str(k).startswith("pick_")]:
            del st.session_state[key]
        files = prompt.files if "files" in prompt and prompt.files else []
        chat["query"] = {
            "text": prompt.text.strip(),
            "files": [(f.name, f.size) for f in files],
            "pdf_text": read_cv(files[0]) if files else "",
        }
    if not chat.get("query"):
        choice = _welcome(
            "Paste your job ad, and I'll find matching candidates from our anonymous pool.",
            "Candidates who chose to join the pool are ranked by how well their skills and experience fit your "
            "requirements. You see what they can do, not who they are.",
            [
                "Data engineer with Python, SQL and Azure",
                "Sjuksköterska till akutmottagning",
                "Lagerarbetare med truckkort",
            ],
            key="candidates_suggestion",
        )
        if not choice:
            return
        chat["query"] = {"text": choice, "files": [], "pdf_text": ""}

    query = chat["query"]
    _user_says(query)
    # Job ads hold no candidate data, so the text goes straight to Azure
    ad_text = "\n\n".join(t for t in (query["pdf_text"], query["text"]) if t)
    if not ad_text:
        _robot_says(
            "I couldn't read any text from that PDF. Try pasting the ad as text instead."
        )
        return
    if "candidates" not in chat:
        with st.chat_message("assistant", avatar=AVATAR):
            with st.status(
                ":shimmer[Searching the candidate pool]", type="step"
            ) as step:
                candidates = match_candidates(ad_text, top_k=MAX_CANDIDATES)
                step.update(
                    label=f"Found {len(candidates)} candidates", state="complete"
                )
            if candidates:
                with st.status(
                    f":shimmer[Reading the top {len(candidates)} CVs against your ad]",
                    type="step",
                ) as step:
                    candidates = assess_candidates(ad_text, candidates)
                    step.update(
                        label="Scored every CV against your requirements",
                        state="complete",
                    )
        chat["candidates"] = candidates
        chat["scroll"] = "results"
        st.rerun()

    candidates = chat["candidates"]
    if not candidates:
        _robot_says(
            "**No candidates matched.** Try describing the role in more detail."
        )
        return
    category = st.session_state.cand_category
    # Filters run on the loaded top 50 and keep each candidate's rank, so labels stay the same
    filtered = filter_candidates(
        candidates,
        None if category == ALL_CATEGORIES else category,
        st.session_state.cand_min_fit,
    )
    shown = chat.get("shown", DEFAULT_PAGE_SIZE)
    with st.container(key="anchor_results"):
        _robot_says(
            f"I compared your ad with candidates who joined the pool and ranked the best **{len(candidates)}**. "
            + (
                f"**{len(filtered)}** of them match your filters. "
                if len(filtered) < len(candidates)
                else ""
            )
            + "Names and contact details stay hidden until you invite a candidate to an interview."
        )
    if compare:
        _comparison_dialog(chat, ad_text, *_picked(candidates))
    if not filtered:
        _robot_says(
            "**No candidates match these filters.** Try another category or a lower minimum AI fit."
        )
        return
    _top_candidate_card(filtered[0])
    visible = filtered[1 : 1 + shown]
    if visible:
        st.html(
            f"<div class='mm-section'>More candidates <span class='mm-pill'>{len(filtered) - 1}</span></div>"
        )
        _loaded_batches(visible, DEFAULT_PAGE_SIZE, _candidate_card, "candidates")
    left = len(filtered) - 1 - len(visible)
    if left:
        _load_more(chat, shown, DEFAULT_PAGE_SIZE, left, key="load_more_candidates")
