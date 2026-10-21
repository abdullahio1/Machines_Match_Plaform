from __future__ import annotations

import httpx

from machines.config import get_settings


async def resolve_region(name: str) -> str:
    """Turn a region label such as "Stockholms län" into its JobTech taxonomy concept id."""
    name = name.strip()
    async with httpx.AsyncClient(
        base_url=get_settings().taxonomy_base_url.rstrip("/"), timeout=30.0
    ) as client:
        response = await client.get(
            "/specific/concepts/region",
            params={"preferred-label": name, "limit": 10, "include-deprecated": False},
        )
    response.raise_for_status()
    concepts = response.json()

    for concept in concepts:
        if concept.get("taxonomy/preferred-label", "").casefold() == name.casefold():
            return concept["taxonomy/id"]

    possible = [concept.get("taxonomy/preferred-label") for concept in concepts]
    raise ValueError(
        f"No exact JobTech region found for {name!r}. Possible matches: {possible}"
    )
