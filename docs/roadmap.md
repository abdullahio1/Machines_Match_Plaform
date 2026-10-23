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

The candidate pool starts from a **Kaggle CV dataset** loaded through an ETL pipeline: Databricks Bronze → Silver → Gold, then a one-off script embeds the Gold CVs into Cosmos `cvs`. Every CV a job seeker uploads (with opt-in) is added to the same container, so the pool grows as the platform is used.

### In scope for the MVP

- Both lenses in one app, open environment, no authentication.
- Kaggle CV ETL into Cosmos with embeddings.
- New uploaded CVs added to the `cvs` container.
- CV structuring with a **local / on-premise LLM** (Ollama): a real candidate's CV is turned into JSON on the machine running the app, and the raw CV text never reaches Azure OpenAI. For fake profiles, the `CV_LLM=foundry` setting switches to the Azure Foundry chat model. Only the matching-relevant fields are embedded; name and email never are.
- With the candidate's opt-in, the CV JSON (including name and email) is stored in Cosmos, and with a second opt-in the original CV file is stored in Azure Blob Storage, so an employer who accepts the candidate can contact them and view it (see the privacy rule below).

### Out of scope for the MVP (moved to later phases)

- Authentication, roles, and access control (SEC-01, SEC-02, SEC-03).
- Applications / `fact_application`, shortlists, hiring status (EMP-02, EMP-08).
- Lens 3 analytics and the AI analyst (AN-01 to AN-10).
- SQL warehouse tables and analytical Gold tables (DE-05, DE-07). Databricks is used only for the Kaggle CV ETL (M1).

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
| **A — Data**     | Kaggle ETL in Databricks up to Gold, CV data model, data quality | Databricks notebooks in `src/machines/etl/`, `models.py`     |
| **B — Backend**  | Cosmos containers, embeddings, vector search, matching API | `matching/`, `clients.py`, `embeddings.py`, `ingestion/store.py`, `llm.py`, `local_llm.py`, `etl/load_cvs.py` |
| **C — Frontend** | Streamlit lenses, UX, demo                                 | `app.py`                                                          |

### Owners

| Milestone                                  | Owner                                       |
| ------------------------------------------ | ------------------------------------------- |
| **M0 — Foundation**, **M1 — CV dataset ETL** up to Gold (M1-1 to M1-3c, M1-6) | Abdullahi |
| **M1-4** — load Gold into Cosmos `cvs`       | Ghazaleh and Nordin                         |
| **M2 — Job Seeker lens**                   | Ghazaleh and Nordin (task split to be agreed) |
| M3, M4, M5                                 | To be decided                               |

## Architecture (MVP)

```
 ┌────────────────── LOCAL (on-premise) ──────────────────┐
 │ Uploaded CV/letter ─→ local text extraction (pypdf)    │
 │                │                                       │
 │                ▼                                       │
 │   CV structuring: Ollama LLM → CV JSON                 │   Track B
 └────────────────┬───────────────────────────────────────┘
                  │  CV JSON crosses this line; only its non-personal fields are embedded (plus the CV file, if the candidate opts in)
                  ▼
 ┌──────────────────── CLOUD (Azure) ─────────────────────┐
 │ Kaggle CVs (fake) ─→ Databricks Bronze → Silver → Gold │   Track A
 │ Gold ─→ load_cvs (M1-4) ─→ embed (no name/email) ─┐    │
 │ Uploaded CV JSON ─→ embed (no name/email) ────────┤    │
 │                                                   ▼    │
 │ JobTech API ─→ embed ─→ Cosmos: ads         Cosmos: cvs│   Track B
 │ Azure OpenAI: search term + embeddings                 │
 │                    ▲               ▲                   │
 │       vector search│               │vector search      │
 │        Job Seeker lens      Employer lens              │   Track C
 └────────────────────────────────────────────────────────┘
```

Both lenses use the same embedding model (`text-embedding-3-small`, 1536 dimensions) and the same `vector_search`, pointed at a different container.

**Privacy rule:** a real candidate's CV and cover-letter text is extracted and structured locally (`pypdf` + Ollama); the raw CV text is never sent to Azure OpenAI. Only `embedding_text()` goes to the Azure embedding model and the search-term LLM: the matching-relevant fields, with name and email left out and a regex pass over the free text. The full CV JSON, including name and email, is stored in Cosmos `cvs` only when the candidate opts in to the candidate pool (M2-5), and employers see name and email only after accepting the candidate (M3-8). The original CV file is stored in Azure Blob Storage as `<id>.pdf` only with a second, separate opt-in (M2-9). Azure Content Understanding (which received the raw PDF) has been removed; local `pypdf` extraction replaces it. Job ads and employer requirement texts contain no candidate data and go straight to Azure. **Fake profiles** (the Kaggle dataset and test CVs) may be structured in the cloud: in Databricks (M1) or with the Foundry chat model (`CV_LLM=foundry`). Real candidates' CVs always use the local model (`CV_LLM=local`, the default).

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
| M0-6 | Move `CandidateCV` from `local_llm.py` to `models.py` and finish it. It follows the agreed CV JSON: id (text hash), name, email, pdf, profile, experience (title, company, period, description), education (degree, school, period), skills, languages, projects. Add source (`kaggle`/`upload`), category, created_at and embedding. | P0       | A + B | DE-03         | Model merged; both tracks build against it.                                       |
| M0-7 | Split `app.py` into two tabs, "Find jobs" and "Find candidates", with placeholder content.                                                                                                                                    | P0       | C     | —             | Two tabs render; the existing job flow still works.                               |
| M0-8 | Set up Ollama (local server on each member's machine, called through the `ollama` Python package) and pull a small model for CV structuring (current choice: `qwen3.5:4b`). Use structured output (`format=` a JSON schema) so the model returns valid JSON. `extract_cv()` switches with the `CV_LLM` setting: `local` (Ollama, the default, required for real CVs) or `foundry` (the Azure `CHAT_DEPLOYMENT`, for fake profiles only). Add `CV_LLM` and `CV_LLM_MODEL` to the settings and `.env.example`, and `ollama` to `requirements.txt`. Never call the model at import time. | P0       | A     | JS-02, JS-06  | All 3 members can call the model locally; one sample CV is structured in a few seconds with either setting. |

### M1 — CV dataset ETL (Days 1–2)

| ID    | Task                                                                                                                                                                                                                                                                                                                   | Priority | Track | Stories       | Done when                                                                                                    |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------- | ------------------------------------------------------------------------------------------------------------ |
| M1-1  | **Bronze (Databricks):** ingest the raw Kaggle CSV into a Bronze table without modifying it. | P0       | A     | DE-02         | Bronze table exists, row count logged.                                                                       |
| M1-2  | **Silver (Databricks):** clean the text (strip HTML and whitespace, normalise unicode), drop empty or very short CVs, remove duplicates by text hash. | P0       | A     | DE-03         | Silver table produced.                                                                                       |
| M1-3  | **Gold (Databricks):** one row per CV in the agreed CV JSON (M0-6): id (`cv_id()` text hash), name, email, pdf (always null, the Kaggle CVs have no PDF files), profile, experience, education, skills, languages, projects. The Kaggle profiles are fake, so this structuring may use a cloud LLM. | P0       | A     | DE-03, JS-02  | The Gold table matches the CV JSON; the team has checked a few sample rows.                                  |
| M1-3c | Guard the Gold output: flag and drop rows whose CV JSON is invalid or nearly empty (no experience and no skills). | P1       | A     | DE-08         | Flagged rows appear in the validation report (M1-6).                                                         |
| M1-4  | **Load (one-off script, outside Databricks):** `python -m machines.etl.load_cvs [--limit N]` connects to the Gold table, builds `embedding_text()` for each CV (the same function the upload path uses, so Kaggle and uploaded CVs are comparable), embeds in batches with `embed_texts` and upserts the CV JSON into `cvs` with `source=kaggle`. Name and email are stored but never embedded. Idempotent: skip ids already in `cvs`. It runs once, so no scheduling. Connection details for the Gold table come from Abdullahi and go into the settings. | P0       | B     | DE-02         | All Gold rows are in Cosmos; a re-run writes 0 new rows.                                                     |
| M1-6  | Validation report (Databricks): rows in/out per layer and the reason each row was dropped. | P1       | A     | DE-08         | Summary shown after each run.                                                                                |

### M2 — Job Seeker lens (Days 2–3)

| ID   | Task                                                                                                                                                                                                    | Priority | Track | Stories             | Done when                                                                                       |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------------- | ----------------------------------------------------------------------------------------------- |
| M2-1 | **Search term mode:** skip the LLM step and use the term as the JobTech query and as the vector search input.                                                                                           | P0       | B + C | JS-03               | Typing "data engineer" returns ranked ads.                                                      |
| M2-2 | **CV mode:** upload PDF → local `pypdf` extraction → local LLM (CV JSON) → `embedding_text()` → search term → JobTech → vector search. | P0       | B + C | JS-01, JS-02, JS-03 | Same results as today; Azure OpenAI receives only the embedding text, never the raw CV.         |
| M2-3 | **CV + cover letter mode:** a second uploader. The local LLM turns the cover letter into a short summary without names or contact details, which is added to the embedding text and drives both the search term and the embedding. | P0       | B + C | JS-01               | Results change when a cover letter is added.                                                    |
| M2-4 | **Privacy wiring on the upload path:** only `embedding_text()` output goes to Azure OpenAI (search term and embeddings); the raw CV text never does. Name and email are written only to Cosmos `cvs`, and only with the candidate's opt-in (M2-5). Show a "Reading your CV locally…" step in the UI. | P0       | B     | JS-06, SEC-04       | Logged Azure OpenAI requests contain no names, emails or phone numbers.                         |
| M2-5 | "Add my CV to the candidate pool" checkbox (opt-in, default off). When ticked, the CV JSON (including name and email) is upserted into `cvs` with `source=upload`, embedded from `embedding_text()`. Unticked, nothing is stored. | P0       | B + C | SEC-01 (light)      | The uploaded CV can be found from the Employer tab.                                             |
| M2-6 | Show matched and missing skills per job (LLM comparison of CV skills against the ad).                                                                                                                   | P1       | B + C | JS-04, JS-05        | The job card lists ✅ matched / ❌ missing skills.                                              |
| M2-7 | **Validate the embedding text (CV side).** Compare embedding `embedding_text()` (M1-3) against embedding the full CV text. | P1       | A + B | JS-02, JS-03        | On a fixed set of 5 test CVs, the top-10 jobs are judged more relevant than with the full CV text, and `MIN_SIMILARITY` is recalibrated. |
| M2-8 | **Matching-relevant embedding text (ad side).** In `ad_to_text`, embed title, occupation and description, and drop employer name and municipality (location is already a filter). Re-embedding the stored ads needs `reset_container ads`, which deletes all ads, so agree on it with the team first. | P1       | B     | JS-03               | Same 5-CV test as M2-7, run after the ads are re-embedded.                                      |
| M2-9 | **Store the original CV (opt-in):** a second checkbox, separate from M2-5 and only enabled when M2-5 is ticked: "Let employers who accept me view my original CV" (default off). When ticked, upload the PDF to a private Azure Blob Storage container as `<id>.pdf` (the CV's text-hash id, never the uploaded filename) and set `pdf` on the Cosmos doc. Create the storage account and container, add `BLOB_CONNECTION_STRING` and `BLOB_CVS_CONTAINER` to the settings and `.env.example`, `azure-storage-blob` to `requirements.txt`, and a lazy `blob_container()` to `clients.py`. | P1       | B + C | SEC-01              | Ticked: the PDF is in the container under its hash name and `pdf` is set. Unticked: nothing is uploaded and `pdf` is null. |

### M3 — Employer lens (Days 2–4)

| ID   | Task                                                                                                                                     | Priority | Track | Stories                | Done when                                 |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ---------------------- | ----------------------------------------- |
| M3-1 | `match_candidates(query_text, top_k, min_score, category=None)` in the backend, vector search over `cvs`.                                | P0       | B     | EMP-01, EMP-03         | Returns ranked candidates with scores.    |
| M3-2 | **Search term mode**, e.g. "Python SQL Azure data engineer".                                                                             | P0       | C     | EMP-01                 | Ranked candidate cards appear.            |
| M3-3 | **Ad / requirements mode:** paste an ad or requirements text (optionally upload a PDF ad); the full text is embedded.                    | P0       | B + C | EMP-01                 | A pasted JobTech ad returns relevant CVs. |
| M3-4 | Candidate card with score, match level, category, source (Kaggle/upload), profile, skills and role titles; a dialog shows the full CV JSON. Name and email stay hidden until the employer accepts the candidate (M3-8). | P0       | C     | EMP-04                 | Cards match the style of the job cards.   |
| M3-5 | Filter by category and minimum score.                                                                                                    | P1       | B + C | EMP-05                 | Filters narrow the results.               |
| M3-6 | "Why this match": the skills in the requirements found and not found in the CV.                                                          | P1       | B + C | EMP-03, EMP-04, EMP-07 | Shown on the candidate card or dialog.    |
| M3-7 | Side-by-side comparison of two selected candidates against the same requirements.                                                        | P1       | C     | EMP-06, EMP-07         | Requirement × candidate ✅/❌ table.      |
| M3-8 | **Accept a candidate and view their CV:** an "Accept" button on the candidate card. After accepting, show the candidate's name and email, and the original CV from Blob Storage (short-lived read-only SAS link) if `pdf` is set, otherwise say the candidate did not share the file. | P1       | B + C | EMP-02, EMP-04         | An accepted candidate shows name, email and (if shared) the PDF; others show neither. |

### M4 — Integration & hardening (Day 4)

| ID   | Task                                                                                                                                                                                | Priority | Track | Stories | Done when                                                              |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------- | ---------------------------------------------------------------------- |
| M4-1 | End-to-end test of both lenses on a clean checkout with `.env.example`.                                                                                                             | P0       | All   | —       | Each member can run the app from the README.                           |
| M4-2 | Unit tests: `embedding_text()` (no name/email, regex pass), a mocked local LLM, Silver cleaning, text-hash ids, WHERE clause builder.                                                                  | P0       | A + B | DE-08   | `pytest` passes without Ollama or a downloaded model.                  |
| M4-3 | User-friendly errors: Cosmos, OpenAI, JobTech or the local LLM down, empty results, unreadable PDF. If the local LLM is down, block the CV upload rather than send the raw CV text to Azure. | P0       | C     | —       | No raw tracebacks in the UI; raw CV text never reaches Azure OpenAI. |
| M4-4 | README: setup, `.env.local`, installing Ollama and pulling the model (`ollama pull`), running the ETL, reset scripts, starting the app.                                                         | P0       | A     | —       | A new member can get started from the README alone.                    |
| M4-5 | Log match events (lens, query type, number of results, top score, timestamp) to a `match_events` container. This feeds Lens 3 later.                                                | P1       | B     | DE-06   | Events written for each search.                                        |

### M5 — MVP demo (Day 5)

| ID   | Task                                                                                                                                                   | Priority | Track | Stories | Done when                              |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | ----- | ------- | -------------------------------------- |
| M5-1 | Demo script: a job seeker uploads CV + letter (opt-in) → finds jobs → the employer pastes one of those ads → the same CV appears among the candidates. | P0       | C     | —       | Rehearsed twice, under the time limit. |
| M5-2 | Seed data check: the `ads` and `cvs` containers are populated and the demo CV is prepared.                                                             | P0       | A + B | —       | The demo runs without live surprises.  |
| M5-3 | Slides: problem, architecture, ETL, lenses, privacy (what stays local, what is embedded and what is stored, shown on an example CV JSON), next steps (Lens 3).              | P0       | All   | —       | Deck done.                             |
| M5-4 | Bug-fix buffer (half a day).                                                                                                                           | P0       | All   | —       | —                                      |

---

## Day-by-day plan

| Day   | Track A — Data                     | Track B — Backend           | Track C — Frontend            |
| ----- | ---------------------------------- | --------------------------- | ----------------------------- |
| **1** | M0-5, M0-6, M0-8, M1-1, start M1-3 | M0-1 → M0-4                 | M0-7, design the Employer tab |
| **2** | M1-2, M1-3                         | M2-1, M2-2, M3-1, start M1-4 on sample Gold rows | M2-1, M2-2, M3-2              |
| **3** | M1-6, P1: M1-3c; hand over Gold    | M1-4 full load, M2-3, M2-4, M2-5, M3-3 | M2-3, M2-5, M3-3, M3-4        |
| **4** | M4-2, M4-4                         | M4-2, P1s: M2-7, M2-8, M2-9, M3-5, M3-6, M3-8, M4-5 | M4-3, P1: M3-7, M2-6, M2-9, M3-8 |
| **5** | M5-2, M5-3                         | M5-2, M5-4                  | M5-1, M5-3                    |

**Checkpoints:** end of Day 2, the `cvs` container is populated and the employer search returns results in a terminal. End of Day 3, both lenses work in the UI (P0 complete). Day 4 is for hardening and P1s only.

## MVP definition of done

- [ ] Job Seeker: search by term, by CV, and by CV + cover letter returns ranked JobTech ads.
- [ ] Employer: search by term and by ad/requirements text returns ranked candidates.
- [ ] Kaggle CVs go through Databricks Bronze → Silver → Gold, and the load script embeds them into Cosmos `cvs`; the load can be re-run safely.
- [ ] A CV uploaded with opt-in shows up in employer searches.
- [ ] Raw CV text never reaches Azure OpenAI; the embeddings contain no name or email; name and email are stored in Cosmos only with opt-in, and the original CV file only with the separate Blob opt-in.
- [ ] The app starts and runs from the README on a clean machine.

---

## After the MVP

### Phase 2 — Should Have

| Task                                                                                                                                                                                   | Priority | Stories        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------------- |
| Applications: a job seeker applies to an ad; the employer sees the applicants per vacancy (`applications` container / `fact_application`).                                             | P1       | EMP-02         |
| Shortlist and application status (Applied → Shortlisted → Hired).                                                                                                                      | P1       | EMP-08         |
| Anonymised initial screening view (hide name, gender-coded and other bias-prone details in the free-text fields). | P1       | EMP-09, SEC-04 |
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
| No auth means anyone can see every CV in the pool.                             | Opt-in only, demo data only. Name and email are hidden in the UI until the employer accepts, but without auth that is not enforced, for the Cosmos data or the stored CV files, so store only demo CVs. State this clearly in the presentation.                                                                 |
| The local LLM puts personal data in free-text fields or alters CV content (small models hallucinate). | Name and email are left out of the embedding text by key, a regex pass cleans the free text, the output guard (M1-3c) catches dropped content, and a fixed test set of sample CVs is checked before the demo.                         |
| Connecting to the Gold table from outside Databricks (network, credentials).  | Agree how we connect with Abdullahi early, and test M1-4 on a few rows before Gold is complete. |
| Not everyone's laptop can run the model at a usable speed.                     | Ollama uses the GPU when one is available and falls back to CPU; on slow laptops set `CV_LLM_MODEL` to a smaller model, or use `CV_LLM=foundry` when working with fake profiles. |
| The local model fails to download or load during a search.                     | Block the CV upload with a clear message instead of sending the raw CV text to Azure (M4-3). Term and ad searches keep working.                            |
| Scanned (image-only) PDFs give no text with `pypdf`.                           | Ask for a text-based PDF in the MVP; local OCR is in Phase 2.                                                                                                     |
| Scope creep on Day 4.                                                          | Only P1 tasks after all P0s are green at the Day 3 checkpoint.                                                                                                    |
