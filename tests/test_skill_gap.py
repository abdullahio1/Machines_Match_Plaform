"""compare_skills() batches the top jobs and merges the results; the chat model is mocked."""

from machines.matching import skill_gap
from machines.matching.skill_gap import SkillMatch


def fake_batch(skipped=()):
    seen = []

    def compare(skills, labelled):
        seen.append(labelled)
        return [
            SkillMatch(label=label, matched=skills[:1], missing=[f"not {job['id']}"])
            for label, job in labelled.items()
            if job["id"] not in skipped
        ]

    return compare, seen


def test_merges_matched_and_missing_into_top_jobs(monkeypatch):
    compare, seen = fake_batch(skipped={"1"})
    monkeypatch.setattr(skill_gap, "_compare_batch", compare)
    jobs = [{"id": str(i)} for i in range(15)]

    skill_gap.compare_skills(["Python", "SQL"], jobs)

    assert [len(batch) for batch in seen] == [4, 4, 4]
    assert jobs[0] == {"id": "0", "matched": ["Python"], "missing": ["not 0"]}
    assert "matched" not in jobs[1]  # skipped by the model
    assert "matched" not in jobs[12]  # beyond TOP_JOBS


def test_no_skills_no_call(monkeypatch):
    compare, seen = fake_batch()
    monkeypatch.setattr(skill_gap, "_compare_batch", compare)

    skill_gap.compare_skills([], [{"id": "a"}])

    assert seen == []
