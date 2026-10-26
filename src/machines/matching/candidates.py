"""Employer lens: job ad / requirements text -> embedding -> vector search over Cosmos `cvs`, fused with
literal keyword hits (M3-9) -> top 50 -> AI agent (candidate_agent) scores and re-ranks them.

Run from the repo root (so .env.local is found):

    PYTHONPATH=src python -m machines.matching.candidates "Python SQL Azure data engineer"
"""

import argparse

from machines.ingestion.store import MAX_EMBED_CHARS
from machines.matching.candidate_agent import assess_candidates
from machines.matching.keywords import extract_keywords, keyword_hits
from machines.matching.ranking import filter_by_score, get_match_level, hybrid_rank
from machines.matching.vector_search_cvs import vector_search_cvs

# Every CV in the pool gets a vector score, so a keyword find outside the vector top 50 still competes
POOL_SIZE = 1000


def score_pool(query_text: str, keywords: list[str], min_score: float = 0.0) -> list[dict]:
    """Every CV with its vector `score` and `keyword_hits`, in vector order, anonymised (no name, email or pdf)."""
    if not query_text.strip():
        raise ValueError("a job ad or search term is needed")

    # Ads and requirement texts hold no candidate data, so they go straight to Azure
    pool = filter_by_score(vector_search_cvs(query_text[:MAX_EMBED_CHARS], top_k=POOL_SIZE), min_score=min_score)
    for cv in pool:
        cv["keyword_hits"] = keyword_hits(cv, keywords)
    return pool


def match_candidates(
    query_text: str, keywords: list[str] | None = None, top_k: int = 50, min_score: float = 0.0
) -> list[dict]:
    """Best-matching CVs for an ad or search term by vector score and keyword hits together."""
    ranked = hybrid_rank(score_pool(query_text, keywords or [], min_score))[:top_k]
    for candidate in ranked:
        candidate["match_level"] = get_match_level(candidate["score"])
    return ranked


def filter_candidates(
    candidates: list[dict], category: str | None = None, min_fit: int = 0
) -> list[tuple[int, dict]]:
    """Category and minimum AI fit filters (M3-5). Keeps each candidate's rank so labels stay stable."""
    return [
        (rank, cv)
        for rank, cv in enumerate(candidates)
        if (category is None or cv.get("category") == category)
        and (cv.get("ai_score") or 0) >= min_fit
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Find candidates for a job ad or search term")
    parser.add_argument("query", help="Job ad text or search term")
    parser.add_argument("--keywords", help="Comma-separated keywords; by default the chat model picks them")
    parser.add_argument("--top-k", type=int, default=50)
    args = parser.parse_args()

    keywords = (
        [k.strip() for k in args.keywords.split(",") if k.strip()]
        if args.keywords is not None
        else extract_keywords(args.query)
    )
    print(f"Keywords: {', '.join(keywords) or '-'}")
    candidates = assess_candidates(args.query, match_candidates(args.query, keywords, top_k=args.top_k))
    if not candidates:
        print("No matching candidates found.")
    for i, candidate in enumerate(candidates, 1):
        titles = ", ".join(job["title"] for job in candidate.get("experience") or [])
        print(f"\n{i}. Candidate {i} ({candidate.get('category')}, {candidate.get('source')})")
        print(
            f"   AI fit {candidate['ai_score']}/100 · similarity {candidate['score']:.3f} · "
            f"keywords {len(candidate['keyword_hits'])}/{len(keywords)}"
        )
        print(f"   {candidate.get('ai_summary', '-')}")
        print(f"   Roles: {titles or '-'}")
        print(f"   Keywords found: {', '.join(candidate['keyword_hits']) or '-'}")
        print(f"   Meets: {', '.join(candidate.get('matched') or []) or '-'}")
        print(f"   Missing: {', '.join(candidate.get('missing') or []) or '-'}")


if __name__ == "__main__":
    main()
