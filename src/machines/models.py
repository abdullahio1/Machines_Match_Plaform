from datetime import datetime

from pydantic import BaseModel


class JobAd(BaseModel):
    """Source-agnostic job ad. Every ingestion client maps its payload to this."""

    id: str
    source: str
    source_id: str
    title: str
    employer: str | None = None
    description: str = ""
    municipality: str | None = None
    region: str | None = None
    region_id: str | None = None
    occupation: str | None = None
    occupation_id: str | None = None
    occupation_group_id: str | None = None
    url: str  # "Apply" link
    published_at: datetime | None = None
    deadline: datetime | None = None
    remote: bool | None = None


# --- CV JSON (Cosmos `cvs`) ---
# Stored docs also get `source` ("kaggle" or "platform") and `embedding` from store.upsert_cvs().


class Experience(BaseModel):
    title: str
    company: str | None
    period: str | None
    description: str | None


class Education(BaseModel):
    degree: str
    school: str | None
    period: str | None


class CVExtraction(BaseModel):
    """What the CV LLM returns: the structured-output schema of cv_llm.extract_cv()."""

    name: str | None
    email: str | None
    profile: str | None
    experience: list[Experience]
    education: list[Education]
    skills: list[str]
    languages: list[str]
    projects: list[str]
    search_terms: list[str]  # JobTech queries; not part of the embedding text
    cover_letter_summary: str | None


class CandidateCV(CVExtraction):
    # The Kaggle Gold rows have neither
    search_terms: list[str] = []
    cover_letter_summary: str | None = None
    # Set by code, not the LLM.
    id: str  # cv_id() of the CV text
    # "<id>.pdf" in Azure Blob Storage, only when the candidate agreed to us storing the file (M2-9).
    pdf: str | None = None
