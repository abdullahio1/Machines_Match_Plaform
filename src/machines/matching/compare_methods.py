"""M3-10: which candidates do keyword (ATS) matching, vector search, the AI agent and the hybrid ranking find?

For each sampled JobTech ad from Cosmos `ads`, the chat model picks the keywords (as in the app, but nobody
edits them), every CV in `cvs` gets its vector score and keyword hits, and keyword, vector and hybrid each
take their top N. The AI agent then scores the union of those three lists, and its top N comes from that
union, so the AI judges every candidate any method found. The AI fit is a judgement, not ground truth:
compare the methods with it, but check the disagreements by hand before concluding which one is right.

Run from the repo root (so .env.local is found):

    PYTHONPATH=src python -m machines.matching.compare_methods --ads 20 --top 10
"""

import argparse
import random
from statistics import mean

from machines.clients import cosmos_container
from machines.config import get_settings
from machines.matching.candidate_agent import assess_candidates
from machines.matching.candidates import score_pool
from machines.matching.keywords import extract_keywords
from machines.matching.ranking import hybrid_rank

METHODS = ["keyword", "vector", "hybrid", "ai"]
PAIRS = [("keyword", "vector"), ("keyword", "ai"), ("vector", "ai"), ("hybrid", "ai")]
MAX_SAMPLE_FROM = 500  # ads fetched to sample from


def sample_ads(n: int, seed: int) -> list[dict]:
    ads = list(
        cosmos_container(get_settings().cosmos_ads_container).query_items(
            query=f"SELECT TOP {MAX_SAMPLE_FROM} c.id, c.title, c.description FROM c",
            enable_cross_partition_query=True,
        )
    )
    return random.Random(seed).sample(ads, min(n, len(ads)))


def top_lists(pool: list[dict], top: int) -> dict[str, list[dict]]:
    """Keyword, vector and hybrid top N of a scored pool (in vector order). Keyword only counts CVs with a hit."""
    with_hits = [cv for cv in pool if cv["keyword_hits"]]
    return {
        # Stable sort: equal hit counts keep the vector order, like an ATS sorted by date would keep its own
        "keyword": sorted(with_hits, key=lambda cv: len(cv["keyword_hits"]), reverse=True)[:top],
        "vector": pool[:top],
        "hybrid": hybrid_rank(list(pool))[:top],
    }


def compare_ad(ad: dict, top: int) -> dict:
    ad_text = f"{ad.get('title') or ''}\n{ad.get('description') or ''}"
    keywords = extract_keywords(ad_text)
    tops = top_lists(score_pool(ad_text, keywords), top)
    union = list({cv["id"]: cv for cv in tops["keyword"] + tops["vector"] + tops["hybrid"]}.values())
    tops["ai"] = [cv for cv in assess_candidates(ad_text, union) if cv["ai_score"] is not None][:top]

    ids = {method: {cv["id"] for cv in tops[method]} for method in METHODS}
    return {
        "title": ad.get("title") or ad["id"],
        "keywords": len(keywords),
        "found": {method: len(ids[method]) for method in METHODS},
        "overlap": {pair: len(ids[pair[0]] & ids[pair[1]]) for pair in PAIRS},
        # Mean AI fit of each method's top N: how good the AI judges each method's picks
        "ai_fit": {method: _mean_fit(tops[method]) for method in METHODS},
    }


def _mean_fit(cvs: list[dict]) -> float | None:
    scores = [cv["ai_score"] for cv in cvs if cv.get("ai_score") is not None]
    return mean(scores) if scores else None


def _fit(value: float | None) -> str:
    return "-" if value is None else f"{value:.0f}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare keyword, vector, AI and hybrid candidate ranking")
    parser.add_argument("--ads", type=int, default=20, help="How many JobTech ads to sample")
    parser.add_argument("--top", type=int, default=10, help="Top N candidates per method")
    parser.add_argument("--seed", type=int, default=0, help="Seed for the ad sample, so runs are repeatable")
    args = parser.parse_args()

    rows = []
    for ad in sample_ads(args.ads, args.seed):
        row = compare_ad(ad, args.top)
        rows.append(row)
        print(
            f"{row['title'][:40]:40}  kw {row['keywords']:2}  "
            + "  ".join(f"{m} {row['found'][m]:2}" for m in METHODS)
            + "  |  "
            + "  ".join(f"{a}∩{b} {row['overlap'][(a, b)]:2}" for a, b in PAIRS)
            + "  |  AI fit "
            + " ".join(f"{m} {_fit(row['ai_fit'][m])}" for m in METHODS)
        )
    if not rows:
        print("No ads in Cosmos to sample.")
        return

    print(f"\nAverages over {len(rows)} ads, top {args.top} per method:")
    for method in METHODS:
        fits = [r["ai_fit"][method] for r in rows if r["ai_fit"][method] is not None]
        print(
            f"  {method:8} found {mean(r['found'][method] for r in rows):5.1f}"
            f"   mean AI fit of its picks {_fit(mean(fits) if fits else None)}"
        )
    for a, b in PAIRS:
        print(f"  {a} ∩ {b}: {mean(r['overlap'][(a, b)] for r in rows):.1f} of {args.top} in common")
    no_hits = sum(r["found"]["keyword"] == 0 for r in rows)
    if no_hits:
        print(f"  {no_hits} ad(s) had no CV with any keyword hit (e.g. Swedish keywords against English CVs).")


if __name__ == "__main__":
    main()
