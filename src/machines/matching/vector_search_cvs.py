"""Employer lens: vector search over the `cvs` container. The ads search is in vector_search_ads.py."""

from machines.clients import cosmos_container
from machines.config import get_settings
from machines.embeddings import embed_texts


def vector_search_cvs(query_text: str, top_k: int = 50) -> list[dict]:
    query_embedding = embed_texts([query_text])[0]

    # Name, email and pdf are never selected, so they can't reach the employer before M3-8.
    query = f"""
    SELECT TOP {top_k}
        c.id,
        c.source,
        c.profile,
        c.experience,
        c.education,
        c.skills,
        c.languages,
        c.projects,
        VectorDistance(c.embedding, @embedding) AS score
    FROM c
    ORDER BY VectorDistance(c.embedding, @embedding)
    """

    return list(
        cosmos_container(get_settings().cosmos_cvs_container).query_items(
            query=query,
            parameters=[{"name": "@embedding", "value": query_embedding}],
            enable_cross_partition_query=True,
        )
    )
