"""Importing the app's modules must not need credentials or the network (M0-2)."""

import importlib

import pytest

MODULES = [
    "machines.clients",
    "machines.embeddings",
    "machines.cv_llm",
    "machines.etl.load_cvs",
    "machines.etl.fake_cv_pdfs",
    "machines.ingestion.reset_container",
    "machines.ingestion.store",
    "machines.matching.jobs",
    "machines.matching.candidates",
    "machines.matching.vector_search_ads",
    "machines.matching.vector_search_cvs",
    "machines.matching.candidate_agent",
    "machines.matching.skill_gap",
]


@pytest.mark.parametrize("name", MODULES)
def test_import_without_settings(name, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # no .env.local here
    importlib.import_module(name)
