# Job Matching Platform — User Stories

The project is a job-matching platform connecting job seekers, employers, and potentially Arbetsförmedlingen analysts to one platform.

The platform has three different perspectives, which we're calling **Lenses**. The important idea is that all three lenses use information from the same platform, but each user interacts with it differently.

The user stories use the standard Agile format:

> As a **[user]**, I want to **[perform an action]**, so that **[I achieve a benefit]**.

MVP requirements are separated from future features, since the team has limited time.

---

## 1. Platform Overview

| Lens | User Role | Main Purpose | Priority / Focus |
|---|---|---|---|
| Lens 1 | Job Seeker (Arbetssökande) | Upload a CV and discover relevant jobs | ✅ Already implemented |
| Lens 2 | Employer (Arbetsgivare) | Find, compare, and evaluate suitable candidates | 🔴 Main development focus |
| Lens 3 | Data Analyst (Arbetsförmedlingen) | Analyse recruitment patterns, matches, and hiring statistics | 🟡 Optional / Future development |

### The connection between the three lenses

```
Job Seeker → Job Matching Platform ← Employer
```

Both interact with the matching functionality, but from opposite perspectives.

- The **job seeker** asks: *"Which jobs match my qualifications?"*
- The **employer** asks: *"Which candidates match my job requirements?"*
- The **analyst** asks: *"What can we learn from the matching and recruitment activity?"*

This gives the project a coherent business purpose.

---

## 2. Lens 1 — Job Seeker (Arbetssökande)

**Goal:** Help job seekers discover relevant employment opportunities based on their skills and experience.

According to the whiteboard plan, this lens uses the Arbetsförmedlingen API and JobTech taxonomy.

### User Stories

| ID | User Story | Priority | Status |
|---|---|---|---|
| JS-01 | As a job seeker, I want to upload my CV so that the platform can identify my qualifications and experience. | Must Have | Implemented |
| JS-02 | As a job seeker, I want the system to automatically extract skills and experience from my CV so that I don't need to enter everything manually. | Must Have | Implemented |
| JS-03 | As a job seeker, I want to receive relevant job recommendations from Arbetsförmedlingen so that I can discover suitable positions. | Must Have | Implemented |
| JS-04 | As a job seeker, I want to see how well my skills match a job description so that I understand whether the position suits my profile. | Must Have | Verify?? |
| JS-05 | As a job seeker, I want to understand which required skills I am missing so that I can identify areas for improvement. | Should Have | Planned?? |
| JS-06 | As a job seeker, I want my personal information to be protected before my CV is processed by external AI services so that my privacy is respected. | Must Have | Planned / Verify |

### Example scenario

A job seeker uploads a CV containing:

- **Skills:** Python, SQL, Azure, Power BI
- **Experience:** 2 years in data analytics

The platform extracts these skills and compares them with available job advertisements. It returns:

| Job Title | Matching Result |
|---|---|
| Junior Data Engineer | High match |
| Data Analyst | High match |
| Senior ML Engineer | Lower match |

> These are illustrative results; the actual matching depends on the implemented algorithm.

**Business value:** Job seekers spend less time searching through irrelevant advertisements.

---

## 3. Lens 2 — Employer (Arbetsgivare)

> ⭐ This should be the main focus of the MVP.

The whiteboard suggests several employer functions:

- Reviewing CVs from applicants.
- Comparing CVs with job requirements.
- Identifying relevant skills.
- Finding suitable candidates.
- Giving fair comparison between two identical CVs.

These are organised into two main epics.

### Epic 2.1 — Candidate Discovery and Matching

**Goal:** Help employers identify candidates whose skills and experience match a job opening.

| ID | User Story | Priority |
|---|---|---|
| EMP-01 | As an employer, I want to create or select a job vacancy so that I can search for candidates who match its requirements. | Must Have |
| EMP-02 | As an employer, I want to see candidates who have applied for my vacancy so that I can review their qualifications. | Must Have |
| EMP-03 | As an employer, I want the platform to compare candidates' extracted skills with job requirements so that I can identify relevant matches. | Must Have |
| EMP-04 | As an employer, I want to see a candidate's matching score and the skills supporting it so that I can understand the recommendation. | Must Have |
| EMP-05 | As an employer, I want to filter candidates by relevant skills and experience so that I can focus on candidates meeting specific job requirements. | Should Have |

#### Example scenario

An employer is looking for a **Data Engineer**. Job requirements:

- Python
- SQL
- Azure
- Databricks
- 2+ years of experience

The platform displays candidates alongside their relevant qualifications.

| Candidate | Relevant Skills | Missing Skills |
|---|---|---|
| Candidate A | Python, SQL, Azure | Databricks |
| Candidate B | Python, SQL, Databricks | Azure |
| Candidate C | Python, SQL, Azure, Databricks | None identified |

The employer can review the evidence rather than relying exclusively on a score.

**Business value:** Employers can evaluate relevant qualifications more efficiently.

### Epic 2.2 — Candidate Comparison

This is potentially one of the most interesting features in the second lens. Instead of requiring employers to open ten CVs individually, the platform allows them to compare candidates against the same job requirements.

| ID | User Story | Priority |
|---|---|---|
| EMP-06 | As an employer, I want to select two candidates and compare their qualifications side by side so that I can understand their differences. | Must Have |
| EMP-07 | As an employer, I want to see which job requirements each candidate meets so that I can make a more informed decision. | Must Have |
| EMP-08 | As an employer, I want to create a shortlist of candidates so that I can organise the next steps of recruitment. | Should Have |
| EMP-09 | As an employer, I want candidate profiles to be anonymised during initial screening so that I can focus on job-relevant qualifications. | Should Have |
| EMP-10 | As an employer, I want an AI assistant to explain the skill differences between candidates so that I can understand the comparison without manually reviewing every CV. | Could Have |

#### Example: Comparing two candidates

**Job:** Data Engineer

| Requirement | Candidate A | Candidate B |
|---|---|---|
| Python | ✅ | ✅ |
| SQL | ✅ | ✅ |
| Azure | ✅ | ❌ |
| Databricks | ❌ | ✅ |
| Power BI | ✅ | ✅ |
| Experience | 3 years | 4 years |

The system could then explain:

> "Both candidates meet the Python and SQL requirements. Candidate A has Azure experience, while Candidate B has Databricks experience. Candidate B also reports one additional year of experience."

The AI should explain the documented qualifications, **not** automatically decide which candidate should be hired.

### What makes Lens 2 particularly interesting?

CV feature extraction and job matching already exist in Lens 1. Lens 2 can reuse the same backend logic but reverse the direction of the matching process:

```
Lens 1:  CV               → Extract skills          → Match with jobs
Lens 2:  Job requirements → Extract required skills → Match with candidates
```

This means we don't need to build a completely separate technical solution for employers. We reuse the data engineering pipeline and matching functionality, adding an employer interface and candidate comparison. That is a major advantage for the timeframe.

---

## 4. Lens 3 — Data Analyst (Arbetsförmedlingen)

> 🟡 Optional: implement if time allows.

This lens focuses on labour-market analysis rather than individual recruitment. The whiteboard mentions:

- A dashboard for analysts.
- The ability to query a CV database.
- Data modelling.
- Statistics on matching and recruitment activity.

This is where experience with SQL, data modelling, data warehouses, and Power BI becomes particularly valuable.

### Epic 3.1 — Recruitment Analytics

**Goal:** Help analysts understand how people and jobs are being matched through the platform.

| ID | User Story | Priority |
|---|---|---|
| AN-01 | As a data analyst, I want to see the total number of job seekers registered on the platform so that I can understand platform activity. | Could Have |
| AN-02 | As a data analyst, I want to see how many job seekers have been matched with vacancies so that I can evaluate matching activity. | Could Have |
| AN-03 | As a data analyst, I want to analyse which occupations receive the most matches so that I can identify recruitment patterns. | Could Have |
| AN-04 | As a data analyst, I want to see how many candidates have been hired through the platform so that I can measure recruitment outcomes. | Could Have |
| AN-05 | As a data analyst, I want to compare hiring outcomes between demographic groups, where appropriate data is lawfully available, so that I can investigate possible differences. | Could Have |
| AN-06 | As a data analyst, I want to identify the most frequently requested skills across job advertisements so that I can understand labour-market demand. | Could Have |
| AN-07 | As a data analyst, I want to filter results by occupation, location, and time period so that I can investigate specific recruitment trends. | Could Have |

> **Important data limitation:** Arbetsförmedlingen's job advertisements alone cannot tell you whether someone was hired. To calculate hires, the platform must record confirmed hiring outcomes or receive that information from another authorised source.
>
> Similarly, analysing hiring outcomes by gender requires reliable, appropriately collected demographic data. Gender should not be inferred from names or CV content.

### Epic 3.2 — AI-Powered Data Analyst

This is where we could introduce an AI agent that interacts with the analytical database.

| ID | User Story | Priority |
|---|---|---|
| AN-08 | As a data analyst, I want to ask questions about recruitment statistics in natural language so that I can retrieve information without writing SQL. | Could Have |
| AN-09 | As a data analyst, I want the AI agent to summarise recruitment trends so that I can identify interesting patterns. | Could Have |
| AN-10 | As a data analyst, I want the AI agent to explain the metrics behind its answers so that I can verify the results. | Could Have |

#### Example questions

An analyst could ask:

- *"How many Data Engineer candidates were matched in September?"* — The agent queries the analytical database and returns the actual number.
- *"Which skills were most frequently required in Stockholm?"* — The agent analyses job advertisement data.
- *"How many women and men were hired for IT roles this year?"* — The agent could answer this only if reliable, authorised hiring and demographic data exists. Otherwise, it should explain that the required information is unavailable.

---

## 5. Technical User Stories — Data Engineering

These are particularly important for the final project. They are not traditional end-user stories, but they describe the technical capabilities needed to support the platform.

The whiteboard explicitly mentions an Azure pipeline, Kaggle data, Databricks Bronze and Silver layers, and cleaning.

| ID | Technical User Story | Priority |
|---|---|---|
| DE-01 | As a data engineer, I want to ingest job advertisements from Arbetsförmedlingen's API so that the platform has relevant job data. | Must Have |
| DE-02 | As a data engineer, I want to ingest the selected Kaggle dataset into a Bronze layer so that the original data is preserved. | Must Have |
| DE-03 | As a data engineer, I want to clean and standardise CV and job data in a Silver layer so that the matching system receives consistent information. | Must Have |
| DE-04 | As a data engineer, I want to extract and standardise skills using JobTech taxonomy so that CVs and job descriptions can be compared consistently. | Must Have |
| DE-05 | As a data engineer, I want to create structured SQL tables for candidates, vacancies, skills, and matches so that the platform can support both job-seeker and employer functionality. | Must Have |
| DE-06 | As a data engineer, I want to record matching events and their timestamps so that platform performance can be analysed later. | Should Have |
| DE-07 | As a data engineer, I want to create Gold-layer analytical tables so that dashboards and the AI analyst can query business-ready data. | Could Have |
| DE-08 | As a data engineer, I want to validate the incoming data and track transformation errors so that the platform produces reliable results. | Should Have |

> **Architectural note:** The whiteboard mentions Kaggle data, while the job data comes from Arbetsförmedlingen. Treat them as separate potential sources until the team confirms exactly what the Kaggle dataset contains.

---

## 6. Platform Security and Access Control

Since the platform has different roles, it includes a small set of access-control stories.

| ID | User Story | Priority |
|---|---|---|
| SEC-01 | As a job seeker, I want to control whether my profile is available to employers so that I can manage my visibility. | Must Have |
| SEC-02 | As an employer, I want to access only candidates who have applied to my vacancies or otherwise authorised sharing so that candidate information remains protected. | Must Have |
| SEC-03 | As a platform administrator, I want to assign roles to users so that each person receives the appropriate access permissions. | Must Have |
| SEC-04 | As a job seeker, I want sensitive personal information removed or protected before CV content is sent to an external AI model so that unnecessary personal data is not exposed. | Must Have |
| SEC-05 | As an analyst, I want to access aggregated recruitment statistics without seeing identifiable candidate information so that I can analyse trends while respecting privacy. | Could Have |

For the demonstration, role-based access can be implemented with predefined test accounts. The important part is that the **backend enforces the restrictions**, rather than simply hiding UI elements.

---

## 7. Recommended MVP Scope

Since Lens 1 is already implemented, prioritise Lens 2 and the integration between the two lenses.

### MVP — Must Have

| Component | Deliverable |
|---|---|
| Lens 1 | Existing CV upload, skill extraction and job matching |
| Lens 2 | Employer sees candidates associated with a vacancy |
| Lens 2 | Candidate-to-job skills matching |
| Lens 2 | Side-by-side comparison of two candidates |
| Backend | Shared, structured candidate/job/skill data |
| Data Engineering | Python + SQL transformation pipeline |
| Privacy | Protect personal information sent to AI services |
| Access | Separate job-seeker and employer permissions |

### Phase 2 — Should Have

Add candidate shortlisting, explanations of missing skills, and anonymised initial CV screening.

### Phase 3 — Could Have

Introduce Lens 3 with SQL-based analytics, recruitment dashboards and a natural-language AI analyst.

---

## 8. The Most Important Decision Before Implementation

The whiteboard describes a platform connecting job seekers and employers, but there is one essential workflow decision that will affect the database:

> **How does an employer gain access to a candidate?**

Recommended simple model:

1. A job seeker uploads a CV and receives matching jobs.
2. The job seeker expresses interest in a vacancy or submits an application through the platform.
3. The employer sees the applicants associated with that vacancy.
4. The employer reviews anonymised qualifications and compares candidates.
5. The employer can shortlist candidates and update their application status.

This introduces an important table, `fact_application`:

| Application_ID | Candidate_ID | Job_ID | Application_Date | Status |
|---|---|---|---|---|
| 1001 | 12 | 201 | 2026-10-01 | Applied |
| 1002 | 18 | 201 | 2026-10-02 | Shortlisted |
| 1003 | 25 | 2022 | 2026-10-03 | Hired |

> The records above are illustrative.

This table would connect all three lenses:

- **Job seeker:** Which jobs have I applied for?
- **Employer:** Who has applied for my vacancy?
- **Analyst:** How many applications, matches, shortlists and confirmed hires occurred?

Note that a match is not an application, and an application is not a hire. Recording these as separate events will make Lens 3's statistics much more reliable.

---

## Final Recommendation

The project's three lenses:

| Lens | Name | Description |
|---|---|---|
| Lens 1 | **Discover Opportunities** | Helping job seekers find suitable jobs based on their skills and experience. |
| Lens 2 | **Discover Talent** | Helping employers evaluate and compare applicants based on relevant qualifications. |
| Lens 3 | **Discover Insights** | Helping analysts understand matching activity, skills demand and recruitment outcomes through statistical analysis and AI-powered reporting. |

The strongest architectural advantage is that **one shared data pipeline supports three different business perspectives**.

For the final presentation, concentrate on completing the **Lens 1 → Lens 2 journey**. Lens 3 can then be presented as a credible extension of data the platform is already collecting, rather than an entirely separate product.
