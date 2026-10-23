from machines.cv_llm import cv_id, embedding_text
from machines.models import CVExtraction, Education, Experience


def test_cv_id_is_stable_text_hash():
    text = "Jane Doe\njane@example.com\nData engineer, Python, SQL"
    assert cv_id(text) == cv_id(text)
    assert cv_id(text) != cv_id(text + " Azure")
    assert "jane" not in cv_id(text).lower()


def make_cv(**overrides) -> CVExtraction:
    fields = {
        "name": "Elsa Romero",
        "email": "elsa.romero@cvmatch.example",
        "profile": "ML engineer. Call +46 70 123 45 67 or see www.elsa.dev",
        "experience": [
            Experience(
                title="Junior ML Engineer",
                company="TML Infotech",
                period="2019-2021",
                description="Built models 2019-2021. Reach me at elsa@mail.com or 0701234567",
            )
        ],
        "education": [Education(degree="B.Tech", school="Raja Birsimbal College", period="2019")],
        "skills": ["Python", "XGBoost"],
        "languages": ["English"],
        "projects": [],
        "search_terms": ["maskininlärningsingenjör"],
        "cover_letter_summary": "Wants an MLOps role. Mail elsa@mail.com",
    }
    return CVExtraction(**(fields | overrides))


def test_embedding_text_leaves_out_personal_fields_and_contact_details():
    text = embedding_text(make_cv())
    for personal in ["Elsa", "Romero", "@", "+46", "0701234567", "www.", "maskininlärningsingenjör"]:
        assert personal not in text
    for kept in ["Junior ML Engineer", "Built models 2019-2021", "B.Tech", "Python, XGBoost", "English", "Wants an MLOps role"]:
        assert kept in text
