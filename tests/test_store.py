"""upload_cv_pdf() stores the PDF under the CV's hash id, never the uploaded filename (M2-9)."""

from machines.ingestion import store
from machines.models import CandidateCV


class FakeContainer:
    def __init__(self):
        self.uploads = []

    def upload_blob(self, name, data, overwrite, content_settings):
        self.uploads.append((name, data, overwrite, content_settings.content_type))


def test_upload_cv_pdf_uses_hash_name(monkeypatch):
    container = FakeContainer()
    monkeypatch.setattr(store, "blob_container", lambda: container)
    cv = CandidateCV(id="abc123", name="Jane Doe", email=None, profile=None, experience=[],
                     education=[], skills=[], languages=[], projects=[])

    assert store.upload_cv_pdf(cv, b"%PDF") == "abc123.pdf"
    assert container.uploads == [("abc123.pdf", b"%PDF", True, "application/pdf")]
