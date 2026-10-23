"""match_candidates() ranks the vector search results (M3-1); Cosmos is mocked."""

import pytest

from machines.matching import candidates


@pytest.fixture
def fake_search(monkeypatch):
    calls = []

    def search(query_text, top_k):
        calls.append((query_text, top_k))
        return [
            {"id": "a", "score": 0.40, "skills": ["SQL"]},
            {"id": "b", "score": 0.62, "skills": ["Python"]},
            {"id": "c", "score": 0.20, "skills": []},
        ]

    monkeypatch.setattr(candidates, "vector_search_cvs", search)
    return calls


def test_ranks_best_first_with_match_level(fake_search):
    result = candidates.match_candidates("data engineer", top_k=50)
    assert [c["id"] for c in result] == ["b", "a", "c"]
    assert result[0]["match_level"] == "Strong match"
    assert fake_search == [("data engineer", 50)]


def test_min_score_and_top_k(fake_search):
    result = candidates.match_candidates("data engineer", top_k=1, min_score=0.3)
    assert [c["id"] for c in result] == ["b"]


def test_empty_query_is_rejected(fake_search):
    with pytest.raises(ValueError):
        candidates.match_candidates("   ")
    assert fake_search == []
