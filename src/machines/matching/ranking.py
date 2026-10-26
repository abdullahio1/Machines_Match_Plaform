"""Pure helpers on lists of result dicts that carry a `score`."""


def filter_by_score(jobs, min_score=0.35):
    """
    Keep only jobs with a score equal to
    or higher than the minimum score.
    """

    filtered_jobs = [
        job for job in jobs
        if job.get("score", 0) >= min_score
    ]

    return filtered_jobs


def get_match_level(score):
    """
    Convert the similarity score into
    an easy-to-understand match level.
    """

    if score >= 0.60:
        return "Strong match"

    elif score >= 0.50:
        return "Good match"

    elif score >= 0.35:
        return "Weak match"

    else:
        return "Very weak match"


def search_top_jobs(jobs, top_k=5):
    """
    Sort jobs by similarity score and return the best matches.

    jobs:
        A list of job dictionaries.

    top_k:
        How many jobs to return.
    """

    # Keep only jobs that have a score
    jobs_with_scores = [
        job for job in jobs
        if "score" in job
    ]

    # Sort from highest score to lowest score
    ranked_jobs = sorted(
        jobs_with_scores,
        key=lambda job: job["score"],
        reverse=True
    )

    # Return only the top results
    return ranked_jobs[:top_k]


RRF_K = 60  # the usual Reciprocal Rank Fusion constant; damps the gaps between the first few ranks


def _ranks(values: list) -> list[int]:
    # 1 = best; equal values share a rank, so ties never favour one candidate
    return [1 + sum(other > value for other in values) for value in values]


def hybrid_rank(candidates: list[dict]) -> list[dict]:
    """Reciprocal Rank Fusion of the vector `score` and the number of `keyword_hits` (M3-9).

    Ranks rather than raw scores are fused, so the two scales never need to be made comparable.
    Each candidate gets `hybrid_score`; equal scores keep the input order.
    """
    vector = _ranks([cv["score"] for cv in candidates])
    keyword = _ranks([len(cv["keyword_hits"]) for cv in candidates])
    for cv, v, k in zip(candidates, vector, keyword):
        cv["hybrid_score"] = 1 / (RRF_K + v) + 1 / (RRF_K + k)
    return sorted(candidates, key=lambda cv: cv["hybrid_score"], reverse=True)
