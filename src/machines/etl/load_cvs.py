"""One-off load of the Gold Kaggle CVs (M1-4): Databricks → embed embedding_text() → Cosmos `cvs`.

Re-runs are safe: CVs already in Cosmos are skipped, so only new Gold rows are embedded.

    PYTHONPATH=src python -m machines.etl.load_cvs [--limit N]
"""

import argparse

from databricks import sql

from machines.clients import cosmos_container
from machines.config import get_settings
from machines.embeddings import embed_texts
from machines.local_llm import CandidateCV, embedding_text

CV_FIELDS = "id, name, email, pdf, profile, experience, education, skills, languages, projects"


def read_gold(limit: int | None = None) -> list[CandidateCV]:
    settings = get_settings()
    settings.require("dbck_server_hostname", "dbck_http_path", "dbck_access_token")
    # to_json turns arrays of structs into plain JSON; keep nulls so every CV field is present.
    query = (
        f"SELECT to_json(struct({CV_FIELDS}), map('ignoreNullFields', 'false')) "
        f"FROM {settings.dbck_gold_table} ORDER BY id"
    )
    if limit:
        query += f" LIMIT {int(limit)}"
    with sql.connect(
        server_hostname=settings.dbck_server_hostname,
        http_path=settings.dbck_http_path,
        access_token=settings.dbck_access_token.get_secret_value(),
    ) as connection, connection.cursor() as cursor:
        cursor.execute(query)
        return [CandidateCV.model_validate_json(row[0]) for row in cursor.fetchall()]


def load_cvs(cvs: list[CandidateCV]) -> int:
    """Embed and store CVs that aren't in Cosmos yet. Returns how many were written."""
    container = cosmos_container(get_settings().cosmos_cvs_container)
    existing = set(
        container.query_items(
            query="SELECT VALUE c.id FROM c WHERE ARRAY_CONTAINS(@ids, c.id)",
            parameters=[{"name": "@ids", "value": [cv.id for cv in cvs]}],
            enable_cross_partition_query=True,
        )
    )
    new = [cv for cv in cvs if cv.id not in existing]
    if not new:
        return 0

    # Name and email are stored with the CV but never part of the embedded text.
    vectors = embed_texts([embedding_text(cv) for cv in new])
    for cv, vector in zip(new, vectors, strict=True):
        container.upsert_item(cv.model_dump() | {"source": "kaggle", "embedding": vector})
    return len(new)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the Gold Kaggle CVs into Cosmos cvs")
    parser.add_argument("--limit", type=int, help="Only load the first N Gold rows (for a test run)")
    args = parser.parse_args()

    cvs = read_gold(args.limit)
    written = load_cvs(cvs)
    print(f"Read {len(cvs)} CVs from Gold, wrote {written} new to {get_settings().cosmos_cvs_container!r}")


if __name__ == "__main__":
    main()
