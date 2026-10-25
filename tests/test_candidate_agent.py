"""assess_candidates() batches, merges and re-ranks; the chat model is mocked."""

from machines.matching import candidate_agent
from machines.matching.candidate_agent import CandidateAssessment, Comparison, RequirementCheck


def fake_batch(scores):
    seen = []

    def assess(ad_text, labelled):
        seen.append(labelled)
        return [
            CandidateAssessment(label=label, score=scores[cv["id"]], summary=f"about {cv['id']}",
                                matched=["Python"], missing=[])
            for label, cv in labelled.items()
            if cv["id"] in scores
        ]

    return assess, seen


def test_reranks_by_ai_score_and_merges_fields(monkeypatch):
    assess, _ = fake_batch({"a": 40, "b": 90, "c": 150})
    monkeypatch.setattr(candidate_agent, "_assess_batch", assess)
    cvs = [{"id": "a", "score": 0.6}, {"id": "b", "score": 0.5}, {"id": "c", "score": 0.4}]

    result = candidate_agent.assess_candidates("ad", cvs)

    assert [cv["id"] for cv in result] == ["c", "b", "a"]
    assert result[0]["ai_score"] == 100  # clamped
    assert result[1]["ai_summary"] == "about b"
    assert result[1]["matched"] == ["Python"]


def test_skipped_candidates_go_last_in_vector_order(monkeypatch):
    assess, _ = fake_batch({"c": 10})
    monkeypatch.setattr(candidate_agent, "_assess_batch", assess)
    cvs = [{"id": "a", "score": 0.6}, {"id": "b", "score": 0.5}, {"id": "c", "score": 0.4}]

    result = candidate_agent.assess_candidates("ad", cvs)

    assert [cv["id"] for cv in result] == ["c", "a", "b"]
    assert result[1]["ai_score"] is None


def test_batches_of_ten_with_running_labels(monkeypatch):
    assess, seen = fake_batch({})
    monkeypatch.setattr(candidate_agent, "_assess_batch", assess)

    candidate_agent.assess_candidates("ad", [{"id": str(i), "score": 0.5} for i in range(25)])

    assert [len(batch) for batch in seen] == [10, 10, 5]
    assert list(seen[2]) == ["C21", "C22", "C23", "C24", "C25"]


def test_compare_sends_only_matching_fields(monkeypatch):
    sent = []
    report = Comparison(
        requirements=[RequirementCheck(requirement="Python", a="strong", b="not shown")],
        verdict="A", reason="Candidate A shows Python.", ask_a=[], ask_b=["Python?"],
    )

    def parse(system, user, response_format):
        sent.append(user)
        return report

    monkeypatch.setattr(candidate_agent, "_parse", parse)
    a = {"id": "a", "name": "Elsa Romero", "email": "elsa@mail.com", "pdf": "a.pdf", "skills": ["Python"]}
    b = {"id": "b", "name": "Omar Ali", "email": "omar@mail.com", "skills": ["SQL"]}

    assert candidate_agent.compare_candidates("Data engineer, Python", a, b) is report
    for personal in ["Elsa", "Romero", "Omar", "@mail.com", "a.pdf"]:
        assert personal not in sent[0]
    assert "Python" in sent[0] and "SQL" in sent[0]
