"""Job Seeker lens: CV -> search term -> JobTech ads -> Cosmos -> vector search -> top matches.

Run from the repo root (so .env.local is found):

    PYTHONPATH=src python -m machines.matching.jobs cv.pdf --region "Stockholms län"
"""

import argparse
import asyncio
from dataclasses import dataclass

from machines import llm
from machines.config import get_settings
from machines.cv_reader import read_cv
from machines.ingestion.jobsearch import search_jobs
from machines.ingestion.store import upsert_ads
from machines.matching.ranking import filter_by_score, get_match_level, search_top_jobs
from machines.matching.vector_search import vector_search


def retrieve_jobs(
    candidate_profile, region=None, remote_only=False, min_score=0.0, top_k=5
):
    # Get real matching jobs from Cosmos DB
    jobs = vector_search(
        candidate_profile,
        top_k=max(top_k, 20),
        region=region,
        remote_only=remote_only,
    )

    # Remove jobs below the score threshold (region and remote are filtered in Cosmos)
    scored_jobs = filter_by_score(jobs, min_score=min_score)

    # Rank jobs and return Top-K
    top_jobs = search_top_jobs(scored_jobs, top_k=top_k)

    # Add readable match level
    for job in top_jobs:
        job["match_level"] = get_match_level(job["score"])

    return top_jobs


@dataclass
class MatchResult:
    search_term: str
    fetched: int
    stored: int
    jobs: list[dict]


def match_cv(
    cv_text: str,
    region: str | None = None,
    remote_only: bool = False,
    top_k: int = 5,
    min_score: float | None = None,
) -> MatchResult:
    search_term = llm.get_search_term(cv_text)

    ads = asyncio.run(
        search_jobs(search_term, region=region, remote=True if remote_only else None)
    )
    stored = upsert_ads(ads)

    jobs = retrieve_jobs(
        cv_text,
        region=region,
        remote_only=remote_only,
        min_score=get_settings().min_similarity if min_score is None else min_score,
        top_k=top_k,
    )
    return MatchResult(search_term, len(ads), stored, jobs)


def run(
    cv_path: str,
    region: str | None = None,
    remote_only: bool = False,
    top_k: int = 5,
) -> list[dict]:
    result = match_cv(read_cv(cv_path), region, remote_only, top_k)
    print(f"[LLM] search term: {result.search_term!r}")
    print(f"[JobTech] fetched {result.fetched} ads")
    print(f"[Cosmos] embedded and stored {result.stored} new ads")
    return result.jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Match a CV against job ads")
    parser.add_argument("cv", nargs="?", default="src/machines/cv.pdf")
    parser.add_argument("--region", help='Exact taxonomy label, e.g. "Stockholms län"')
    parser.add_argument("--remote", action="store_true", help="Only remote jobs")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    jobs = run(args.cv, region=args.region, remote_only=args.remote, top_k=args.top_k)

    if not jobs:
        print("No matching jobs found.")
    for i, job in enumerate(jobs, 1):
        print(f"\n{i}. {job['title']} — {job.get('employer') or 'okänd arbetsgivare'}")
        print(f"   {job.get('municipality')}, {job.get('region')}")
        print(f"   {job['match_level']} (score {job['score']:.3f})")
        print(f"   {job['url']}")


if __name__ == "__main__":
    main()
