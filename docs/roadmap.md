# Roadmap — Job Matching Platform

This roadmap covers a **5-day MVP** built by a team of **3**, followed by post-MVP phases.

## MVP goal

```
Job Seeker  →  Job Matching Platform  ←  Employer
```

One open Streamlit app (no login), two lenses on top of one shared matching backend:

| Lens           | Input                                          | Searches                                                    | Output                             |
| -------------- | ---------------------------------------------- | ----------------------------------------------------------- | ---------------------------------- |
| **Job Seeker** | Search term **or** CV **or** CV + cover letter | `ads` container (JobTech ads)                               | Ranked job ads with match score    |
| **Employer**   | Search term **or** job ad / requirements text  | `cvs` container (Kaggle CVs + CVs uploaded on the platform) | Ranked candidates with match score |

The candidate pool starts from a **Kaggle CV dataset** loaded through an ETL pipeline (Bronze → Silver → embed → Cosmos `cvs`). Every CV a job seeker uploads (with opt-in) is added to the same container, so the pool grows as the platform is used.

### In scope for the MVP

- Both lenses in one app, open environment, no authentication.
- Kaggle CV ETL into Cosmos with embeddings.
- New uploaded CVs added to the `cvs` container.
- PII redaction with a **local / on-premise LLM** (Ollama) before any CV text is sent to Azure OpenAI or stored in Cosmos. Candidate names, emails and other contact details never reach Azure OpenAI, the embeddings or Cosmos.
- The original CV file goes to cloud storage only if the candidate opts in, so an employer who accepts the candidate can view it (see the PII rule below).

### Out of scope for the MVP (moved to later phases)

- Authentication, roles, and access control (SEC-01, SEC-02, SEC-03).
- Applications / `fact_application`, shortlists, hiring status (EMP-02, EMP-08).
- Lens 3 analytics and the AI analyst (AN-01 to AN-10).
- SQL warehouse tables, Databricks, Gold layer (DE-05, DE-07).

## Priority legend

| Priority | Meaning                                | MoSCoW      |
| -------- | -------------------------------------- | ----------- |
| **P0**   | Required for the MVP demo.             | Must Have   |
| **P1**   | Do it if the P0s on that day are done. | Should Have |
| **P2**   | After the MVP.                         | Could Have  |

## Team workstreams

Three parallel tracks keep people from blocking each other. Assign one person to each track on Day 1.

| Track            | Owns                                                       | Main files                                                        |
| ---------------- | ---------------------------------------------------------- | ----------------------------------------------------------------- |
| **A — Data**     | Kaggle ETL, CV data model, data quality                    | `src/machines/etl/` (new), `models.py`                      |
| **B — Backend**  | Cosmos containers, embeddings, vector search, matching API | `matching/`, `clients.py`, `embeddings.py`, `ingestion/store.py`, `llm.py` |
| **C — Frontend** | Streamlit lenses, UX, demo                                 | `app.py`                                                          |

### Owners

| Milestone                                  | Owner                                       |
| ------------------------------------------ | ------------------------------------------- |
| **M0 — Foundation**, **M1 — CV dataset ETL** | Abdullahi                                   |
| **M2 — Job Seeker lens**                   | Ghazaleh and Nordin (task split to be agreed) |
| M3, M4, M5                                 | To be decided                               |

## Architecture (MVP)

```
 ┌─────────────── LOCAL (on-premise) ───────────────┐
 │ Kaggle CVs ─→ Bronze (raw CSV) ─→ Silver (clean,  │
 │                                    deduped)       │
 │ Uploaded CV/letter ─→ local text extraction (pypdf)│
 │                │                                  │
 │                ▼                                  │
 │   PII redaction: Ollama LLM + regex pass          │   Track A
 └────────────────┬─────────────────────────────────┘
                  │  only redacted text crosses this line (plus the CV file, if the candidate opts in)
                  ▼
 ┌──────────────── CLOUD (Azure) ───────────────────┐
 │ Azure OpenAI: search term + embeddings            │
 │                                                    │
 │ JobTech API ─→ embed ─→ Cosmos: ads                │
 │ redacted CVs ─→ embed ─→ Cosmos: cvs               │   Track B
 │                    ▲               ▲               │
 │       vector search│               │vector search  │
 │        Job Seeker lens      Employer lens          │   Track C
 └────────────────────────────────────────────────────┘
```

Both lenses use the same embedding model (`text-embedding-3-small`, 1536 dimensions) and the same `vector_search`, pointed at a different container.

**PII rule:** CV and cover-letter text is extracted and redacted locally _before_ it is sent to Azure OpenAI or stored in Cosmos. Whatever the candidate chooses, names, emails and other contact details never go to Azure OpenAI, into the embedding text, or into Cosmos. The original CV file is the one exception, and it depends on the candidate's choice: only if they opt in to storing it is it uploaded to cloud storage under a text-hash name (`cv_path`), and an employer sees it only after accepting the candidate. Without that opt-in, the original CV never leaves the machine. Azure Content Understanding (which received the raw PDF) has been removed; local `pypdf` extraction replaces it, and the local LLM turns the extracted text into structured JSON. Job ads and employer requirement texts contain no candidate PII and go straight to Azure.

---

## Milestones

| Milestone                        | Days     | Outcome                                                                                                 |
| -------------------------------- | -------- | ------------------------------------------------------------------------------------------------------- |
| **M0 — Foundation**              | Day 1    | Infrastructure works again, shared building blocks exist, and the team has agreed on the data contract. |
| **M1 — CV dataset ETL**          | Days 1–2 | The Kaggle CVs are embedded and stored in Cosmos `cvs`.                                                 |
| **M2 — Job Seeker lens**         | Days 2–3 | Search by term, CV, or CV + cover letter. Uploaded CVs join the pool.                                   |
| **M3 — Employer lens**           | Days 2–4 | Search candidates by term or by ad/requirements text.                                                   |
| **M4 — Integration & hardening** | Day 4    | Both lenses work end to end, are tested, and are documented.                                            |
| **M5 — MVP demo**                | Day 5    | Demo script rehearsed, buffer for fixes.                                                                |

### M0 — Foundation (Day 1)

| ID   | Task                                                                                                                                                                                                                          | Priority | Track | Stories       | Done when                                                                         |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------- | --------------------------------------------------------------------------------- |
| M0-1 | Restore Cosmos access. The current `COSMOS_ENDPOINT` host no longer resolves, so recreate or repoint the account and update `.env.local` for all 3 members.                                                                   | P0       | B     | —             | `vector_search` returns results from `ads`.                                       |
| M0-2 | Make Cosmos/OpenAI clients lazy. `vector_search.py` currently connects at import time and crashes the app if Cosmos is down.                                                                                                  | P0       | B     | —             | `streamlit run app.py` loads without network calls.                               |
| M0-3 | Generalise `vector_search` to take a container name and a field projection (`ads` vs `cvs`).                                                                                                                                  | P0       | B     | —             | One function serves both lenses.                                                  |
| M0-4 | Add `COSMOS_CVS_CONTAINER=cvs` to the settings and generalise `reset_ads.py` into a reset script that can create `ads` or `cvs` with a vector index.                                                                          | P0       | B     | DE-05         | `cvs` container exists with a vector index on `/embedding`.                       |
| M0-5 | Pick the Kaggle CV dataset and check its licence. Candidate: _Resume Dataset_ (~2.4k resumes across 24 categories).                                                                                                           | P0       | A     | DE-02         | Dataset chosen, licence noted in the README.                                      |
| M0-6 | Define the `CandidateCV` model (id, source `kaggle`/`upload`, category, text, titles, skills, experience, education, languages, created_at, embedding). The section fields hold the matching-relevant parts of the CV (M1-4). | P0       | A + B | DE-03         | Model merged; both tracks build against it.                                       |
| M0-7 | Split `app.py` into two tabs, "Find jobs" and "Find candidates", with placeholder content.                                                                                                                                    | P0       | C     | —             | Two tabs render; the existing job flow still works.                               |
| M0-8 | Set up Ollama (local server on each member's machine, called through the `ollama` Python package) and pull a small model for PII redaction (current choice: `qwen3.5:4b`). Use structured output (`format=` a JSON schema) so the model returns valid JSON. Add `PII_LLM_MODEL` to the settings and `.env.example`, and `ollama` to `requirements.txt`. Never call the model at import time. | P0       | A     | JS-06, SEC-04 | All 3 members can call the model locally; one sample CV redacts in a few seconds. |

### M1 — CV dataset ETL (Days 1–2)

| ID    | Task                                                                                                                                                                                                                                                                                                                   | Priority | Track | Stories       | Done when                                                                                                    |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------- | ------------------------------------------------------------------------------------------------------------ |
| M1-1  | **Bronze:** download the raw CSV into `data/bronze/` (git-ignored) without modifying it.                                                                                                                                                                                                                               | P0       | A     | DE-02         | Raw file stored, row count logged.                                                                           |
| M1-2  | **Silver:** clean the text (strip HTML and whitespace, normalise unicode), drop empty or very short CVs, remove duplicates by text hash.                                                                                                                                                                               | P0       | A     | DE-03         | `data/silver/cvs.parquet` produced.                                                                          |
| M1-3  | PII redaction module `pii.redact(text)`: the local LLM returns a fixed JSON structure that fits `CandidateCV` (M0-6), with names, addresses, emails, phone numbers, personnummer, birth dates and links replaced by placeholders (`[NAME]`, `[EMAIL]`, …). A deterministic regex pass then runs over the text fields as a safety net for structured PII. The same call fills the section fields (titles, skills, experience, education, languages) and leaves hobbies and references out of them, so no second LLM pass is needed for the embedding text (M1-4) or for skills. Shared with the upload flow (M2-4). | P0       | A     | JS-02, JS-06, SEC-04 | Tests on a fixed set of sample CVs: zero leaked emails, phones or personnummer; names caught in the samples. |
| M1-3b | Make redaction work in bulk: run it in Silver with parallel requests and a cache keyed on the text hash, so a re-run of the ETL skips CVs that are already redacted.                                                                                                                                                   | P0       | A     | DE-03         | The full Kaggle set redacts in one run; a re-run is near-instant.                                            |
| M1-3c | Guard the redaction output: if the local LLM drops or rewrites content (output much shorter than input, or invalid format), fall back to regex-only redaction and flag the row.                                                                                                                                        | P1       | A     | DE-08         | Flagged rows appear in the validation report (M1-6).                                                         |
| M1-4  | **Load:** embed the Silver CVs in batches (reuse `embed_texts` from `embeddings.py`) and upsert them into `cvs`. Build the embedding text from the section fields only (titles, skills, experience, education, languages), leaving out contact details, hobbies, references and filler. Use one shared function that the upload path (M2-5) also calls, so Kaggle and uploaded CVs are comparable. Make the load idempotent: a stable id from the text hash, skipping existing ids.                                                                                                                           | P0       | A + B | DE-02         | All rows are in Cosmos; a re-run writes 0 new rows.                                                          |
| M1-5  | Single CLI entry point: `python -m machines.etl.cv_pipeline [--limit N]`.                                                                                                                                                                                                                                        | P0       | A     | —             | One command runs all stages.                                                                                 |
| M1-6  | Validation report: rows in/out per stage and the reason each row was dropped.                                                                                                                                                                                                                                          | P1       | A     | DE-08         | Printed summary after each run.                                                                              |

### M2 — Job Seeker lens (Days 2–3)

| ID   | Task                                                                                                                                                                                                    | Priority | Track | Stories             | Done when                                                                                       |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------------- | ----------------------------------------------------------------------------------------------- |
| M2-1 | **Search term mode:** skip the LLM step and use the term as the JobTech query and as the vector search input.                                                                                           | P0       | B + C | JS-03               | Typing "data engineer" returns ranked ads.                                                      |
| M2-2 | **CV mode:** upload PDF → local `pypdf` extraction → local LLM (redacted JSON) → search term → JobTech → vector search. | P0       | B + C | JS-01, JS-02, JS-03 | Same results as today, with no raw CV sent to Azure.                                            |
| M2-3 | **CV + cover letter mode:** a second uploader; both texts are redacted locally and the combined text drives both the search term and the embedding.                                                     | P0       | B + C | JS-01               | Results change when a cover letter is added.                                                    |
| M2-4 | Wire `pii.redact` (M1-3) in front of every Azure call and every Cosmos write on the upload path, and show a "Redacting personal data…" step in the UI.                                                  | P0       | B     | JS-06, SEC-04       | Logged Azure requests and stored docs contain placeholders, not names, emails or phone numbers. |
| M2-5 | "Add my CV to the candidate pool" checkbox (opt-in, default off). When ticked, the CV is embedded and upserted into `cvs` with `source=upload`.                                                         | P0       | B + C | SEC-01 (light)      | The uploaded CV can be found from the Employer tab.                                             |
| M2-6 | Show matched and missing skills per job (LLM comparison of CV skills against the ad).                                                                                                                   | P1       | B + C | JS-04, JS-05        | The job card lists ✅ matched / ❌ missing skills.                                              |
| M2-7 | **Validate the matching-relevant embedding text (CV side).** M1-4 builds the CV embedding text from the section fields that M1-3 returns. Compare it against embedding the full CV text, and check that the LLM only selects content and does not rewrite text or remove individual words. | P1       | A + B | JS-02, JS-03        | On a fixed set of 5 test CVs, the top-10 jobs are judged more relevant than with the full CV text, and `MIN_SIMILARITY` is recalibrated. |
| M2-8 | **Matching-relevant embedding text (ad side).** In `ad_to_text`, embed title, occupation and description, and drop employer name and municipality (location is already a filter). Re-embedding the stored ads needs `reset_ads`, which deletes all ads, so agree on it with the team first. | P1       | B     | JS-03               | Same 5-CV test as M2-7, run after the ads are re-embedded.                                      |
| M2-9 | **Store the original CV (opt-in):** a second checkbox, separate from M2-5 and only enabled when M2-5 is ticked: "Let employers who accept me view my original CV" (default off). When ticked, upload the PDF to a private Azure Blob Storage container under `cv_path()` (text hash, never the uploaded filename) and set `CandidateCV.cv_path` on the Cosmos doc. Create the storage account and container, add `BLOB_CONNECTION_STRING` and `BLOB_CVS_CONTAINER` to the settings and `.env.example`, `azure-storage-blob` to `requirements.txt`, and a lazy `blob_container()` to `clients.py`. | P1       | B + C | SEC-01              | Ticked: the PDF is in the container under its hash name and `cv_path` is set. Unticked: nothing is uploaded and `cv_path` is null. |

### M3 — Employer lens (Days 2–4)

| ID   | Task                                                                                                                                     | Priority | Track | Stories                | Done when                                 |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ---------------------- | ----------------------------------------- |
| M3-1 | `match_candidates(query_text, top_k, min_score, category=None)` in the backend, vector search over `cvs`.                                | P0       | B     | EMP-01, EMP-03         | Returns ranked candidates with scores.    |
| M3-2 | **Search term mode**, e.g. "Python SQL Azure data engineer".                                                                             | P0       | C     | EMP-01                 | Ranked candidate cards appear.            |
| M3-3 | **Ad / requirements mode:** paste an ad or requirements text (optionally upload a PDF ad); the full text is embedded.                    | P0       | B + C | EMP-01                 | A pasted JobTech ad returns relevant CVs. |
| M3-4 | Candidate card with score, match level, category, source (Kaggle/upload) and a redacted CV snippet; a dialog shows the full redacted CV. | P0       | C     | EMP-04                 | Cards match the style of the job cards.   |
| M3-5 | Filter by category and minimum score.                                                                                                    | P1       | B + C | EMP-05                 | Filters narrow the results.               |
| M3-6 | "Why this match": the skills in the requirements found and not found in the CV.                                                          | P1       | B + C | EMP-03, EMP-04, EMP-07 | Shown on the candidate card or dialog.    |
| M3-7 | Side-by-side comparison of two selected candidates against the same requirements.                                                        | P1       | C     | EMP-06, EMP-07         | Requirement × candidate ✅/❌ table.      |
| M3-8 | **Accept a candidate and view their CV:** an "Accept" button on the candidate card; after accepting, show the original CV from Blob Storage (short-lived read-only SAS link) if `cv_path` is set, otherwise say the candidate did not share it. | P1       | B + C | EMP-02, EMP-04         | An accepted candidate with `cv_path` opens their PDF; others never expose a link. |

### M4 — Integration & hardening (Day 4)

| ID   | Task                                                                                                                                                                                | Priority | Track | Stories | Done when                                                              |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------- | ---------------------------------------------------------------------- |
| M4-1 | End-to-end test of both lenses on a clean checkout with `.env.example`.                                                                                                             | P0       | All   | —       | Each member can run the app from the README.                           |
| M4-2 | Unit tests: PII redaction (regex pass + a mocked local LLM), Silver cleaning, text-hash ids, WHERE clause builder.                                                                  | P0       | A + B | DE-08   | `pytest` passes without Ollama or a downloaded model.                  |
| M4-3 | User-friendly errors: Cosmos, OpenAI, JobTech or the local LLM down, empty results, unreadable PDF. If the local LLM is down, block the CV upload rather than send unredacted text. | P0       | C     | —       | No raw tracebacks in the UI; unredacted text never leaves the machine. |
| M4-4 | README: setup, `.env.local`, installing Ollama and pulling the model (`ollama pull`), running the ETL, reset scripts, starting the app.                                                         | P0       | A     | —       | A new member can get started from the README alone.                    |
| M4-5 | Log match events (lens, query type, number of results, top score, timestamp) to a `match_events` container. This feeds Lens 3 later.                                                | P1       | B     | DE-06   | Events written for each search.                                        |

### M5 — MVP demo (Day 5)

| ID   | Task                                                                                                                                                   | Priority | Track | Stories | Done when                              |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | ----- | ------- | -------------------------------------- |
| M5-1 | Demo script: a job seeker uploads CV + letter (opt-in) → finds jobs → the employer pastes one of those ads → the same CV appears among the candidates. | P0       | C     | —       | Rehearsed twice, under the time limit. |
| M5-2 | Seed data check: the `ads` and `cvs` containers are populated and the demo CV is prepared.                                                             | P0       | A + B | —       | The demo runs without live surprises.  |
| M5-3 | Slides: problem, architecture, ETL, lenses, privacy (the local/cloud boundary and a before/after redaction example), next steps (Lens 3).              | P0       | All   | —       | Deck done.                             |
| M5-4 | Bug-fix buffer (half a day).                                                                                                                           | P0       | All   | —       | —                                      |

---

## Day-by-day plan

| Day   | Track A — Data                     | Track B — Backend           | Track C — Frontend            |
| ----- | ---------------------------------- | --------------------------- | ----------------------------- |
| **1** | M0-5, M0-6, M0-8, M1-1, start M1-3 | M0-1 → M0-4                 | M0-7, design the Employer tab |
| **2** | M1-2, M1-3, M1-3b, start M1-4      | M2-1, M2-2, M3-1            | M2-1, M2-2, M3-2              |
| **3** | M1-4, M1-5, M1-6, P1: M1-3c        | M2-3, M2-4, M2-5, M3-3      | M2-3, M2-5, M3-3, M3-4        |
| **4** | M4-2, M4-4                         | M4-2, P1s: M2-7, M2-8, M2-9, M3-5, M3-6, M3-8, M4-5 | M4-3, P1: M3-7, M2-6, M2-9, M3-8 |
| **5** | M5-2, M5-3                         | M5-2, M5-4                  | M5-1, M5-3                    |

**Checkpoints:** end of Day 2, the `cvs` container is populated and the employer search returns results in a terminal. End of Day 3, both lenses work in the UI (P0 complete). Day 4 is for hardening and P1s only.

## MVP definition of done

- [ ] Job Seeker: search by term, by CV, and by CV + cover letter returns ranked JobTech ads.
- [ ] Employer: search by term and by ad/requirements text returns ranked candidates.
- [ ] Kaggle CVs loaded through Bronze → Silver → embeddings → Cosmos `cvs`, and the load can be re-run safely.
- [ ] A CV uploaded with opt-in shows up in employer searches.
- [ ] PII redacted by the local LLM before any Azure OpenAI call and before Cosmos storage; no name or email reaches the embeddings or Cosmos, and the original CV file reaches cloud storage only with the candidate's opt-in.
- [ ] The app starts and runs from the README on a clean machine.

---

## After the MVP

### Phase 2 — Should Have

| Task                                                                                                                                                                                   | Priority | Stories        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------------- |
| Applications: a job seeker applies to an ad; the employer sees the applicants per vacancy (`applications` container / `fact_application`).                                             | P1       | EMP-02         |
| Shortlist and application status (Applied → Shortlisted → Hired).                                                                                                                      | P1       | EMP-08         |
| Anonymised initial screening view (hide gender-coded and other bias-prone details beyond PII; evaluate a larger local model or a fine-tuned NER model if redaction recall is too low). | P1       | EMP-09, SEC-04 |
| OCR for scanned PDF CVs with a local OCR engine (e.g. Tesseract), since Content Understanding has been removed.                                                            | P1       | JS-01          |
| Skill normalisation with the JobTech taxonomy for consistent CV ↔ ad comparison.                                                                                                       | P1       | DE-04          |
| Profile visibility toggle and removal of a CV from the pool.                                                                                                                           | P1       | SEC-01         |

### Phase 3 — Could Have

| Task                                                                                         | Priority | Stories                      |
| -------------------------------------------------------------------------------------------- | -------- | ---------------------------- |
| Authentication and roles (job seeker / employer / analyst), enforced in the backend.         | P2       | SEC-02, SEC-03, SEC-05       |
| AI explanation of the differences between two candidates (explains, does not decide).        | P2       | EMP-10                       |
| Lens 3 dashboard: platform activity, matches per occupation, most requested skills, filters. | P2       | AN-01 to AN-03, AN-06, AN-07 |
| Gold-layer analytical tables (SQL / Databricks) built from match events and applications.    | P2       | DE-05, DE-07                 |
| Natural-language AI analyst over the Gold tables.                                            | P2       | AN-08 to AN-10               |
| Hiring outcomes and demographic analysis, only with lawfully collected data.                 | P2       | AN-04, AN-05                 |

## Risks & decisions

| Risk / decision                                                                | Mitigation                                                                                                                                                        |
| ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The Cosmos account is unreachable (the endpoint does not resolve).             | Fix on Day 1 morning (M0-1); it blocks both lenses.                                                                                                               |
| Kaggle CVs are English and US-centric, while the JobTech ads are Swedish.      | `text-embedding-3-small` is multilingual. Calibrate `MIN_SIMILARITY` separately per lens and include a Swedish demo CV.                                           |
| Embedding cost and time for the full dataset.                                  | `--limit` flag for development; the full load runs once, idempotent.                                                                                              |
| No auth means anyone can see every CV in the pool.                             | Opt-in only, PII redacted before Cosmos storage, demo data only. Without auth, "only after the employer accepts" is not enforced for stored CV files, so store only demo CVs. State this clearly in the presentation.                                                                 |
| The local LLM misses some PII or alters CV content (small models hallucinate). | Regex safety net after the LLM, output guard with fallback (M1-3c), and a fixed test set of sample CVs to measure recall before the demo.                         |
| Local LLM throughput: thousands of Kaggle CVs on laptop hardware is slow.      | Use `--limit` during development, parallel requests and a redaction cache (M1-3b); run the full load once, overnight if needed, on the machine with the best GPU. |
| Not everyone's laptop can run the model at a usable speed.                     | Ollama uses the GPU when one is available and falls back to CPU; on slow laptops set `PII_LLM_MODEL` to a smaller model. |
| The local model fails to download or load during a search.                     | Block the CV upload with a clear message instead of falling back to sending unredacted text (M4-3). Term and ad searches keep working.                            |
| Scanned (image-only) PDFs give no text with `pypdf`.                           | Ask for a text-based PDF in the MVP; local OCR is in Phase 2.                                                                                                     |
| Scope creep on Day 4.                                                          | Only P1 tasks after all P0s are green at the Day 3 checkpoint.                                                                                                    |
