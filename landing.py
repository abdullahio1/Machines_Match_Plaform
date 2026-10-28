"""Landing page (why Machines Match, how it works, features, privacy, FAQ) and the nav bar shared by every page."""

from pathlib import Path

import streamlit as st

ROBOT = Path(__file__).parent / "assets" / "robot.png"
# Nav bar link label -> id of the landing page section it scrolls to
SECTIONS = {"How it works": "how-it-works", "Features": "features", "Privacy": "privacy", "FAQ": "faq"}

NAV_CSS = """
<style>
[data-testid="stHeader"] { display:none; }
/* Sticky on Streamlit's wrapper: a sticky element can't leave its parent, and the wrapper is the bar's parent.
   The wide shadow, clipped to the bar's height, stretches the background to the window edges. */
[data-testid="stLayoutWrapper"]:has(> .st-key-nav_bar) { position:sticky; top:0; z-index:999;
  margin-bottom:1.5rem; padding:.7rem 0; background:#071326;
  box-shadow:0 0 0 100vmax #071326, 0 1px 0 100vmax #1c3052; clip-path:inset(0 -100vmax -1px); }
.st-key-nav_bar [data-testid="stPageLink"] a { padding:.35rem .7rem; border-radius:8px; }
/* Every home link would get Streamlit's "current page" fill on Home; only the two page buttons show it */
.st-key-nav_home [data-testid="stPageLink"] a, .st-key-nav_sections [data-testid="stPageLink"] a,
.st-key-nav_insights [data-testid="stPageLink"] a { background:transparent; }
.st-key-nav_bar [data-testid="stPageLink"] a:hover { background:#10284b; }
.st-key-nav_bar [data-testid="stPageLink"] p { color:#aab9d2; font-weight:600; font-size:.92rem; }
.st-key-nav_bar [data-testid="stPageLink"] a:hover p { color:#eef3ff; }
.st-key-nav_home [data-testid="stPageLink"] p { font-family:'Plus Jakarta Sans', sans-serif; font-weight:800;
  font-size:1.15rem; letter-spacing:-.02em; color:#eef3ff; }
.st-key-nav_home [data-testid="stPageLink"] span[data-testid="stIconMaterial"] { color:#8b7bff; }
.st-key-nav_home [data-testid="stPageLink"] a:hover { background:transparent; }
.st-key-nav_sections [data-testid="stPageLink"] a:hover { background:#10284b; }
.st-key-nav_candidates [data-testid="stPageLink"] a { border:1px solid #244c80; background:#10284b; }
.st-key-nav_candidates [data-testid="stPageLink"] a:hover { border-color:#5aa8ff; }
.st-key-nav_jobs [data-testid="stPageLink"] a { background:linear-gradient(135deg, #4b4bff, #8738ed 50%, #d82cb2); }
.st-key-nav_jobs [data-testid="stPageLink"] a:hover { box-shadow:0 0 20px rgba(135, 56, 237, .45); }
.st-key-nav_candidates p, .st-key-nav_jobs p, .st-key-nav_candidates span, .st-key-nav_jobs span { color:#eef3ff !important; }
/* On phones the bar wraps to two rows, too tall to keep pinned */
@media (max-width: 760px) { .st-key-nav_sections { display:none; }
  [data-testid="stLayoutWrapper"]:has(> .st-key-nav_bar) { position:static; } }
</style>
"""

LANDING_CSS = """
<style>
.lp-eyebrow { display:inline-flex; align-items:center; gap:.5rem; padding:.3rem .8rem; border-radius:999px;
  background:#10284b; border:1px solid #244c80; color:#a9d6ff; font-size:.8rem; font-weight:600; }
.lp-eyebrow .dot { width:8px; height:8px; border-radius:50%; background:#2ee6a6; box-shadow:0 0 10px #2ee6a6; }
.lp-hero h1 { font-size:clamp(2.25rem, 4.6vw, 3.6rem) !important; line-height:1.08 !important;
  letter-spacing:-.03em; margin:1.1rem 0 1rem !important; padding:0 !important; }
.lp-grad { background:linear-gradient(90deg, #5aa8ff, #8b7bff 55%, #d82cb2);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.lp-lead { color:#aab9d2; font-size:1.13rem; line-height:1.75rem; max-width:36rem; }
.lp-trust { display:flex; flex-wrap:wrap; gap:.4rem 1.1rem; color:#aab9d2; font-size:.88rem; margin-top:.4rem; }
.lp-trust span::before { content:"✓"; color:#2ee6a6; font-weight:800; margin-right:.4rem; }
.lp-strip { margin:2.5rem 0 1rem; padding:1rem 1.25rem; border-radius:16px; background:#0a1529;
  border:1px solid #1c3052; color:#aab9d2; text-align:center; font-size:.95rem; }
.lp-strip b { color:#eef3ff; }
.lp-section { text-align:center; margin:4.5rem auto 1.6rem; max-width:44rem; scroll-margin-top:6rem; }
.lp-kicker { color:#5aa8ff; font-size:.78rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
.lp-section h2 { font-size:clamp(1.75rem, 3vw, 2.5rem) !important; letter-spacing:-.03em; margin:.5rem 0 .6rem !important; }
.lp-section p { color:#aab9d2; font-size:1.05rem; }
.lp-grid { display:grid; gap:1.1rem; grid-template-columns:repeat(var(--cols, 4), minmax(0, 1fr)); }
.lp-card { background:linear-gradient(180deg, #0f1f38, #081325); border:1px solid #2d476b; border-radius:16px;
  padding:1.4rem; text-align:left; transition:border-color .15s ease; }
.lp-card:hover { border-color:#5aa8ff66; }
.lp-card h3 { font-size:1.08rem !important; margin:.7rem 0 .45rem !important; padding:0 !important; }
.lp-card p { color:#aab9d2; font-size:.93rem; line-height:1.45; margin:0; }
.lp-num { font:800 .85rem Inter, sans-serif; color:#5aa8ff; letter-spacing:.08em; }
.lp-tag { display:inline-block; padding:.15rem .6rem; border-radius:999px; font-size:.7rem; font-weight:700;
  letter-spacing:.06em; }
.lp-tag.live { background:#062822; border:1px solid #2ee6a666; color:#2ee6a6; }
.lp-tag.soon { background:#2a2110; border:1px solid #f5b54466; color:#f5b544; }
.lp-privacy { background:#050e1c; border:1px solid #182a47; border-radius:20px; padding:2rem; margin-top:4.5rem; }
.lp-privacy .lp-section { margin-top:.5rem; }
.st-key-lp_final { margin:4.5rem 0 1.5rem; padding:2.6rem 1.5rem 2.2rem; border-radius:20px; text-align:center;
  background:radial-gradient(ellipse at 50% 0%, rgba(135,56,237,.28), transparent 60%), #0a1529; border:1px solid #2d476b; }
.lp-final h2 { font-size:clamp(1.6rem, 3vw, 2.2rem) !important; margin:0 0 .4rem !important; }
.lp-final p { color:#aab9d2; margin:0; }
@media (max-width: 900px) { .lp-grid { --cols: 1 !important; } .lp-privacy { padding:1.25rem; } }
</style>
"""

JOB_SEEKER_STEPS = [
    ("Upload your CV or search", "Attach your CV as a PDF, add a cover letter if you like, or just type a job title."),
    ("Check what the AI read", "Your skills, experience and search terms appear in a form. Correct anything before we match."),
    ("Get ranked live jobs", "Ads from Platsbanken, ranked by how close their meaning is to your profile."),
    ("See skills, then apply", "Each match shows the skills you have and the ones you're missing. Apply on Platsbanken."),
]
EMPLOYER_STEPS = [
    ("Paste your job ad", "Paste the ad or describe the role, or upload the ad as a PDF."),
    ("AI ranks the pool", "We find the closest candidates among people who chose to join the candidate pool."),
    ("Read anonymous profiles", "Candidates appear as Candidate 1, 2… with skills, experience and an AI fit score."),
    ("Invite to an interview", "Name and contact details are shown only after you invite a candidate to an interview."),
]
FEATURES = [
    ("live", "Matching on meaning", "Experience counts even when your CV words it differently from the ad."),
    ("live", "Matched and missing skills", "For every top job, see which of its requirements you meet and which you don't."),
    ("live", "Cover letter adds context", "An optional cover letter adds the roles you want and your motivation to the match."),
    ("live", "Anonymous candidate pool", "Opt in, and employers can find you by skills, without seeing who you are."),
    ("soon", "“I have this skill”", "Missing a skill you actually have? Add it with one click and match again."),
    ("soon", "CV feedback", "Tips on what to add to your CV to match the jobs you want."),
    ("soon", "STAR interview training", "Practise interview answers out loud with an AI interviewer."),
    ("live", "Live Platsbanken jobs", "Every search fetches current ads from Arbetsförmedlingen's open data."),
]
PRIVACY = [
    ("Opt-in candidate pool", "Your CV is stored only if you tick “Add my CV to the candidate pool”. Otherwise nothing is kept."),
    ("Anonymous until invited", "Employers see skills and experience. Your name and email are shown only after they invite you to an interview."),
    ("Your PDF needs its own yes", "Sharing your original CV file is a separate opt-in, stored privately under an anonymous name."),
    ("Name never matched on", "Your name and contact details are left out of the text we use for matching."),
]
FAQ = [
    ("Where do the jobs come from?",
     "From Platsbanken, Arbetsförmedlingen's job board, through JobTech's open data API. Each search fetches current ads."),
    ("Who can see my CV?",
     "Nobody, unless you add it to the candidate pool. Then employers see an anonymous profile (skills, experience, "
     "education) and see your name and email only after they invite you to an interview. Your original PDF is shared only if you "
     "also tick that separate box."),
    ("Do I have to join the candidate pool to find jobs?",
     "No. Job search works without storing anything. The pool is only for being found by employers."),
    ("How does the match score work?",
     "We turn your profile and each job ad into embeddings, numbers that capture meaning, and compare them. "
     "Strong, Good and Weak match are bands of that similarity, so related experience counts even when the words differ."),
    ("Why are candidates anonymous?",
     "So the first look is about skills and experience. Employers see who you are once they decide to take you further."),
    ("Do you use cookies?",
     "Only the ones the app needs to work: a security token for your connection and one that remembers you've "
     "closed the privacy notice. No analytics, tracking or ads."),
    ("Which languages work?",
     "CVs and ads in Swedish or English. The details we extract from your CV are shown in English."),
]


def _card_grid(cards: list[str], cols: int) -> None:
    st.html(f"<div class='lp-grid' style='--cols:{cols}'>{''.join(cards)}</div>")


def _section(kicker: str, title: str, text: str) -> None:
    st.html(
        f"<div class='lp-section' id='{SECTIONS[kicker]}'><div class='lp-kicker'>{kicker}</div>"
        f"<h2>{title}</h2><p>{text}</p></div>"
    )

FOOTER = """
<style>
.lp-footer { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.8rem; margin-top:3rem;
  padding:1.4rem 0 .5rem; border-top:1px solid #1c3052; color:#6f82a5; font-size:.85rem; }
.lp-footer b { color:#eef3ff; }
</style>
<div class='lp-footer'><span><b>Machines Match</b> · Job matching on meaning</span>
<span>Job data: JobTech / Arbetsförmedlingen</span></div>
"""


def nav_bar(
    home: st.Page, find_jobs: st.Page, find_candidates: st.Page, insights: st.Page, current: st.Page
) -> None:
    """Our own top bar on every page; section links open the landing page at that section."""
    active = {find_jobs: "nav_jobs", find_candidates: "nav_candidates", insights: "nav_insights"}.get(current)
    st.html(NAV_CSS)
    if active:
        st.html(f"<style>.st-key-{active} [data-testid='stPageLink'] a {{ box-shadow:inset 0 -2px 0 #2ee6a6; }}</style>")
    with st.container(horizontal=True, vertical_alignment="center", key="nav_bar"):
        with st.container(key="nav_home", width="content"):
            st.page_link(home, label="Machines Match", icon=":material/hub:")
        with st.container(
            horizontal=True, horizontal_alignment="center", width="stretch", key="nav_sections"
        ):
            for label, section in SECTIONS.items():
                st.page_link(home, label=label, query_params={"section": section})
        # Outside the section links, which are hidden on phones
        with st.container(key="nav_insights", width="content"):
            st.page_link(insights, label="Insights")
        with st.container(horizontal=True, gap="small", width="content"):
            with st.container(key="nav_candidates", width="content"):
                st.page_link(find_candidates, label="Find candidates", icon=":material/group:")
            with st.container(key="nav_jobs", width="content"):
                st.page_link(find_jobs, label="Find jobs", icon=":material/work:")


NOTICE_COOKIE = "mm_privacy_notice"
NOTICE_CSS = """
<style>
/* A notification card fixed to the bottom-right corner, outside the page flow */
[data-testid="stLayoutWrapper"]:has(> .st-key-privacy_notice) { display:contents; }
.st-key-privacy_notice { position:fixed; right:1.25rem; bottom:1.25rem; z-index:1000; width:min(360px, calc(100vw - 2rem));
  padding:1rem 1.1rem; border-radius:16px; background:#0f1f38; border:1px solid #2d476b;
  box-shadow:0 18px 44px rgba(0, 0, 0, .55); gap:.55rem; }
@media (max-width: 760px) { .st-key-privacy_notice { right:1rem; bottom:1rem; } }
.mm-notice { color:#aab9d2; font-size:.86rem; line-height:1.5; }
</style>
"""


def _dismiss_notice() -> None:
    st.session_state.notice_dismissed = True
    st.session_state.notice_save_cookie = True


def privacy_notice(home: st.Page) -> None:
    """Privacy and cookie notice in the bottom-right corner of every page until it is closed.

    We only use cookies the app needs (Streamlit's XSRF token and this one), so it informs rather than asks
    for consent. Closing it is remembered for a year in a first-party cookie.
    """
    if st.session_state.pop("notice_save_cookie", False):
        st.html(
            f"<script>document.cookie = '{NOTICE_COOKIE}=closed; max-age=31536000; path=/; SameSite=Lax';</script>",
            unsafe_allow_javascript=True,
        )
    if st.session_state.get("notice_dismissed") or st.context.cookies.get(NOTICE_COOKIE):
        return
    st.html(NOTICE_CSS)
    with st.container(key="privacy_notice"):
        st.markdown(":violet[:material/cookie:] **Cookies and your privacy**")
        st.html(
            "<div class='mm-notice'>We only use the cookies the site needs to work. Nothing for analytics, "
            "tracking or ads. Your CV is used only to find matches and is stored only if you opt in.</div>"
        )
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.page_link(home, label="Privacy details", query_params={"section": "privacy"})
            st.button("Got it", type="primary", on_click=_dismiss_notice, key="notice_ok")


def landing_page(find_jobs: st.Page, find_candidates: st.Page) -> None:
    st.html(LANDING_CSS)

    text_col, robot_col = st.columns([1.15, 1], vertical_alignment="center", gap="large")
    with text_col:
        st.html(
            "<div class='lp-hero'><span class='lp-eyebrow'><span class='dot'></span>Live jobs from Platsbanken</span>"
            "<h1>Matches on meaning, <span class='lp-grad'>not exact keywords.</span></h1>"
            "<p class='lp-lead'>Job seekers and employers find each other on one platform. Upload your CV to get "
            "live jobs ranked by fit, or paste a job ad to find anonymous candidates ranked by skills.</p></div>"
        )
        with st.container(horizontal=True):
            if st.button("Find jobs", type="primary", icon=":material/work:", key="hero_jobs"):
                st.switch_page(find_jobs)
            if st.button("Find candidates", icon=":material/group:", key="hero_candidates"):
                st.switch_page(find_candidates)
        st.html(
            "<div class='lp-trust'><span>Skills first, identity later</span>"
            "<span>Opt-in candidate pool</span><span>Open data from JobTech</span></div>"
        )
    robot_col.image(ROBOT, alt="Machines Match robot holding a laptop next to ranked job cards")

    st.html(
        "<div class='lp-strip'>Live jobs from <b>Platsbanken</b> via <b>JobTech</b>, "
        "Arbetsförmedlingen's open data API</div>"
    )

    _section("How it works", "Two sides, one platform", "Job seekers and employers search the same way: we compare meaning, not keywords.")
    side = st.segmented_control(
        "Show steps for",
        ["For job seekers", "For employers"],
        default="For job seekers",
        label_visibility="collapsed",
        key="lp_side",
        width="stretch",
    ) or "For job seekers"
    steps = JOB_SEEKER_STEPS if side == "For job seekers" else EMPLOYER_STEPS
    _card_grid(
        [
            f"<div class='lp-card'><div class='lp-num'>0{i}</div><h3>{title}</h3><p>{text}</p></div>"
            for i, (title, text) in enumerate(steps, 1)
        ],
        cols=4,
    )

    _section("Features", "Built to make the match make sense", "See why a job fits, and what's missing.")
    _card_grid(
        [
            f"<div class='lp-card'><span class='lp-tag {kind}'>{'LIVE' if kind == 'live' else 'COMING SOON'}</span>"
            f"<h3>{title}</h3><p>{text}</p></div>"
            for kind, title, text in FEATURES
        ],
        cols=4,
    )

    st.html(
        "<div class='lp-privacy'>"
        "<div class='lp-section' id='privacy'><div class='lp-kicker'>Privacy</div><h2>You decide who sees your CV</h2>"
        "<p>Every step that shares something about you is your choice.</p></div>"
        "<div class='lp-grid' style='--cols:4'>"
        + "".join(f"<div class='lp-card'><h3>{title}</h3><p>{text}</p></div>" for title, text in PRIVACY)
        + "</div></div>"
    )

    _section("FAQ", "Questions and answers", "")
    _, faq_col, _ = st.columns([1, 3, 1])
    with faq_col:
        for question, answer in FAQ:
            with st.expander(question):
                st.markdown(answer)

    with st.container(key="lp_final"):
        st.html(
            "<div class='lp-final'><h2>Ready to find your match?</h2>"
            "<p>Start with your CV, a job title, or a job ad.</p></div>"
        )
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button("Find jobs", type="primary", icon=":material/work:", key="final_jobs"):
                st.switch_page(find_jobs)
            if st.button("Find candidates", icon=":material/group:", key="final_candidates"):
                st.switch_page(find_candidates)

    footer()

    # A nav bar section link (?section=faq) scrolls there once the page is drawn, then the URL is cleaned up
    section = st.query_params.get("section")
    if section in SECTIONS.values():
        st.session_state.scrolls = st.session_state.get("scrolls", 0) + 1
        st.html(
            # The counter makes the HTML differ each time, so the script runs again on a repeated click
            f"<script>/* {st.session_state.scrolls} */ setTimeout(() => document.getElementById("
            f"'{section}')?.scrollIntoView({{behavior: 'smooth'}}), 150);</script>",
            unsafe_allow_javascript=True,
        )
        del st.query_params["section"]


def footer() -> None:
    st.html(FOOTER)
