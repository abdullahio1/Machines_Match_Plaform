"""One-off load of the Gold Kaggle CVs (M1-4): Databricks → embed embedding_text() → Cosmos `cvs`,
plus a PDF of every CV in Blob Storage as `<id>.pdf`, named in the doc's `pdf` field (M3-8).

Re-runs are safe: CVs already in Cosmos are not embedded again, they only get a PDF if they lack one.

    PYTHONPATH=src python -m machines.etl.load_cvs [--limit N]
"""

import argparse

from databricks import sql

from machines.clients import cosmos_container
from machines.config import get_settings
from machines.etl.fake_cv_pdfs import render_pdf
from machines.ingestion.store import upload_cv_pdf, upsert_cvs
from machines.models import CandidateCV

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


def load_cvs(cvs: list[CandidateCV]) -> tuple[int, int]:
    """Store new CVs with their PDF, and add a PDF to stored CVs without one.

    Returns (new CVs written, stored CVs that got a PDF).
    """
    container = cosmos_container(get_settings().cosmos_cvs_container)
    stored_pdf = {
        doc["id"]: doc.get("pdf")
        for doc in container.query_items(
            query="SELECT c.id, c.pdf FROM c WHERE ARRAY_CONTAINS(@ids, c.id)",
            parameters=[{"name": "@ids", "value": [cv.id for cv in cvs]}],
            enable_cross_partition_query=True,
        )
    }
    new = [cv for cv in cvs if cv.id not in stored_pdf]
    # Upload first, so a doc never names a PDF that isn't in Blob Storage
    for cv in new:
        cv.pdf = upload_cv_pdf(cv, render_pdf(cv))
    if new:
        upsert_cvs(new, source="kaggle")

    missing_pdf = [cv for cv in cvs if cv.id in stored_pdf and not stored_pdf[cv.id]]
    for cv in missing_pdf:
        name = upload_cv_pdf(cv, render_pdf(cv))
        # The cvs container is partitioned by /id
        container.patch_item(
            cv.id, partition_key=cv.id, patch_operations=[{"op": "set", "path": "/pdf", "value": name}]
        )
    return len(new), len(missing_pdf)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the Gold Kaggle CVs into Cosmos cvs")
    parser.add_argument("--limit", type=int, help="Only load the first N Gold rows (for a test run)")
    args = parser.parse_args()

    cvs = read_gold(args.limit)
    written, pdfs_added = load_cvs(cvs)
    print(
        f"Read {len(cvs)} CVs from Gold, wrote {written} new with a PDF to "
        f"{get_settings().cosmos_cvs_container!r}, added a PDF to {pdfs_added} stored CVs"
    )


if __name__ == "__main__":
    main()
