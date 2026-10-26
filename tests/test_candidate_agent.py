"""assess_candidates() batches, merges and re-ranks; the chat model is mocked."""

from types import SimpleNamespace

from machines.matching import candidate_agent
from machines.matching.candidate_agent import CandidateAssessment, Comparison, RequirementCheck


def fake_batch(scores):
    seen = []

    def assess(ad_text, labelled):
        seen.append(labelled)
        return [
            CandidateAssessment(label=label, score=scores[cv["id"]], summary=f"about {cv['id']}",
                                matched=["Python"], missing=[], category="Data & AI")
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
    assert result[1]["category"] == "Data & AI"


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


def report(verdict):
    return Comparison(
        requirements=[RequirementCheck(requirement="Python", a="strong", b="not shown")],
        verdict=verdict, reason="Candidate A shows Python.", ask_a=[], ask_b=["Python?"],
    )


def fake_parse(monkeypatch, judge):
    """judge(first_skills) -> verdict; records every prompt sent."""
    sent = []

    def parse(system, user, response_format, **kwargs):
        sent.append(user)
        first = user.split("CANDIDATE A: ")[1].split("CANDIDATE B: ")[0]
        return report(judge(first))

    monkeypatch.setattr(candidate_agent, "_parse", parse)
    return sent


A = {"id": "a", "name": "Elsa Romero", "email": "elsa@mail.com", "pdf": "a.pdf", "skills": ["Python"]}
B = {"id": "b", "name": "Omar Ali", "email": "omar@mail.com", "skills": ["SQL"]}


def test_compare_sends_only_matching_fields_in_both_orders(monkeypatch):
    sent = fake_parse(monkeypatch, lambda first: "A" if "Python" in first else "B")

    candidate_agent.compare_candidates("Data engineer, Python", A, B)

    assert len(sent) == 2
    cvs = [prompt.split("CANDIDATE A: ")[1] for prompt in sent]
    assert {cv.index("Python") < cv.index("SQL") for cv in cvs} == {True, False}
    for prompt in sent:
        for personal in ["Elsa", "Romero", "Omar", "@mail.com", "a.pdf"]:
            assert personal not in prompt


def test_compare_names_winner_when_both_orders_agree(monkeypatch):
    # Always prefers the Python CV, wherever it is placed
    fake_parse(monkeypatch, lambda first: "A" if "Python" in first else "B")
    assert candidate_agent.compare_candidates("ad", A, B).verdict == "A"
    assert candidate_agent.compare_candidates("ad", B, A).verdict == "B"


def test_compare_too_close_when_order_decides(monkeypatch):
    # Always prefers whichever CV comes first: pure position bias
    fake_parse(monkeypatch, lambda first: "A")
    result = candidate_agent.compare_candidates("ad", A, B)
    assert result.verdict == "too close"
    assert "other order" in result.reason
    assert result.requirements  # the evidence table is still shown


def test_batches_are_shuffled(monkeypatch):
    assess, seen = fake_batch({})
    monkeypatch.setattr(candidate_agent, "_assess_batch", assess)
    monkeypatch.setattr(candidate_agent.random, "sample", lambda cvs, k: list(reversed(cvs)))

    candidate_agent.assess_candidates("ad", [{"id": str(i), "score": 0.5} for i in range(12)])

    assert [cv["id"] for cv in seen[0].values()][:3] == ["11", "10", "9"]


def settings(compare_deployment):
    return SimpleNamespace(compare_deployment=compare_deployment, chat_deployment="gpt-5.4")


def recording_parse(monkeypatch):
    calls = []

    def parse(system, user, response_format, **kwargs):
        calls.append(kwargs)
        return report("A")

    monkeypatch.setattr(candidate_agent, "_parse", parse)
    return calls


def test_compare_uses_the_reasoning_deployment(monkeypatch):
    calls = recording_parse(monkeypatch)
    monkeypatch.setattr(candidate_agent, "get_settings", lambda: settings("COMPARE_DEPLOYMENT"))

    candidate_agent.compare_candidates("ad", A, B)

    assert calls == [{"model": "COMPARE_DEPLOYMENT", "reasoning_effort": "high"}] * 2


def test_compare_falls_back_to_the_chat_model(monkeypatch):
    calls = recording_parse(monkeypatch)
    monkeypatch.setattr(candidate_agent, "get_settings", lambda: settings(None))

    candidate_agent.compare_candidates("ad", A, B)

    assert calls == [{}, {}]  # default chat_deployment, no reasoning_effort
