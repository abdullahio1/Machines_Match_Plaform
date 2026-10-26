"""The comparison program's top lists per method (M3-10); no Azure or Cosmos."""

from machines.matching.compare_methods import top_lists

POOL = [  # vector order, as score_pool() returns it
    {"id": "a", "score": 0.50, "keyword_hits": []},
    {"id": "b", "score": 0.45, "keyword_hits": ["SQL"]},
    {"id": "c", "score": 0.30, "keyword_hits": ["Python", "SQL"]},
    {"id": "d", "score": 0.20, "keyword_hits": ["SQL"]},
]


def test_top_lists_per_method():
    tops = top_lists(POOL, top=2)
    assert [cv["id"] for cv in tops["vector"]] == ["a", "b"]
    # Most hits first; equal hits keep the vector order
    assert [cv["id"] for cv in tops["keyword"]] == ["c", "b"]
    assert len(tops["hybrid"]) == 2


def test_keyword_only_counts_cvs_with_a_hit():
    pool = [{"id": "a", "score": 0.5, "keyword_hits": []}]
    assert top_lists(pool, top=10)["keyword"] == []
