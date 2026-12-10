# Deploying Assay

The backend runs on Railway: a Postgres database with pgvector, an `api` service and a `worker` service. Both services build from the same `backend/Dockerfile`. The web app runs on Vercel.

Order matters: database, then api, then worker, then web, then the URLs that point at each other.

## 0. Before you start

Check that the image builds and starts locally against your Docker Postgres:

```bash
cd backend
docker build -t assay-api .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL=postgresql://assay:assay@host.docker.internal:5433/assay \
  assay-api
curl http://localhost:8000/api/health/ready     # {"status":"ready"}
```

If the build fails on the Python version, the `python:3.13.18-slim` tag is the cause. Change it to the newest `python:3.13.x-slim` that is 3.13.18 or later.

Generate the shared secret once and keep it in a password manager:

```bash
openssl rand -base64 48      # REVIEWER_TOKEN_SECRET, same value on Railway and Vercel
npx auth secret --raw        # AUTH_SECRET, Vercel only
```

## 1. Railway: database

1. Create a Railway project. Connect it to the `e-nk/assay` GitHub repo.
2. Add a pgvector Postgres from Railway's template marketplace. A `pgvector/pgvector` image is enough. The first migration runs `CREATE EXTENSION vector` for you.
3. Note the service's name, for example `pgvector`. The other services reference its `DATABASE_URL`.

## 2. Railway: api service

New service from the GitHub repo, then in its settings:

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Builder | Dockerfile (`backend/Dockerfile`) |
| Start command | leave empty (the Dockerfile's command runs uvicorn on `$PORT`) |
| Pre-deploy command | `sh scripts/release.sh` |
| Healthcheck path | `/api/health/ready` |
| Networking | Generate a public domain |
| Watch paths | `backend/**` |

The pre-deploy command applies migrations, creates the job queue schema on first deploy and seeds the question bank. Every step is safe to repeat. If it fails, Railway keeps the previous version running.

## 3. Railway: worker service

A second service from the same repo:

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Builder | Dockerfile (`backend/Dockerfile`) |
| Start command | `procrastinate --app=assay.worker.app.app worker` |
| Pre-deploy command | none (the api runs migrations) |
| Networking | no public domain |
| Watch paths | `backend/**` |

## 4. Railway: variables

Put these in Railway's shared variables, so both services get the same values. `DATABASE_URL` references the database service. Use your database service's name in place of `pgvector`. The plain `postgresql://` URL is fine: the settings add the asyncpg driver.

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | `${{pgvector.DATABASE_URL}}` |
| `ENVIRONMENT` | `production` |
| `ANTHROPIC_API_KEY` | your key |
| `AGENT_MODEL` | `claude-sonnet-5-5` |
| `STRUCTURED_OUTPUT_METHOD` | `json_schema` |
| `SCREENER_PROMPT_VERSION` | `v2` |
| `VOYAGE_API_KEY` | your key |
| `EMBEDDING_MODEL` | `voyage-4-lite` |
| `REVIEWER_TOKEN_SECRET` | the secret from step 0 |
| `REVIEWER_EMAILS` | `["you@example.com"]` (a JSON list) |
| `CORS_ORIGINS` | `["https://<your-vercel-domain>"]` (a JSON list; set after step 6) |

Deploy the api, then the worker. Check:

```bash
curl https://<api-domain>/api/health/ready       # {"status":"ready"}
```

The api's deploy log should end with `release: done` and the seed counts.

## 5. GitHub OAuth app for production

GitHub → Settings → Developer settings → OAuth Apps → New OAuth App. Keep the local app as it is.

| Field | Value |
| --- | --- |
| Homepage URL | `https://<your-vercel-domain>` |
| Authorization callback URL | `https://<your-vercel-domain>/api/auth/callback/github` |

## 6. Vercel: web

Import the repo in Vercel and set **Root Directory** to `web`. Vercel detects Next.js. Add these variables for the Production environment:

| Variable | Value |
| --- | --- |
| `API_URL` | `https://<api-domain>` |
| `NEXT_PUBLIC_API_URL` | `https://<api-domain>` |
| `AUTH_SECRET` | from step 0 |
| `AUTH_TRUST_HOST` | `true` |
| `AUTH_GITHUB_ID` | from the production OAuth app |
| `AUTH_GITHUB_SECRET` | from the production OAuth app |
| `REVIEWER_EMAILS` | `you@example.com` (comma-separated, not JSON) |
| `REVIEWER_TOKEN_SECRET` | the same value as Railway |
| `RESEND_API_KEY` | your Resend key |
| `RESEND_FROM` | `Assay <invites@your-verified-domain>` |
| `APP_URL` | `https://<your-vercel-domain>` |

`REVIEWER_EMAILS` has two formats. Railway's backend reads a JSON list. Vercel's web app reads a comma-separated list.

Deploy. Then go back to Railway and set `CORS_ORIGINS` to the Vercel domain. Redeploy the api. Without this, the candidate interview page can't reach the API from the browser.

## 7. Smoke test in production

1. Sign in with GitHub. You land on Roles.
2. Create a role. The rubric drafts in 10 to 30 seconds.
3. Approve the rubric. Add a candidate. Screen all queued. The row moves from Queued to a score once the worker picks it up.
4. Create an interview invite. Open the link in a private window and answer one question. The 07b steps tick through.
5. Check the worker's logs show the screening job completing.

## Known limits

- Vercel preview deployments get their own URLs, which aren't in the OAuth app or `CORS_ORIGINS`. Sign-in and the candidate interview page only work on the production domain.
- `/docs` (Swagger) is public in production. Every endpoint except health still needs a token.
- Railway's config-as-code files are deprecated, so these settings live in the dashboard, not in a committed file.
