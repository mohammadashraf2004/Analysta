# Analysta Backend

**FastAPI + PostgreSQL + Celery/Redis backend for Analysta, an AI-powered data analysis platform.**

Analysta allows users to upload CSV/XLSX datasets, automatically profile their data, and generate AI-powered insights using Anthropic Claude.

The backend provides authentication, dataset management, asynchronous processing, AI insight generation, and dataset sharing through a REST API.

## Architecture

```text
Client
  │
  ▼
FastAPI
  │
  ├── PostgreSQL
  │     └── Users, datasets, profiles, insights
  │
  └── Redis
        │
        ▼
      Celery Worker
        │
        ├── Pandas → Data Profiling
        │
        └── Claude API → AI Insights
```

Long-running operations are processed asynchronously using **Celery + Redis**, keeping API requests fast and responsive.

### Dataset Processing

```text
Upload Dataset
      ↓
POST /datasets
      ↓
Save File + Queue Task
      ↓
Return "pending"
      ↓
Celery Worker
      ↓
Pandas Profiling
      ↓
Update Database
      ↓
"ready" / "failed"
```

### AI Insight Generation

```text
POST /datasets/{id}/insights
          ↓
      Celery Task
          ↓
  Dataset Profile
          ↓
    Claude API
          ↓
   Generated Insights
          ↓
      PostgreSQL
```

## Features

* 🔐 JWT authentication with bcrypt password hashing
* 👤 User accounts and protected resources
* 📊 CSV/XLSX dataset uploads
* 🧮 Automated data profiling using Pandas
* 🤖 AI-powered insights using Anthropic Claude
* ⚡ Asynchronous processing with Celery
* 🔄 Redis task queue
* 🗄️ PostgreSQL persistence
* 🔗 Public read-only dataset sharing
* 🐳 Docker & Docker Compose
* 📚 Interactive Swagger/OpenAPI documentation
* 📈 Scalable worker-based architecture

## API

### Authentication

| Method | Endpoint         | Auth | Description           |
| ------ | ---------------- | ---- | --------------------- |
| POST   | `/auth/register` | No   | Create an account     |
| POST   | `/auth/login`    | No   | Login and receive JWT |
| GET    | `/auth/me`       | Yes  | Get current user      |

### Datasets

| Method | Endpoint                  | Auth | Description                 |
| ------ | ------------------------- | ---- | --------------------------- |
| POST   | `/datasets`               | Yes  | Upload CSV/XLSX             |
| GET    | `/datasets`               | Yes  | List user datasets          |
| GET    | `/datasets/{id}`          | Yes  | Dataset details and results |
| DELETE | `/datasets/{id}`          | Yes  | Delete dataset              |
| POST   | `/datasets/{id}/insights` | Yes  | Generate AI insights        |
| POST   | `/datasets/{id}/share`    | Yes  | Create/fetch share code     |

### Sharing & Billing

| Method | Endpoint           | Auth | Description          |
| ------ | ------------------ | ---- | -------------------- |
| GET    | `/share/{code}`    | No   | Public dataset view  |
| GET    | `/billing/plans`   | No   | List plans           |
| POST   | `/billing/upgrade` | Yes  | Change plan (mocked) |

## Tech Stack

**Backend**

* Python
* FastAPI
* SQLAlchemy
* PostgreSQL

**AI & Data**

* Pandas
* Anthropic Claude API

**Background Processing**

* Celery
* Redis

**Security**

* JWT
* bcrypt
* Environment-based secrets

**Infrastructure**

* Docker
* Docker Compose

## Getting Started

### Docker — Recommended

```bash
cp .env.example .env
```

Add your configuration:

```env
ANTHROPIC_API_KEY=your_api_key
JWT_SECRET=your_secret
```

Start the application:

```bash
docker compose up --build
```

API:

```text
http://localhost:8000
```

Swagger documentation:

```text
http://localhost:8000/docs
```

### Without Docker

```bash
python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

uvicorn app.main:app --reload
```

In another terminal:

```bash
celery -A app.celery_app worker --loglevel=info
```

PostgreSQL and Redis must be running locally.

## Security

The Anthropic API key is handled **server-side** and never exposed to the browser.

The API uses JWT authentication and bcrypt password hashing, with protected user-specific dataset endpoints.

## Scaling

Celery workers can be scaled independently:

```bash
docker compose up --scale worker=3
```

For larger datasets and production workloads, the system can be extended with:

* S3/object storage
* Chunked dataset processing
* Polars
* Alembic migrations
* API rate limiting
* Celery retries and exponential backoff
* Production monitoring

## Current Limitations

* Billing is currently mocked; no payment provider is integrated.
* Files currently use local storage instead of S3.
* Database initialization currently uses `create_all()` instead of Alembic migrations.
* Pandas loads datasets into memory, so very large files require further optimization.
* Claude API calls need production-grade retry/backoff handling.

## Project Goal

Analysta demonstrates how to build a modern AI application by combining **LLMs, data analysis, REST APIs, databases, asynchronous processing, authentication, and containerization** into a single backend system.
