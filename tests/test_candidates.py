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


CANDIDATES = [
    {"id": "a", "ai_score": 90, "category": "Data & AI"},
    {"id": "b", "ai_score": 60, "category": "Software development"},
    {"id": "c", "ai_score": 40, "category": "Data & AI"},
    {"id": "d", "ai_score": None},  # skipped by the agent
]


def test_filter_keeps_rank_for_stable_labels():
    result = candidates.filter_candidates(CANDIDATES, category="Data & AI")
    assert [(rank, cv["id"]) for rank, cv in result] == [(0, "a"), (2, "c")]


def test_filter_by_min_fit_and_category_together():
    assert [cv["id"] for _, cv in candidates.filter_candidates(CANDIDATES, min_fit=50)] == ["a", "b"]
    assert [cv["id"] for _, cv in candidates.filter_candidates(CANDIDATES, "Data & AI", 50)] == ["a"]


def test_no_filters_keep_everyone():
    assert len(candidates.filter_candidates(CANDIDATES)) == 4


def test_accepted_contact_returns_only_name_email_pdf(monkeypatch):
    class FakeContainer:
        def read_item(self, item, partition_key):
            assert item == partition_key == "a"
            return {"id": "a", "name": "Jane Doe", "email": "jane@example.com", "pdf": "a.pdf",
                    "skills": ["SQL"], "embedding": [0.1]}

    monkeypatch.setattr(candidates, "cosmos_container", lambda name: FakeContainer())
    assert candidates.accepted_contact("a") == {"name": "Jane Doe", "email": "jane@example.com", "pdf": "a.pdf"}
