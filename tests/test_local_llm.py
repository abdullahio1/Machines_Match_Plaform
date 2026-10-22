from machines.local_llm import cv_path


def test_cv_path_is_stable_text_hash():
    text = "Jane Doe\njane@example.com\nData engineer, Python, SQL"
    assert cv_path(text) == cv_path(text)
    assert cv_path(text) != cv_path(text + " Azure")
    assert "jane" not in cv_path(text).lower()
