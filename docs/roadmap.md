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
- CV structuring with the **Azure AI Foundry chat model** (`CHAT_DEPLOYMENT`): the uploaded CV text is turned into CV JSON, and the candidate checks and corrects it before matching. The same call returns the JobTech search terms. Only the matching-relevant fields are embedded; name and email never are.
- With the candidate's opt-in, the CV JSON (including name and email) is stored in Cosmos, and with a second opt-in the original CV file is stored in Azure Blob Storage, so an employer who accepts the candidate can contact them and view it (see the privacy rule below).

### Out of scope for the MVP (moved to later phases)

- Authentication, roles, and access control (SEC-01, SEC-02, SEC-03).
- Applications / `fact_application`, shortlists, hiring status (EMP-02, EMP-08).
- Lens 3 analytics and the AI analyst (AN-01 to AN-10), planned as M7 after the MVP.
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
| **A — Data**     | Kaggle ETL in Databricks up to Gold, CV data model, data quality | Databricks notebooks in `databricks/pipeline/Notebooks/`, `models.py` |
| **B — Backend**  | Cosmos containers, embeddings, vector search, matching API, AI agents | `matching/`, `clients.py`, `embeddings.py`, `ingestion/store.py`, `cv_llm.py`, `etl/load_cvs.py` |
| **C — Frontend** | Streamlit pages, design system, UX, demo                   | `app.py` (navigation), `landing.py`, `search.py`, `.streamlit/config.toml`, `assets/`, `design/DESIGN.md` |

### Owners

| Milestone                                  | Owner                                       |
| ------------------------------------------ | ------------------------------------------- |
| **M0 — Foundation**, **M1 — CV dataset ETL** up to Gold (M1-1 to M1-3c, M1-6) | Abdullahi |
| **M1-4** — load Gold into Cosmos `cvs`       | Ghazaleh and Nordin                         |
| **M2 — Job Seeker lens**                   | Nordin                                      |
| **M3 — Employer lens**                     | Ghazaleh                                    |
| **M6 — Streamlit redesign**                | Nordin                                      |
| M4, M5, M7                                 | To be decided                               |

## Architecture (MVP)

```
 Uploaded CV/letter ─→ text extraction (pypdf, in the app)
                  │  raw CV text
                  ▼
 ┌──────────────────── CLOUD (Azure) ─────────────────────┐
 │ Foundry chat model → CV JSON + search terms            │   Track B
 │   → candidate reviews and corrects it in the app       │
 │ Kaggle CVs (fake) ─→ Databricks Bronze → Silver → Gold │   Track A
 │ Gold ─→ load_cvs (M1-4) ─→ embed (no name/email) ─┐    │
 │ Uploaded CV JSON ─→ embed (no name/email) ────────┤    │
 │                                                   ▼    │
 │ JobTech API ─→ embed ─→ Cosmos: ads         Cosmos: cvs│   Track B
 │ Azure OpenAI: embeddings                               │
 │                    ▲               ▲                   │
 │       vector search│               │vector search      │
 │        Job Seeker lens      Employer lens              │   Track C
 └────────────────────────────────────────────────────────┘
```

Both lenses use the same embedding model (`text-embedding-3-small`, 1536 dimensions) and the same kind of `VectorDistance` query: `vector_search_ads()` (`matching/vector_search_ads.py`) for the Job Seeker lens and `vector_search_cvs()` (`matching/vector_search_cvs.py`) for the Employer lens. Both containers live in the `Machines_db` database (`COSMOS_DATABASE`).

**Privacy rule:** the team decided on 2026-10-23 to structure every CV with the Azure Foundry chat model (`cv_llm.extract_cv()`), replacing the local Ollama model. The raw CV text is sent only to that chat call, and is never logged or stored. That call also returns the JobTech `search_terms`, so there is no separate search-term request. Only `embedding_text()` goes to the Azure embedding model: the matching-relevant fields, with name and email left out and a regex pass over the free text. The full CV JSON, including name and email, is stored in Cosmos `cvs` only when the candidate opts in to the candidate pool (M2-5), and employers see name and email only after accepting the candidate (M3-8). The original CV file is stored in Azure Blob Storage as `<id>.pdf` only with a second, separate opt-in (M2-9). Job ads and employer requirement texts contain no candidate data and go straight to Azure.

---

## Milestones

M6 was added after the original plan, so it is numbered last but runs before M4 and M5.

| Milestone                        | Days     | Outcome                                                                                                 |
| -------------------------------- | -------- | ------------------------------------------------------------------------------------------------------- |
| **M0 — Foundation**              | Day 1    | Infrastructure works again, shared building blocks exist, and the team has agreed on the data contract. |
| **M1 — CV dataset ETL**          | Days 1–2 | The Kaggle CVs are embedded and stored in Cosmos `cvs`.                                                 |
| **M2 — Job Seeker lens**         | Days 2–3 | Search by term, CV, or CV + cover letter. Uploaded CVs join the pool.                                   |
| **M3 — Employer lens**           | Days 2–4 | Search candidates by term or by ad/requirements text.                                                   |
| **M6 — Streamlit redesign**      | Days 3–4 | Both lenses live in one designed app (Machines Match): a landing page and chat-style search pages.     |
| **M4 — Integration & hardening** | Day 4    | Both lenses work end to end, are tested, and are documented.                                            |
| **M5 — MVP demo**                | Day 5    | Demo script rehearsed, buffer for fixes.                                                                |
| **M7 — Insights (Lens 3)**       | After the MVP | Analysts see platform activity, matching activity and skills demand on the Insights page, and can ask an AI analyst about them. |

### M0 — Foundation (Day 1)

| ID   | Task                                                                                                                                                                                                                          | Priority | Track | Stories       | Done when                                                                         |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------- | --------------------------------------------------------------------------------- |
| M0-1 | Restore Cosmos access. The current `COSMOS_ENDPOINT` host no longer resolves, so recreate or repoint the account and update `.env.local` for all 3 members.                                                                   | P0       | B     | —             | `vector_search_ads` returns results from `ads`.                                       |
| M0-2 | Make Cosmos/OpenAI clients lazy. `vector_search.py` currently connects at import time and crashes the app if Cosmos is down.                                                                                                  | P0       | B     | —             | `streamlit run app.py` loads without network calls.                               |
| M0-3 | Split `vector_search` into `vector_search_ads()` (`matching/vector_search_ads.py`) and `vector_search_cvs()` (`matching/vector_search_cvs.py`), each with its own container, field projection and filters. | P0       | B     | —             | Job Seeker matching uses `vector_search_ads()`; `vector_search_cvs()` returns CVs from `cvs`. |
| M0-4 | Add `COSMOS_CVS_CONTAINER` to the settings and a reset script that can create `ads` or `cvs` with a vector index (`reset_container`, done in #61). Then recreate both live containers with it, which deletes their contents, and refill `cvs` with `load_cvs`.                                                                          | P0       | B     | DE-05         | `cvs` container exists with a vector index on `/embedding`.                       |
| M0-5 | Pick the Kaggle CV dataset and check its licence. Chosen: _Resume Dataset_ (`saugataroyarghya/resume-dataset`, CC BY-NC 4.0): 9,544 rows that pair 344 unique CVs with Kaggle job ads, without a category column.                                                                                                           | P0       | A     | DE-02         | Dataset chosen, licence noted in the README.                                      |
| M0-6 | Move `CandidateCV` (and `CVExtraction`, `Experience`, `Education`) from `cv_llm.py` to `models.py`. It follows the agreed CV JSON: id (text hash), name, email, pdf, profile, experience (title, company, period, description), education (degree, school, period), skills, languages, projects, search_terms, cover_letter_summary. `source` (`kaggle`/`platform`) and `embedding` are added when the CV is stored (`upsert_cvs`). No `category` (the Databricks pipeline drops the Kaggle category) and no `created_at` (nothing uses it). | P0       | A + B | DE-03         | Model merged; both tracks build against it.                                       |
| M0-7 | Split `app.py` into two tabs, "Find jobs" and "Find candidates", with placeholder content. Replaced by pages in M6-3.                                                                                                                                  | P0       | C     | —             | Two tabs render; the existing job flow still works.                               |
| M0-8 | CV structuring with the Azure Foundry chat model: `cv_llm.extract_cv()` calls `CHAT_DEPLOYMENT` with structured output (`response_format=CVExtraction`) so the model returns valid CV JSON, including 1–3 Swedish JobTech `search_terms` (no separate search-term call). Never call the model at import time. (Replaced the local Ollama model on 2026-10-23.) | P0       | A     | JS-02, JS-06  | One sample CV is structured into valid CV JSON. |

### M1 — CV dataset ETL (Days 1–2)

| ID    | Task                                                                                                                                                                                                                                                                                                                   | Priority | Track | Stories       | Done when                                                                                                    |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------- | ------------------------------------------------------------------------------------------------------------ |
| M1-1  | **Bronze (Databricks):** ingest the raw Kaggle CSV into a Bronze table without modifying it. | P0       | A     | DE-02         | Bronze table exists, row count logged.                                                                       |
| M1-2  | **Silver (Databricks):** give every unique CV a fake identity (Faker name and `@cvmatch.example` email, `02_silver_candidates`), keep one row per CV by a fingerprint of the CV columns, and build the CV JSON from the Kaggle columns with empty and `N/A` values removed (`03_silver_clean`). | P0       | A     | DE-03         | Silver table produced.                                                                                       |
| M1-3  | **Gold (Databricks):** one row per CV in the agreed CV JSON (M0-6): id (`sha256` of the fake email), name, email, pdf (always null, the Kaggle CVs have no PDF files), profile, experience, education, skills, languages, projects. The Kaggle profiles are fake, so this structuring may use a cloud LLM. | P0       | A     | DE-03, JS-02  | The Gold table matches the CV JSON; the team has checked a few sample rows.                                  |
| M1-3c | Guard the Gold output: flag and drop rows whose CV JSON is invalid or nearly empty (no experience and no skills). | P1       | A     | DE-08         | Flagged rows appear in the validation report (M1-6).                                                         |
| M1-4  | **Load (one-off script, outside Databricks):** `python -m machines.etl.load_cvs [--limit N]` connects to the Gold table, builds `embedding_text()` for each CV (the same function the upload path uses, so Kaggle and uploaded CVs are comparable), embeds in batches with `embed_texts` and upserts the CV JSON into `cvs` with `source=kaggle`. Name and email are stored but never embedded. Idempotent: skip ids already in `cvs`. It runs once, so no scheduling. Connection details for the Gold table come from Abdullahi and go into the settings. | P0       | B     | DE-02         | All Gold rows are in Cosmos; a re-run writes 0 new rows.                                                     |
| M1-6  | Validation report (Databricks): rows in/out per layer and the reason each row was dropped. | P1       | A     | DE-08         | Summary shown after each run.                                                                                |

### M2 — Job Seeker lens (Days 2–3)

| ID   | Task                                                                                                                                                                                                    | Priority | Track | Stories             | Done when                                                                                       |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------------------- | ----------------------------------------------------------------------------------------------- |
| M2-1 | **Search term mode:** skip the LLM step and use the term as the JobTech query and as the vector search input.                                                                                           | P0       | B + C | JS-03               | Typing "data engineer" returns ranked ads.                                                      |
| M2-2 | **CV mode:** upload PDF → `pypdf` extraction → Foundry chat model (CV JSON) → the candidate checks and corrects the CV JSON and its search terms → JobTech (one search per term) → `embedding_text()` → vector search. | P0       | B + C | JS-01, JS-02, JS-03 | An uploaded CV returns ranked ads; the embedding comes from `embedding_text()` only. |
| M2-3 | **CV + cover letter mode:** a second uploader. The Foundry chat model turns the cover letter into a short summary without names or contact details, which is added to the embedding text and informs the search terms. | P0       | B + C | JS-01               | Results change when a cover letter is added.                                                    |
| M2-4 | **Privacy wiring on the upload path:** the raw CV text goes only to the `extract_cv()` chat call and is never logged or stored; only `embedding_text()` output goes to the embeddings. Name and email are written only to Cosmos `cvs`, and only with the candidate's opt-in (M2-5). | P0       | B     | JS-06, SEC-04       | The embedding requests contain no names, emails or phone numbers, in the app and the CLI.       |
| M2-5 | "Add my CV to the candidate pool" checkbox (opt-in, default off). When ticked, the CV JSON (including name and email) is upserted into `cvs` with `source=platform`, embedded from `embedding_text()`. Unticked, nothing is stored. | P0       | B + C | SEC-01 (light)      | The uploaded CV can be found from the Employer tab.                                             |
| M2-6 | Show matched and missing skills per job (LLM comparison of CV skills against the ad).                                                                                                                   | P1       | B + C | JS-04, JS-05        | The job card lists ✅ matched / ❌ missing skills.                                              |
| M2-7 | **Validate the embedding text (CV side).** Compare embedding `embedding_text()` (M1-3) against embedding the full CV text. | P1       | A + B | JS-02, JS-03        | On a fixed set of 5 test CVs, the top-10 jobs are judged more relevant than with the full CV text, and `MIN_SIMILARITY` is recalibrated. |
| M2-8 | **Matching-relevant embedding text (ad side).** In `ad_to_text`, embed title, occupation and description, and drop employer name and municipality (location is already a filter). Re-embedding the stored ads needs `reset_container ads`, which deletes all ads, so agree on it with the team first. | P1       | B     | JS-03               | Same 5-CV test as M2-7, run after the ads are re-embedded.                                      |
| M2-9 | **Store the original CV (opt-in):** a second checkbox, separate from M2-5 and only enabled when M2-5 is ticked: "Let employers who accept me view my original CV" (default off). When ticked, upload the PDF to a private Azure Blob Storage container as `<id>.pdf` (the CV's text-hash id, never the uploaded filename) and set `pdf` on the Cosmos doc. Create the storage account and container, add `BLOB_CONNECTION_STRING` and `BLOB_CVS_CONTAINER` to the settings and `.env.example`, `azure-storage-blob` to `requirements.txt`, and a lazy `blob_container()` to `clients.py`. | P1       | B + C | SEC-01              | Ticked: the PDF is in the container under its hash name and `pdf` is set. Unticked: nothing is uploaded and `pdf` is null. |

### M3 — Employer lens (Days 2–4)

| ID   | Task                                                                                                                                     | Priority | Track | Stories                | Done when                                 |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ---------------------- | ----------------------------------------- |
| M3-1 | `match_candidates(query_text, top_k, min_score)` in the backend, vector search over `cvs`. The category filter is M3-5.                  | P0       | B     | EMP-01, EMP-03         | Returns ranked candidates with scores.    |
| M3-2 | **Search term mode**, e.g. "Python SQL Azure data engineer".                                                                             | P0       | C     | EMP-01                 | Ranked candidate cards appear.            |
| M3-3 | **Ad / requirements mode:** paste an ad or requirements text (optionally upload a PDF ad); the full text is embedded.                    | P0       | B + C | EMP-01                 | A pasted JobTech ad returns relevant CVs. |
| M3-4 | Candidate card with score, match level, category, source (Kaggle/upload), profile, skills and role titles; a dialog shows the full CV JSON. Name and email stay hidden until the employer accepts the candidate (M3-8). | P0       | C     | EMP-04                 | Cards match the style of the job cards.   |
| M3-5 | Filter by category and minimum AI fit (`filter_candidates()`). The CVs have no category (M0-6), so the AI agent assigns a job family to each CV while scoring it; nothing is stored. The filters run on the loaded top 50 and keep each candidate's number. | P1       | B + C | EMP-05                 | Filters narrow the results.               |
| M3-6 | "Why this match": an AI agent (`candidate_agent.py`) reads the top 50 CVs against the ad and gives each an AI fit (0–100), a short summary and the requirements met and missing; the results are re-ranked by AI fit. | P1       | B + C | EMP-03, EMP-04, EMP-07 | Shown on the candidate card or dialog.    |
| M3-7 | Side-by-side comparison of two selected candidates against the same requirements. The AI reads both CVs in both orders and names a better match only when both readings agree, and suggests questions to ask each candidate; it explains, the employer decides. | P1       | B + C | EMP-06, EMP-07, EMP-10 | Requirement × candidate ✅/❌ table.      |
| M3-8 | **Accept a candidate and view their CV:** an "Accept" button on the candidate card. After accepting, show the candidate's name and email, and the original CV from Blob Storage (short-lived read-only SAS link) if `pdf` is set, otherwise say the candidate did not share the file. Build it in `search.py` (`_candidate_card`, `_show_candidate_cv`) once M6-6 is merged. | P1       | B + C | EMP-02, EMP-04         | An accepted candidate shows name, email and (if shared) the PDF; others show neither. |

### M6 — Streamlit redesign (Days 3–4)

The app becomes **Machines Match**: a landing page plus one chat-style search page per lens, following the mockups in `design/`. All page code moves from `app.py` to `landing.py` and `search.py`; the M2 and M3 features keep working.

| ID   | Task | Priority | Track | Stories | Done when |
| ---- | ---- | -------- | ----- | ------- | --------- |
| M6-1 | **Design system:** `design/DESIGN.md` (Nordic Precision AI: colours, type, spacing, cards), the dark theme in `.streamlit/config.toml` and the robot mascot in `assets/`. | P1 | C | — | The app uses the theme; `DESIGN.md` is in the repo. |
| M6-2 | **Landing page** (`landing.py`): hero, how it works, features, privacy and FAQ, with buttons into both lenses. | P1 | C | — | Home is the default page and links to both lenses. |
| M6-3 | **Navigation:** replace the M0-7 tabs with `st.navigation` pages (Home, Find jobs, Find candidates, each with its own URL) and a sticky nav bar that scrolls to the landing page sections. | P1 | C | — | Every page opens from the nav bar and by URL, also at phone width. |
| M6-4 | **Chat-style Find jobs page** (`search.py`): the robot greets with suggestions; the bottom bar holds the filters (region, minimum match, remote, jobs per load) and one input that takes a job title or a CV (a second PDF is the cover letter). The CV review, search steps, top match, job grid and Load more appear as the robot's replies. | P1 | C | JS-01, JS-03, JS-04 | M2-1 to M2-9 work on the new page. |
| M6-5 | **Chat-style Find candidates page:** the same pattern for employers. The filters (M3-5) sit in the bottom bar, cards show the category, and the employer ticks two cards to compare them: a Compare button appears in the bottom bar and the result opens in a modal (M3-7). | P1 | C | EMP-01, EMP-05, EMP-06 | M3-1 to M3-7 work on the new page. |
| M6-6 | **Merge the redesign into `main`:** rebase `streamlit-redesign` onto `main`, open the PR, and tell the team that UI code now lives in `search.py`, so open UI work (M3-8) is built there. | P1 | C | — | `main` runs the new app end to end and `pytest` passes. |
| M6-7 | **Privacy and cookie notice:** a notification card in the bottom-right corner of every page says the app uses only essential cookies (Streamlit's XSRF token and the notice's own), no tracking, and links to the landing page's Privacy section. Closing it is remembered for a year in a first-party cookie. Streamlit's usage statistics are turned off, so no consent prompt is needed. | P1 | C | — | The notice shows on a first visit, stays closed after "Got it" and a reload, and the browser stores no other cookies. |

### M7 — Insights (Lens 3) (after the MVP)

Lens 3 lives on the Insights page. It reports on data the platform already collects: the `cvs` pool, the `ads` container and the `match_events` that M4-5 writes. It shows aggregates only, never a candidate's CV, name or email. Hiring outcomes (AN-04, AN-05) need application and hiring events first, so they stay in Phase 3.

| ID   | Task | Priority | Track | Stories | Done when |
| ---- | ---- | -------- | ----- | ------- | --------- |
| M7-1 | **Insights page** (`insights.py`): explains how a traditional ATS screens candidates, then compares exact keyword search with Machines Match on the real `cvs` pool for a chosen ad (scores computed in Cosmos, no name or email). | P2 | C | — | The page opens from the nav bar and shows both views. |
| M7-2 | **Platform activity:** candidates in the pool (Kaggle vs uploaded on the platform), job ads stored, and ads per region and occupation, from cached Cosmos aggregate queries. | P2 | B + C | AN-01 | The Insights page shows the counts and they match Cosmos. |
| M7-3 | **Matching activity** from `match_events` (needs M4-5): searches per lens per day, average top score, and the occupations whose ads are matched most. M4-5 also records the occupation of the top ads. | P2 | B + C | AN-02, AN-03 | Charts update after new searches. |
| M7-4 | **Most requested skills:** store JobTech's `must_have` and `nice_to_have` skills on `JobAd` at ingestion, backfill the stored ads, and chart the most requested skills. | P2 | B + C | AN-06 | Top skills chart from the stored ads. |
| M7-5 | **Filters** for occupation, region and time period on the M7-2 to M7-4 views. | P2 | C | AN-07 | Every chart respects the filters. |
| M7-6 | **AI analyst:** the analyst asks a question in natural language; the Foundry chat model answers from the aggregated statistics only (no candidate data), summarises trends and shows the numbers behind each answer. | P2 | B + C | AN-08, AN-09, AN-10 | Answers cite the figures they are based on. |

### M4 — Integration & hardening (Day 4)

| ID   | Task                                                                                                                                                                                | Priority | Track | Stories | Done when                                                              |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ----- | ------- | ---------------------------------------------------------------------- |
| M4-1 | End-to-end test of both lenses on a clean checkout with `.env.example`.                                                                                                             | P0       | All   | —       | Each member can run the app from the README.                           |
| M4-2 | Unit tests: `embedding_text()` (no name/email, regex pass), a mocked CV LLM, Silver cleaning, text-hash ids, WHERE clause builder.                                                                  | P0       | A + B | DE-08   | `pytest` passes without Azure or Cosmos.                               |
| M4-3 | User-friendly errors: Cosmos, OpenAI (including the CV structuring call) or JobTech down, empty results, unreadable PDF.                                                                       | P0       | C     | —       | No raw tracebacks in the UI.                                           |
| M4-4 | README: setup, `.env.local`, running the ETL, reset scripts, starting the app.                                                                                                                 | P0       | A     | —       | A new member can get started from the README alone.                    |
| M4-5 | Log match events (lens, query type, number of results, top score, timestamp) to a `match_events` container. This feeds Lens 3 later.                                                | P1       | B     | DE-06   | Events written for each search.                                        |
| M4-6 | **Secrets in Azure Key Vault:** `AZURE_OPENAI_API_KEY`, `COSMOS_KEY`, `BLOB_CONNECTION_STRING` and `DBCK_ACCESS_TOKEN` live in Key Vault (as `azure-openai-api-key` etc.). Setting `KEY_VAULT_URL` makes `Settings` read them with `DefaultAzureCredential` (`az login` locally); unset, everything comes from `.env.local` as before. The vault wins over `.env.local`. | P1 | B | — | With `KEY_VAULT_URL` set and the four secrets empty in `.env.local`, the app runs end to end; `pytest` passes without it. |

### M5 — MVP demo (Day 5)

| ID   | Task                                                                                                                                                   | Priority | Track | Stories | Done when                              |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------- | ----- | ------- | -------------------------------------- |
| M5-1 | Demo script: a job seeker uploads CV + letter (opt-in) → finds jobs → the employer pastes one of those ads → the same CV appears among the candidates. | P0       | C     | —       | Rehearsed twice, under the time limit. |
| M5-2 | Seed data check: the `ads` and `cvs` containers are populated and the demo CV is prepared.                                                             | P0       | A + B | —       | The demo runs without live surprises.  |
| M5-3 | Slides: problem, architecture, ETL, lenses, privacy (what goes to Azure, what is embedded and what is stored, shown on an example CV JSON), next steps (Lens 3).              | P0       | All   | —       | Deck done.                             |
| M5-4 | Bug-fix buffer (half a day).                                                                                                                           | P0       | All   | —       | —                                      |

---

## Day-by-day plan

| Day   | Track A — Data                     | Track B — Backend           | Track C — Frontend            |
| ----- | ---------------------------------- | --------------------------- | ----------------------------- |
| **1** | M0-5, M0-6, M0-8, M1-1, start M1-3 | M0-1 → M0-4                 | M0-7, design the Employer tab |
| **2** | M1-2, M1-3                         | M2-1, M2-2, M3-1, start M1-4 on sample Gold rows | M2-1, M2-2, M3-2              |
| **3** | M1-6, P1: M1-3c; hand over Gold    | M1-4 full load, M2-3, M2-4, M2-5, M3-3 | M2-3, M2-5, M3-3, M3-4        |
| **4** | M4-2, M4-4                         | M4-2, P1s: M2-7, M2-8, M2-9, M3-5, M3-6, M3-8, M4-5 | M4-3, P1: M3-7, M2-6, M2-9, M3-8, M6 |
| **5** | M5-2, M5-3                         | M5-2, M5-4                  | M5-1, M5-3                    |

**Checkpoints:** end of Day 2, the `cvs` container is populated and the employer search returns results in a terminal. End of Day 3, both lenses work in the UI (P0 complete). Day 4 is for hardening and P1s only.

## MVP definition of done

- [ ] Job Seeker: search by term, by CV, and by CV + cover letter returns ranked JobTech ads.
- [ ] Employer: search by term and by ad/requirements text returns ranked candidates.
- [ ] Kaggle CVs go through Databricks Bronze → Silver → Gold, and the load script embeds them into Cosmos `cvs`; the load can be re-run safely.
- [ ] A CV uploaded with opt-in shows up in employer searches.
- [ ] Raw CV text goes only to the CV structuring call; the embeddings and search terms contain no name or email; name and email are stored in Cosmos only with opt-in, and the original CV file only with the separate Blob opt-in.
- [ ] The app starts and runs from the README on a clean machine.

---

## After the MVP

### Phase 2 — Should Have

| Task                                                                                                                                                                                   | Priority | Stories        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | -------------- |
| Applications: a job seeker applies to an ad; the employer sees the applicants per vacancy (`applications` container / `fact_application`).                                             | P1       | EMP-02         |
| Shortlist and application status (Applied → Shortlisted → Hired).                                                                                                                      | P1       | EMP-08         |
| Anonymised initial screening view (hide name, gender-coded and other bias-prone details in the free-text fields). | P1       | EMP-09, SEC-04 |
| OCR for scanned PDF CVs (e.g. the Foundry chat model's image input, or Tesseract).                                                            | P1       | JS-01          |
| Skill normalisation with the JobTech taxonomy for consistent CV ↔ ad comparison.                                                                                                       | P1       | DE-04          |
| Profile visibility toggle and removal of a CV from the pool.                                                                                                                           | P1       | SEC-01         |
| Notify the candidate when an employer invites them to an interview (stored invitation, shown to the candidate or sent by email). Today the employer only sees the contact details and gets in touch themselves. | P1 | EMP-02 |

### Phase 3 — Could Have

| Task                                                                                         | Priority | Stories                      |
| -------------------------------------------------------------------------------------------- | -------- | ---------------------------- |
| Authentication and roles (job seeker / employer / analyst), enforced in the backend.         | P2       | SEC-02, SEC-03, SEC-05       |
| Gold-layer analytical tables (SQL / Databricks) built from match events and applications.    | P2       | DE-05, DE-07                 |
| Hiring outcomes and demographic analysis, only with lawfully collected data.                 | P2       | AN-04, AN-05                 |

## Risks & decisions

| Risk / decision                                                                | Mitigation                                                                                                                                                        |
| ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The Cosmos account is unreachable (the endpoint does not resolve).             | Fix on Day 1 morning (M0-1); it blocks both lenses.                                                                                                               |
| Kaggle CVs are English and US-centric, while the JobTech ads are Swedish.      | `text-embedding-3-small` is multilingual. Calibrate `MIN_SIMILARITY` separately per lens and include a Swedish demo CV.                                           |
| Embedding cost and time for the full dataset (344 CVs).                        | `--limit` flag for development; the full load runs once, idempotent.                                                                                              |
| No auth means anyone can see every CV in the pool.                             | Opt-in only, demo data only. Name and email are hidden in the UI until the employer accepts, but without auth that is not enforced, for the Cosmos data or the stored CV files, so store only demo CVs. State this clearly in the presentation.                                                                 |
| Uploaded CVs (personal data) are sent as raw text to the Azure Foundry chat model. | A team decision (2026-10-23). The text is not logged or stored by us, and only `embedding_text()` is embedded. Use demo and test CVs in the MVP, and state in the presentation where CV data goes. |
| The CV LLM puts personal data in free-text fields or alters CV content (hallucination). | Name and email are left out of the embedding text by key, a regex pass cleans the free text, the candidate reviews the CV JSON before matching, the output guard (M1-3c) catches dropped content, and a fixed test set of sample CVs is checked before the demo. |
| Connecting to the Gold table from outside Databricks (network, credentials).  | Agree how we connect with Abdullahi early, and test M1-4 on a few rows before Gold is complete. |
| Scanned (image-only) PDFs give no text with `pypdf`.                           | Ask for a text-based PDF in the MVP; OCR is in Phase 2.                                                                                                     |
| The redesign (M6) moved all page code from `app.py` to `search.py`, so UI branches started on the old `app.py` conflict with it. | Merge M6 (M6-6) before more UI work, and rebase open UI branches onto it; port their changes into `search.py`. |
| Scope creep on Day 4.                                                          | Only P1 tasks after all P0s are green at the Day 3 checkpoint.                                                                                                    |
