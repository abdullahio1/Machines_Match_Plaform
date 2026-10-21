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
