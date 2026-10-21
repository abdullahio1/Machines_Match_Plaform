from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from machines.config import get_settings
from machines.ingestion.taxonomy import resolve_region
from machines.models import JobAd


async def search_jobs(
    query: str,
    *,
    region: str | None = None,
    remote: bool | None = None,
) -> list[JobAd]:
    if not query.strip():
        raise ValueError("query must not be empty")

    settings = get_settings()
    limit = settings.max_ads_per_query  # JobSearch hard limit per page is 100

    params: list[tuple[str, str | int]] = [("q", query), ("limit", limit)]
    if region:
        params.append(("region", await resolve_region(region)))
    # The API detects remote work from the ad text; hits carry no reliable flag.
    if remote is not None:
        params.append(("remote", str(remote).lower()))

    jobs: list[JobAd] = []

    async with httpx.AsyncClient(
        base_url=settings.jobsearch_base_url.rstrip("/"),
        timeout=30.0,
    ) as client:
        for page in range(settings.max_pages_per_query):
            response = await client.get(
                "/search",
                params=[*params, ("offset", page * limit)],
            )

            response.raise_for_status()

            hits = response.json().get("hits", [])

            if not hits:
                break

            jobs.extend(_to_job_ad(hit, remote=remote) for hit in hits)

            if len(hits) < limit:
                break

    return jobs


def _to_job_ad(
    data: dict[str, Any],
    remote: bool | None = None,
) -> JobAd:

    workplace = data.get("workplace_address") or {}

    employer = data.get("employer") or {}

    occupation = data.get("occupation") or {}

    occupation_group = data.get("occupation_group") or {}

    workplace_model = (
        (data.get("workplace_model") or {}).get("label") or ""
    ).casefold()

    if remote is None and workplace_model:
        remote = "distans" in workplace_model or "remote" in workplace_model

    source_id = str(data.get("id") or data.get("external_id"))

    return JobAd(
        id=f"jobtech:{source_id}",
        source="jobtech",
        source_id=source_id,
        title=(data.get("headline") or data.get("title") or ""),
        employer=employer.get("name"),
        description=(
            data.get("description", {}).get(
                "text",
                "",
            )
            if isinstance(
                data.get("description"),
                dict,
            )
            else (data.get("description", "") or "")
        ),
        municipality=workplace.get("municipality"),
        region=workplace.get("region"),
        region_id=(
            workplace.get("regionconceptid") or workplace.get("region_code")
        ),
        occupation=occupation.get("label"),
        occupation_id=occupation.get("concept_id"),
        occupation_group_id=(occupation_group.get("concept_id")),
            url=(
            data.get("webpage_url")
            or data.get(
                "application_details",
                {},
            ).get("url")
            or ""
        ),
        published_at=_parse_datetime(data.get("publication_date")),
        deadline=_parse_datetime(data.get("application_deadline")),
        remote=remote,
    )


def _parse_datetime(
    value: Any,
) -> datetime | None:
    if not value:
        return None

    if isinstance(value, datetime):
        return value

    try:
        return datetime.fromisoformat(
            str(value).replace(
                "Z",
                "+00:00",
            )
        )
    except ValueError:
        return None
