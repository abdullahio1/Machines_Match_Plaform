"""Keyword extraction (mocked chat model), literal keyword hits and the hybrid rank (M3-9)."""

from machines.matching import keywords
from machines.matching.ranking import hybrid_rank

CV = {
    "name": "Elsa Romero",
    "email": "elsa@cvmatch.example",
    "profile": "Data engineer who loves PostgreSQL.",
    "experience": [{"title": "Backend developer", "description": "Built C++ services and Power BI reports"}],
    "education": [{"degree": "BSc Computer Science"}],
    "skills": ["Python", "React"],
    "languages": ["Swedish"],
    "projects": [],
}


def test_hits_are_literal_whole_terms_ignoring_case():
    found = keywords.keyword_hits(CV, ["python", "R", "C++", "power bi", "SQL", "computer science", "Java"])
    # "R" is not in "React", "SQL" is not a whole word in "PostgreSQL"
    assert found == ["python", "C++", "power bi", "computer science"]


def test_hits_ignore_name_and_email():
    assert keywords.keyword_hits(CV, ["Romero", "cvmatch"]) == []


def test_extract_dedupes_and_caps(monkeypatch):
    proposed = ["Python", " python ", "SQL", ""] + [f"tool {i}" for i in range(20)]
    seen = []

    def parse(system, user, response_format):
        seen.append(user)
        return response_format(keywords=proposed)

    monkeypatch.setattr(keywords, "_parse", parse)
    result = keywords.extract_keywords("Data engineer, Python and SQL")
    assert result[:3] == ["Python", "SQL", "tool 0"]
    assert len(result) == keywords.MAX_KEYWORDS
    assert "Data engineer" in seen[0]


def test_hybrid_lifts_keyword_finds_and_ties_share_a_rank():
    pool = [
        {"id": "a", "score": 0.50, "keyword_hits": []},
        {"id": "b", "score": 0.45, "keyword_hits": []},
        {"id": "c", "score": 0.30, "keyword_hits": ["Python", "SQL", "Azure"]},
    ]
    assert [cv["id"] for cv in hybrid_rank(pool)] == ["a", "c", "b"]
    # a and b share keyword rank 2, so only the vector rank separates them
    assert pool[0]["hybrid_score"] > pool[1]["hybrid_score"]


def test_hybrid_without_keywords_keeps_vector_order():
    pool = [{"id": i, "score": s, "keyword_hits": []} for i, s in [("a", 0.5), ("b", 0.4), ("c", 0.3)]]
    assert [cv["id"] for cv in hybrid_rank(pool)] == ["a", "b", "c"]
