# Analysta backend

FastAPI + PostgreSQL + Celery/Redis backend for Analysta. This is what a real
deployment needs behind the frontend prototype: real accounts, a database,
async file processing, and an Anthropic API key that never touches the browser.

## Architecture

```
Client ──▶ FastAPI (app/main.py)
              │
              ├─▶ PostgreSQL   (users, datasets, profiles, insights)
              │
              └─▶ Celery task queued via Redis
                        │
                        ├─▶ worker: pandas profiling (app/tasks.py, app/profiling.py)
                        └─▶ worker: Claude API call for insights (app/ai_insights.py)
```

Uploads are processed **off the request path**. `POST /datasets` saves the
file and returns immediately with `status: "pending"`; a Celery worker picks
it up, profiles it, and flips the status to `"ready"` (or `"failed"`). The
client polls `GET /datasets/{id}` (or `GET /datasets`) to see when it's done.
Insight generation works the same way via `insights_status`.

## Run it

**With Docker (recommended):**

```bash
cp .env.example .env   # then fill in ANTHROPIC_API_KEY and JWT_SECRET
docker compose up --build
```

API is at `http://localhost:8000`, docs at `http://localhost:8000/docs`.

**Without Docker:**

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# You'll need Postgres and Redis running locally, matching the URLs in .env
uvicorn app.main:app --reload            # terminal 1
celery -A app.celery_app worker --loglevel=info   # terminal 2
```

## API summary

| Method | Path                          | Auth | Purpose                                |
|--------|-------------------------------|------|-----------------------------------------|
| POST   | `/auth/register`              | no   | Create an account, returns a JWT        |
| POST   | `/auth/login`                 | no   | Log in, returns a JWT                   |
| GET    | `/auth/me`                    | yes  | Current user                            |
| POST   | `/datasets`                   | yes  | Upload a CSV/XLSX, queues processing    |
| GET    | `/datasets`                   | yes  | List your datasets                      |
| GET    | `/datasets/{id}`               | yes  | Full detail incl. profile + insights    |
| DELETE | `/datasets/{id}`               | yes  | Delete a dataset and its file           |
| POST   | `/datasets/{id}/insights`      | yes  | Queue AI insight generation             |
| POST   | `/datasets/{id}/share`         | yes  | Create/fetch a share code               |
| GET    | `/share/{code}`                | no   | Public read-only view of a dataset      |
| GET    | `/billing/plans`               | no   | List plan tiers                         |
| POST   | `/billing/upgrade`             | yes  | Mock plan change (see note below)       |

Interactive docs (Swagger) are auto-generated at `/docs` once the server is running.

## What's mocked vs. real

- **Real:** auth (JWT + bcrypt), Postgres persistence, async file processing
  via Celery, server-side Anthropic API calls, share-code lookups.
- **Mocked:** billing. `POST /billing/upgrade` just writes the plan to the
  database — no Stripe integration. `app/routers/billing.py` has a comment
  outlining exactly what to add (Checkout Session + webhook handler).
- **Simplified:** local disk storage instead of S3 (`app/storage.py` is a
  small, swappable module), and `Base.metadata.create_all` on startup instead
  of Alembic migrations — fine for getting started, but set up Alembic
  before you have real user data you can't afford to lose.

## Connecting the frontend

The frontend prototype (`analysta.jsx`) currently talks directly to
`window.storage` and the Claude API from the browser — that only works
inside the Claude.ai artifact sandbox. To point a real frontend at this
backend, replace those calls with `fetch` calls to these endpoints, store the
JWT (e.g. in memory + an httpOnly cookie, not localStorage), and switch
"generate insights" from a direct API call to `POST /datasets/{id}/insights`
followed by polling.

## Scaling notes

- Large files: `pandas.read_csv`/`read_excel` load the whole file into
  memory. For very large uploads, switch to chunked reading or a tool like
  Polars, and consider capping upload size more aggressively.
- Multiple workers: `docker-compose up --scale worker=3` to parallelize
  processing.
- Rate limits: the Anthropic API call in `app/ai_insights.py` has no retry/
  backoff logic yet — add one before relying on it at volume.
