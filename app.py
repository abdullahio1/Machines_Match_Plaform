"""Streamlit UI for Machines Match: landing page plus the chat-style Find jobs and Find candidates pages.

Run from the repo root: streamlit run app.py
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from landing import landing_page, nav_bar  # noqa: E402
from search import find_candidates_page, find_jobs_page  # noqa: E402
from ats_tab import render_ats_tab
APP_CSS = """
<style>
:root { color-scheme: dark; }
.stApp {
  background: radial-gradient(ellipse at 5% 0%, rgba(57, 91, 173, .18), transparent 34%),
              radial-gradient(ellipse at 95% 0%, rgba(112, 59, 197, .16), transparent 32%),
              linear-gradient(145deg, #071326 0%, #08142a 56%, #0a1023 100%);
  color: #eef3ff;
}
.block-container { max-width: 1280px; padding-top: 0; padding-bottom: 3rem; }
h1 { font-size: clamp(2rem, 3vw, 2.8rem) !important; font-weight: 800 !important; letter-spacing: -.03em; }
h2 { font-size: 1.55rem !important; font-weight: 780 !important; letter-spacing: -.025em; }
[data-testid="stCaptionContainer"] { color: #aab9d2 !important; }
.stButton > button, .stLinkButton > a, [data-testid="stPopover"] > button {
  border-radius: 10px; border: 1px solid #244c80; color: #edf4ff; background: #10284b; font-weight: 650;
  transition: border-color .15s ease, transform .15s ease;
}
.stButton > button:hover, .stLinkButton > a:hover, [data-testid="stPopover"] > button:hover {
  border-color: #5aa8ff; color: white; transform: translateY(-1px);
}
.stButton > button[kind="primary"], .stLinkButton > a[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
  border: 0; background: linear-gradient(135deg, #4b4bff, #8738ed 50%, #d82cb2); color: white;
  box-shadow: 0 7px 20px rgba(92, 70, 255, .2);
}
[data-testid="stPopoverBody"], [data-testid="stDialog"] > div > div {
  background: #0d1a31; border: 1px solid #2a4367; border-radius: 16px;
}
[data-testid="stAlert"] { border-radius: 12px; }
@media (max-width: 900px) { .block-container { padding-left: 1rem; padding-right: 1rem; } }
</style>
"""

st.set_page_config(page_title="Machines Match", page_icon=":material/hub:", layout="wide")
st.html(APP_CSS)  # style-only st.html takes no layout slot, so the nav bar starts at the top
'''
jobs_page = st.Page(find_jobs_page, title="Find jobs", icon=":material/work:", url_path="find-jobs")
candidates_page = st.Page(
    find_candidates_page, title="Find candidates", icon=":material/group:", url_path="find-candidates"
)
insights_page = st.Page(
    render_ats_tab, title="Insights", icon=":material/insights:", url_path="insights"
)
home_page = st.Page(
    lambda: landing_page(jobs_page, candidates_page), title="Home", url_path="home", default=True
)
page = st.navigation([home_page, jobs_page, candidates_page], position="hidden")
nav_bar(home_page, jobs_page, candidates_page, page)
page.run()
'''
jobs_page = st.Page(find_jobs_page, title="Find jobs", icon=":material/work:", url_path="find-jobs")
candidates_page = st.Page(
    find_candidates_page, title="Find candidates", icon=":material/group:", url_path="find-candidates"
)
insights_page = st.Page(
    render_ats_tab, title="Insights", icon=":material/insights:", url_path="insights"
)
home_page = st.Page(
    lambda: landing_page(jobs_page, candidates_page), title="Home", url_path="home", default=True
)
page = st.navigation([home_page, jobs_page, candidates_page, insights_page], position="hidden")
nav_bar(home_page, jobs_page, candidates_page, insights_page, page)
page.run()