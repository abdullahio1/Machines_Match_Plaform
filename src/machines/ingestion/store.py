"""Embed job ads and CVs and upsert them into Cosmos (`ads` and `cvs`); original CV PDFs go to Blob Storage."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from azure.cosmos import ContainerProxy
from azure.storage.blob import BlobSasPermissions, ContentSettings, generate_blob_sas

from machines.clients import blob_container, cosmos_container
from machines.config import get_settings
from machines.cv_llm import embedding_text
from machines.embeddings import embed_texts
from machines.models import CandidateCV, JobAd

MAX_EMBED_CHARS = 6000  # keeps us well under the 8191-token limit of text-embedding-3
DEFAULT_TTL_SECONDS = 14 * 24 * 3600  # ads without a deadline
MIN_TTL_SECONDS = 24 * 3600
CV_LINK_MINUTES = 15  # lifetime of the read-only link an employer gets to an original CV (M3-8)


def _ads_container() -> ContainerProxy:
    return cosmos_container(get_settings().cosmos_ads_container)


def ad_to_text(ad: JobAd) -> str:
    """The text we embed for an ad: matching-relevant fields only, title and occupation first so they always fit.

    Employer and place are left out; location is a filter, not part of the match (M2-8).
    """
    parts = [ad.title, ad.occupation, ad.description]
    return "\n".join(p for p in parts if p)[:MAX_EMBED_CHARS]


def _ttl_seconds(ad: JobAd) -> int:
    """Expire ads at their application deadline (only applies if TTL is enabled on the container)."""
    if ad.deadline is None:
        return DEFAULT_TTL_SECONDS
    deadline = ad.deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    remaining = int((deadline - datetime.now(timezone.utc)).total_seconds())
    return max(remaining, MIN_TTL_SECONDS)


def _existing_ids(ids: list[str]) -> set[str]:
    query = "SELECT VALUE c.id FROM c WHERE ARRAY_CONTAINS(@ids, c.id)"
    return set(
        _ads_container().query_items(
            query=query,
            parameters=[{"name": "@ids", "value": ids}],
            enable_cross_partition_query=True,
        )
    )


def upsert_ads(ads: list[JobAd]) -> int:
    """Embed and store ads. Returns how many were written.

    Ads already in Cosmos are skipped so we don't pay to re-embed them.
    """
    # The same ad can appear on several result pages; keep one copy.
    unique = list({ad.id: ad for ad in ads}.values())
    if unique:
        existing = _existing_ids([ad.id for ad in unique])
        unique = [ad for ad in unique if ad.id not in existing]
    if not unique:
        return 0

    vectors = embed_texts([ad_to_text(ad) for ad in unique])

    container = _ads_container()
    for ad, vector in zip(unique, vectors, strict=True):
        doc = ad.model_dump(mode="json")
        doc["embedding"] = vector
        doc["ttl"] = _ttl_seconds(ad)
        container.upsert_item(doc)

    return len(unique)


def upsert_cvs(cvs: list[CandidateCV], source: str) -> None:
    """Embed and store CVs, Kaggle (source="kaggle") and uploaded on the platform (source="platform") alike.

    The id is a hash of the CV text, so storing the same CV again overwrites it.
    """
    vectors = embed_texts([embedding_text(cv) for cv in cvs])
    container = cosmos_container(get_settings().cosmos_cvs_container)
    for cv, vector in zip(cvs, vectors, strict=True):
        # Name and email are stored with the CV but never part of the embedded text.
        container.upsert_item(cv.model_dump() | {"source": source, "embedding": vector})


def upload_cv_pdf(cv: CandidateCV, data: bytes) -> str:
    """Store the original CV PDF as `<id>.pdf`, never under the uploaded filename. Returns the blob name."""
    name = f"{cv.id}.pdf"
    blob_container().upload_blob(
        name, data, overwrite=True, content_settings=ContentSettings(content_type="application/pdf")
    )
    return name


def cv_pdf_url(name: str) -> str:
    """Short-lived, read-only SAS link to a stored CV PDF, for an employer who accepted the candidate (M3-8)."""
    container = blob_container()
    sas = generate_blob_sas(
        container.account_name,
        container.container_name,
        name,
        account_key=container.credential.account_key,
        permission=BlobSasPermissions(read=True),
        expiry=datetime.now(timezone.utc) + timedelta(minutes=CV_LINK_MINUTES),
    )
    return f"{container.get_blob_client(name).url}?{sas}"
