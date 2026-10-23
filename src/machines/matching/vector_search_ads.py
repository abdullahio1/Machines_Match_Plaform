"""Job Seeker lens: vector search over the `ads` container. The CV search is in vector_search_cvs.py."""

from machines.clients import cosmos_container
from machines.config import get_settings
from machines.embeddings import embed_texts


def vector_search_ads(
    query_text: str, top_k: int = 20, region: str | None = None, remote_only: bool = False
) -> list[dict]:
    query_embedding = embed_texts([query_text])[0]

    parameters = [{"name": "@embedding", "value": query_embedding}]

    # Filter inside Cosmos so TOP k is taken among matching ads only
    conditions = []
    if region:
        conditions.append("CONTAINS(c.region, @region, true)")
        parameters.append({"name": "@region", "value": region})
    if remote_only:
        conditions.append("c.remote = true")
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    query = f"""
    SELECT TOP {top_k}
        c.id,
        c.title,
        c.employer,
        c.description,
        c.municipality,
        c.region,
        c.occupation,
        c.remote,
        c.url,
        VectorDistance(
            c.embedding,
            @embedding
        ) AS score
    FROM c
    {where}
    ORDER BY VectorDistance(
        c.embedding,
        @embedding
    )
    """

    results = list(
        cosmos_container(get_settings().cosmos_ads_container).query_items(
            query=query, parameters=parameters, enable_cross_partition_query=True
        )
    )

    return results
