"""PDF versions of the Gold Kaggle CVs (for M3-8), rendered from the CV JSON while load_cvs stores them.

The Kaggle profiles are fake, so storing a PDF for them needs no opt-in.
"""

from fpdf import FPDF

from machines.models import CandidateCV


def _latin1(text: str) -> str:
    # The built-in PDF fonts only cover Latin-1; replace anything else instead of failing
    return text.encode("latin-1", "replace").decode("latin-1")


def render_pdf(cv: CandidateCV) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    def heading(text: str) -> None:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, _latin1(text), new_x="LMARGIN", new_y="NEXT")

    def para(text: str, style: str = "", size: int = 10) -> None:
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, 5, _latin1(text), new_x="LMARGIN", new_y="NEXT")

    para(cv.name or "Candidate", "B", 20)
    if cv.email:
        para(cv.email)
    if cv.profile:
        heading("Profile")
        para(cv.profile)
    if cv.experience:
        heading("Experience")
        for job in cv.experience:
            para(" - ".join(p for p in (job.title, job.company, job.period) if p), "B")
            if job.description:
                para(job.description)
            pdf.ln(2)
    if cv.education:
        heading("Education")
        for edu in cv.education:
            para(" - ".join(p for p in (edu.degree, edu.school, edu.period) if p))
    for title, items in [("Skills", cv.skills), ("Languages", cv.languages)]:
        if items:
            heading(title)
            para(", ".join(items))
    if cv.projects:
        heading("Projects")
        for project in cv.projects:
            para(f"- {project}")
    return bytes(pdf.output())
