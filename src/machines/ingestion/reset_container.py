"""Drop and recreate the Cosmos `ads` or `cvs` container (deletes every stored item!).

Recreating (instead of deleting items) lets us set things that can't be changed later:
a vector index on /embedding, and for ads TTL support so they expire at their deadline.

    PYTHONPATH=src python -m machines.ingestion.reset_container ads
    PYTHONPATH=src python -m machines.ingestion.reset_container cvs
"""

import argparse

from azure.cosmos import CosmosClient, PartitionKey
from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError

from machines.config import get_settings


def reset_container(kind: str) -> None:
    settings = get_settings()
    settings.require("cosmos_endpoint", "cosmos_key")
    client = CosmosClient(
        settings.cosmos_endpoint, credential=settings.cosmos_key.get_secret_value()
    )
    database = client.create_database_if_not_exists(settings.cosmos_database)

    if kind == "ads":
        common = {
            "id": settings.cosmos_ads_container,
            "partition_key": PartitionKey(path="/region_id"),
            "default_ttl": -1,  # TTL on, but only items with their own `ttl` expire
        }
    else:
        # CVs never expire; they stay until the candidate is removed from the pool.
        common = {
            "id": settings.cosmos_cvs_container,
            "partition_key": PartitionKey(path="/id"),
        }

    try:
        database.delete_container(common["id"])
        print(f"Deleted container {common['id']!r}")
    except CosmosResourceNotFoundError:
        pass

    vector_policy = {
        "vectorEmbeddings": [
            {
                "path": "/embedding",
                "dataType": "float32",
                "distanceFunction": "cosine",
                "dimensions": settings.embedding_dimensions,
            }
        ]
    }
    indexing_policy = {
        "indexingMode": "consistent",
        "includedPaths": [{"path": "/*"}],
        "excludedPaths": [{"path": '/"_etag"/?'}, {"path": "/embedding/*"}],
        "vectorIndexes": [{"path": "/embedding", "type": "quantizedFlat"}],
    }

    try:
        database.create_container(
            **common,
            vector_embedding_policy=vector_policy,
            indexing_policy=indexing_policy,
        )
        print(f"Created container {common['id']!r} with vector index")
    except CosmosHttpResponseError as err:
        # Accounts without the vector search capability reject the policy;
        # VectorDistance still works there, just as a full scan.
        print(f"Vector index not supported ({err.message.splitlines()[0]}); creating plain container")
        database.create_container(**common)


def main() -> None:
    parser = argparse.ArgumentParser(description="Drop and recreate a Cosmos container")
    parser.add_argument("kind", choices=["ads", "cvs"], help="Which container to recreate")
    args = parser.parse_args()
    reset_container(args.kind)


if __name__ == "__main__":
    main()
