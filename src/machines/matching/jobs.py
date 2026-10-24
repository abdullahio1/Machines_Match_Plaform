"""Job Seeker lens: CV -> CV JSON with search terms -> JobTech ads -> Cosmos -> vector search -> top matches.

Run from the repo root (so .env.local is found):

    PYTHONPATH=src python -m machines.matching.jobs data/cv.pdf --region "Stockholms län"
"""

import argparse
import asyncio
from dataclasses import dataclass

from machines.config import get_settings
from machines.cv_llm import embedding_text, extract_cv
from machines.cv_reader import read_cv
from machines.ingestion.jobsearch import search_jobs
from machines.ingestion.store import upsert_ads
from machines.matching.ranking import filter_by_score, get_match_level, search_top_jobs
from machines.matching.skill_gap import compare_skills
from machines.matching.vector_search_ads import vector_search_ads
from machines.models import JobAd


def retrieve_jobs(
    candidate_profile, region=None, remote_only=False, min_score=0.0, top_k=5
):
    # Get real matching jobs from Cosmos DB
    jobs = vector_search_ads(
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
    search_terms: list[str]
    fetched: int
    stored: int
    jobs: list[dict]


async def _search_all(
    search_terms: list[str], region: str | None, remote: bool | None
) -> list[JobAd]:
    results = await asyncio.gather(
        *(search_jobs(term, region=region, remote=remote) for term in search_terms)
    )
    # The same ad can come back for several terms
    return list({ad.id: ad for ads in results for ad in ads}.values())


def match_cv(
    profile_text: str,
    search_terms: list[str],
    region: str | None = None,
    remote_only: bool = False,
    top_k: int = 5,
    min_score: float | None = None,
) -> MatchResult:
    """profile_text is what we embed: embedding_text() of a CV, or the search term itself (M2-1).

    search_terms are the JobTech queries.
    """
    if not search_terms:
        raise ValueError("at least one search term is needed")

    ads = asyncio.run(
        _search_all(search_terms, region, remote=True if remote_only else None)
    )
    stored = upsert_ads(ads)

    jobs = retrieve_jobs(
        profile_text,
        region=region,
        remote_only=remote_only,
        min_score=get_settings().min_similarity if min_score is None else min_score,
        top_k=top_k,
    )
    return MatchResult(search_terms, len(ads), stored, jobs)


def run(
    cv_path: str,
    letter_path: str | None = None,
    region: str | None = None,
    remote_only: bool = False,
    top_k: int = 5,
) -> list[dict]:
    cv = extract_cv(read_cv(cv_path), read_cv(letter_path) if letter_path else None)
    # Only the matching-relevant fields go to Azure, never name or email
    result = match_cv(embedding_text(cv), cv.search_terms, region, remote_only, top_k)
    compare_skills(cv.skills, result.jobs)
    print(f"[LLM] search terms: {result.search_terms!r}")
    print(f"[JobTech] fetched {result.fetched} ads")
    print(f"[Cosmos] embedded and stored {result.stored} new ads")
    return result.jobs


def main() -> None:
    parser = argparse.ArgumentParser(description="Match a CV against job ads")
    parser.add_argument("cv", nargs="?", default="data/cv.pdf")
    parser.add_argument("--letter", help="Cover letter PDF (M2-3)")
    parser.add_argument("--region", help='Exact taxonomy label, e.g. "Stockholms län"')
    parser.add_argument("--remote", action="store_true", help="Only remote jobs")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    jobs = run(
        args.cv, args.letter, region=args.region, remote_only=args.remote, top_k=args.top_k
    )

    if not jobs:
        print("No matching jobs found.")
    for i, job in enumerate(jobs, 1):
        print(f"\n{i}. {job['title']} — {job.get('employer') or 'okänd arbetsgivare'}")
        print(f"   {job.get('municipality')}, {job.get('region')}")
        print(f"   {job['match_level']} (score {job['score']:.3f})")
        if "matched" in job:
            print(f"   ✅ {', '.join(job['matched']) or '–'}")
            print(f"   ❌ {', '.join(job['missing']) or '–'}")
        print(f"   {job['url']}")


if __name__ == "__main__":
    main()
