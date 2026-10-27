"""fake_cv_pdfs renders a PDF per CV, and load_cvs stores it with the CV; nothing connects."""

import io

from pypdf import PdfReader

from machines.etl import load_cvs
from machines.etl.fake_cv_pdfs import render_pdf
from machines.models import CandidateCV, Education, Experience


def make_cv(**overrides) -> CandidateCV:
    fields = {
        "id": "abc123",
        "name": "Elsa Romero",
        "email": "elsa@example.com",
        "profile": "Data engineer who builds pipelines – and likes “clean” data ✓",
        "experience": [Experience(title="Data Engineer", company="TML", period="2019-2021", description="ETL in Azure")],
        "education": [Education(degree="B.Tech", school="NIT", period="2019")],
        "skills": ["Python", "SQL"],
        "languages": ["English"],
        "projects": ["Fraud detection"],
        "search_terms": [],
        "cover_letter_summary": None,
    }
    return CandidateCV(**(fields | overrides))


def test_render_pdf_contains_the_cv():
    text = PdfReader(io.BytesIO(render_pdf(make_cv()))).pages[0].extract_text()
    for expected in ["Elsa Romero", "elsa@example.com", "Data Engineer - TML - 2019-2021", "Python, SQL", "B.Tech"]:
        assert expected in text


def test_render_pdf_survives_missing_fields():
    cv = make_cv(name=None, email=None, profile=None, experience=[], education=[], projects=[])
    assert PdfReader(io.BytesIO(render_pdf(cv))).pages[0].extract_text().startswith("Candidate")


class FakeCosmos:
    def __init__(self, stored):
        self.stored = stored  # id -> pdf of the docs already in Cosmos
        self.patches = []

    def query_items(self, query, parameters, enable_cross_partition_query):
        ids = parameters[0]["value"]
        return [{"id": i, "pdf": pdf} for i, pdf in self.stored.items() if i in ids]

    def patch_item(self, item, partition_key, patch_operations):
        self.patches.append((item, patch_operations[0]["value"]))


def test_load_cvs_stores_a_pdf_with_every_cv(monkeypatch):
    cosmos = FakeCosmos({"old_with_pdf": "old_with_pdf.pdf", "old_without_pdf": None})
    uploads, upserted = [], []
    monkeypatch.setattr(load_cvs, "cosmos_container", lambda name: cosmos)
    monkeypatch.setattr(load_cvs, "upload_cv_pdf", lambda cv, data: uploads.append(cv.id) or f"{cv.id}.pdf")
    monkeypatch.setattr(load_cvs, "upsert_cvs", lambda cvs, source: upserted.extend(cvs))

    cvs = [make_cv(id=i) for i in ["new", "old_with_pdf", "old_without_pdf"]]
    assert load_cvs.load_cvs(cvs) == (1, 1)

    assert [(cv.id, cv.pdf) for cv in upserted] == [("new", "new.pdf")]
    assert cosmos.patches == [("old_without_pdf", "old_without_pdf.pdf")]
    assert uploads == ["new", "old_without_pdf"]
