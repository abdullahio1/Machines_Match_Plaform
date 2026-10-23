# Machines

Job matching platform: job seekers find JobTech (Arbetsförmedlingen) ads with their CV, and employers find candidates. Matching is vector search over embeddings in Azure Cosmos DB. Plan and priorities: [docs/roadmap.md](docs/roadmap.md).

## Setup

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env.local   # then fill in the keys
```

Run every command below from the repo root with the venv active, so `.env.local` is found.

## Commands

```sh
# App
streamlit run app.py

# Job Seeker lens end to end from the terminal (the CV goes to the Azure Foundry chat model)
PYTHONPATH=src python -m machines.matching.jobs data/cv.pdf --region "Stockholms län"

# Structure one CV into CV JSON and print it
PYTHONPATH=src python -m machines.cv_llm data/cv.pdf

# Load the Gold Kaggle CVs from Databricks into Cosmos `cvs` (needs the DBCK_* settings).
# Safe to re-run: CVs already in Cosmos are skipped.
PYTHONPATH=src python -m machines.etl.load_cvs --limit 5   # test run
PYTHONPATH=src python -m machines.etl.load_cvs

# Tests (no Azure or Cosmos needed)
PYTHONPATH=src pytest
```

### Recreating a Cosmos container

This **deletes every item** in the container, so agree on it with the team first.

```sh
PYTHONPATH=src python -m machines.ingestion.reset_container ads   # vector index + TTL; ads refill as people search
PYTHONPATH=src python -m machines.ingestion.reset_container cvs   # vector index; run load_cvs afterwards
```

# Dataset and licence 
Dataset: “Resume Dataset” by [Kaggle], ["saugataroyarghya/resume-dataset"], licensed under CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/). Converted to PDF / filtered for this project. 
