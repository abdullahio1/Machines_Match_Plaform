"""Batched embeddings. Used for ads, CVs and search queries so they share one vector space."""

from __future__ import annotations

from machines.clients import openai_client
from machines.config import get_settings

EMBED_BATCH_SIZE = 64


def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        response = openai_client().embeddings.create(
            model=settings.embedding_deployment,
            input=texts[start : start + EMBED_BATCH_SIZE],
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors
