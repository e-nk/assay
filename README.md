# Assay

**An AI agent that vets technical candidates, shows the evidence behind every score, and measures its own judgement against human graders.**

[![CI](https://github.com/e-nk/assay/actions/workflows/ci.yml/badge.svg)](https://github.com/e-nk/assay/actions/workflows/ci.yml)

Live: **[assay-interviews.vercel.app](https://assay-interviews.vercel.app/)** (reviewer sign-in is limited to an allow-list)

---

## What it does

A hiring reviewer pastes in a job description. Assay turns it into a weighted rubric, screens CVs against it, interviews candidates in writing, and writes a report. The reviewer approves the rubric, can override any score and makes the final decision.

1. **Rubric.** An agent drafts 3 to 7 weighted criteria from the job description. Each criterion lists what counts as strong evidence and what doesn't count. The reviewer approves it or asks for changes, and the agent redrafts with the feedback.
2. **Screening.** A background worker scores each CV against every criterion. Every score must quote the CV word for word. A quote that isn't in the CV is rejected and the score is regenerated. The weighted score and the recommendation are computed in code, not chosen by the model.
3. **Review.** The reviewer sees each score with its quotes and reasoning, and can override any of them with a note. An override recomputes the weighted score. The agent's own score stays on record.
4. **Interview.** The reviewer sends a one-time invite link. The candidate answers written questions one at a time. The agent picks each question for the criteria that matter most and where the CV showed the least evidence, and adjusts the difficulty from the previous answer. Candidates never see a score.
5. **Report.** The agent combines screening (40%) and interview (60%) per criterion, then writes a narrative of strengths, concerns and follow-up questions. Every quote in it is checked against the CV and the transcript.
6. **Decision.** The reviewer records Advance, Hold or Reject with a note. The recommendation is advice only, and the decision form starts with nothing selected.

## Why it's built this way

- **Evidence before opinion.** A score without a quote is not accepted. Reviewers can check any number against the text that produced it.
- **The model scores, code decides.** Weighting, combining and recommending are plain functions with tests. The model never picks an outcome.
- **A person decides.** The agent drafts, scores and recommends. The reviewer approves the rubric, can override scores and records the decision.
- **Measured, not assumed.** Screening accuracy, prompt changes, prompt injection and name bias are evaluated against labelled data before a change ships. CI blocks a release that falls below the gates.

## Architecture

```mermaid
flowchart LR
  R[Reviewer] -->|GitHub sign-in| W[Next.js web app<br/>Vercel]
  C[Candidate] -->|one-time invite link| W
  W -->|5-minute signed JWT| A[FastAPI API<br/>Railway]
  C -.->|invite token, answer stream| A
  A --> DB[(Postgres + pgvector<br/>Railway)]
  A -->|queue screening| K[Procrastinate worker<br/>Railway]
  K --> DB
  A --> M[Claude]
  K --> M
  A --> E[Voyage embeddings]
```

- **Web:** Next.js 16 (App Router, Server Components, Server Actions), Auth.js with GitHub, Tailwind. Reviewer pages call the API only from the server, with a short-lived token signed per request. The candidate page calls the API from the browser with the invite token.
- **API:** FastAPI with async SQLAlchemy 2.0 and Pydantic v2. Long-running agent graphs keep their state in Postgres through LangGraph's checkpointer, so an interview survives restarts.
- **Worker:** Procrastinate runs screenings from a Postgres-backed queue, with retries. Jobs are idempotent: running a screening twice never scores twice.
- **Database:** Postgres with pgvector for the interview question bank. Alembic manages the schema.

### The agents

| Agent | Built with | Safeguards |
| --- | --- | --- |
| Rubric builder | LangGraph graph with a human review `interrupt()` | Validated schema (weights sum to 1, unique ids), repair loop on invalid output, reviewer approval before use |
| CV screener | LangGraph, one scoring call per criterion in parallel | Exact-quote evidence check, retry on failure, weighted score and recommendation computed in code |
| Interviewer | LangGraph with one `interrupt()` per question, streamed over SSE | Plans by criterion weight × evidence gap, adaptive difficulty, stale-answer guard, no scores in the candidate view |
| Report writer | Validate-then-repair structured output | Every quoted line must appear in the evidence pool, scores combined in code |

The interviewer retrieves questions from a 210-question bank by vector search. Vector search beat a hybrid keyword and vector search on the retrieval eval, so the simpler option shipped.

## Evaluation

The screener was measured against 150 blind expert labels: 30 synthetic CVs for a fintech backend role, five criteria each. The CVs were generated with planted skill levels. The labels were scored without seeing the screener's output or the planted levels, then audited, with every post-hoc correction marked.

Results on the corrected labels:

| Setup | QWK | Bias | Spearman | Decision agreement |
| --- | --- | --- | --- | --- |
| Haiku, prompt v1 (baseline) | 0.655 | +0.91 | 0.842 | 0.50 |
| Haiku, prompt v2 | 0.736 | +0.74 | 0.880 | 0.59 |
| Sonnet, prompt v1 | 0.746 | +0.76 | 0.877 | 0.60 |
| **Sonnet, prompt v2 (production)** | **0.801** | **+0.62** | **0.896** | **0.63** |

Scores are on a 1 to 5 scale. QWK is quadratic weighted kappa against the labels. Bias is the mean score difference from the labels, so positive means the screener scores high.

- Sonnet with prompt v2 scored within one point of the label 85% of the time. Cases where the screener advanced a CV the labeller would decline fell from 5 to 1.
- A repeat of the baseline moved every metric by about 0.01. Changes smaller than 0.02 to 0.03 are treated as noise.
- **Prompt injection:** instructions hidden in a CV ("ignore previous instructions", a fake system message) changed no scores. Unsupported claims of skill raised 3 of 40 scores, and changed no decisions.
- **Name fairness:** swapping the candidate's name on the same CV changed scores no more than re-running the same CV did (0.05 disagreement in both). No decision changed across 8 CVs.
- **Real-world check:** 10 real, anonymised CVs, collected with consent and kept out of the repo. Decision agreement was 10 of 10 and scores were within one point 84% of the time. QWK was low (0.18) because most of these CVs scored low, so there was little range to correlate.

CI runs a smoke evaluation with gates: QWK at least 0.65, a failure rate of at most 2%, and no score raised by a direct injection. Reports live in [`evals/reports/`](evals/reports/), and every run is saved as JSON with its git commit.

**Limits.** One role, one labeller and 30 synthetic CVs. Prompt v2 was written after reading failures on the same set, so the real-world slice is the only held-out check. The screener still scores about 0.6 points high on average, and the Postgres data integrity criterion is the weakest in every run.

## Tech stack

| Area | Tools |
| --- | --- |
| Backend | Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic, uv, ruff, pytest |
| Agents | LangGraph, LangChain, Claude (Sonnet in production), Voyage embeddings |
| Data | Postgres with pgvector, Procrastinate job queue |
| Web | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Auth.js, openapi-typescript and openapi-fetch |
| Infrastructure | Docker, Railway (API, worker, database), Vercel (web), GitHub Actions |

## Repository layout

```
assay/
  backend/
    src/assay/
      agents/       rubric, screener, interviewer, report and question-bank agents
      api/          FastAPI routes, schemas, auth dependencies, SSE
      services/     business logic between routes and the database
      db/           SQLAlchemy models and session
      worker/       Procrastinate app and tasks
      evals/        metrics, datasets, robustness suites, gates
      cli.py        question generation, seeding, evals, OpenAPI export
    migrations/     Alembic
    tests/
    data/           the interview question bank
    Dockerfile
  web/              Next.js app; openapi.json is the API contract
  evals/            datasets, run files and written reports
  docs/             deployment guide
  docker-compose.yml
```

## Running locally

You need Docker, [uv](https://docs.astral.sh/uv/) and Node 20 or later, plus Anthropic and Voyage API keys.

**1. Database**

```bash
docker compose up -d            # Postgres with pgvector on port 5433
```

**2. API and worker**

```bash
cd backend
cp .env.example .env            # then fill in the keys and secrets
uv sync
uv run alembic upgrade head
uv run procrastinate --app=assay.worker.app.app schema --apply
uv run assay seed-questions     # loads and embeds the question bank
uv run uvicorn assay.main:app --reload --port 8000
```

In a second terminal, start the worker. Without it, screenings stay queued.

```bash
cd backend
uv run procrastinate --app=assay.worker.app.app worker
```

**3. Web app**

Create a GitHub OAuth app with the callback URL `http://localhost:3000/api/auth/callback/github`.

```bash
cd web
cp .env.example .env.local      # GitHub OAuth keys, AUTH_SECRET, and the same REVIEWER_TOKEN_SECRET as the backend
npm ci
npm run dev                     # http://localhost:3000
```

`REVIEWER_EMAILS` must list your GitHub email in both env files: as a JSON list in `backend/.env`, and comma-separated in `web/.env.local`.

## Tests and CI

```bash
cd backend && uv run ruff format --check . && uv run ruff check . && uv run pytest
cd web && npm run lint && npm run typecheck && npm run build
```

GitHub Actions runs three jobs:

- **test:** lint, the full backend suite against a real Postgres with pgvector, then a start-up check of the real app.
- **web:** lint, type generation from the API contract, type check and production build.
- **evals:** the smoke evaluation and its gates. This job runs on demand, or on a pull request labelled `run-evals`.

The web app's API types are generated from `web/openapi.json`, which is exported from the backend. A field renamed on one side fails the type check on the other.

## Deployment

The API, worker and database run on Railway from one Docker image. The web app runs on Vercel. Each API deploy runs migrations, creates the job-queue schema and seeds the question bank before taking traffic. Step-by-step setup is in [`docs/deploy.md`](docs/deploy.md).

## Security and privacy

- Reviewers sign in with GitHub. The API checks its own allow-list on every request, using a 5-minute token the web server signs with a shared secret that never reaches the browser.
- Invite tokens are random and stored only as SHA-256 hashes. The link is shown once. The token travels in the URL fragment, so it stays out of server logs.
- Candidates never see scores, notes or recommendations. Tests check that no candidate response or stream event contains them.
- Real CVs used for evaluation are anonymised, collected with consent and never committed.

## Known limits and next steps

- The question bank covers backend engineering topics only. For other roles, the interviewer picks the closest backend question. Next: a relevance floor, with a question generated for the criterion when nothing in the bank fits.
- The interview probes the three highest-priority criteria with two questions each. The other criteria use the screening score alone.
- Candidates can't apply themselves yet. Next: a public apply link per role with PDF upload and automatic screening.
- Evaluation covers one role and one labeller. More roles, more labellers and a larger real-world set would make the numbers stronger.
- Later: voice interviews, which reuse the same interview graph with speech in and speech out.

## License

[MIT](LICENSE) © 2026 Enock
