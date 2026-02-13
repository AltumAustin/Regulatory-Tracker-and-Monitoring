# Altum Legal — Regulatory Tracker & Monitoring System

A production-ready regulatory tracking and monitoring system for Altum Legal, monitoring regulatory developments across government and institutional sources relevant to **AI infrastructure** and **autonomous systems/robotics**.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Dashboard                       │
│               (Vite + TypeScript)                        │
│  Feed · Calendar · Briefings · Analytics · Sources       │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP
┌──────────────────────▼──────────────────────────────────┐
│                  FastAPI Backend                          │
│        REST API · Source Management · Briefings          │
└──────┬─────────────────┬──────────────────┬─────────────┘
       │                 │                  │
┌──────▼──────┐  ┌───────▼───────┐  ┌──────▼──────┐
│ PostgreSQL  │  │  Celery +     │  │  Claude API │
│  Database   │  │  Redis Queue  │  │ (Anthropic) │
└─────────────┘  └───────┬───────┘  └─────────────┘
                         │
               ┌─────────▼─────────┐
               │  Source Modules    │
               │  Federal Register  │
               │  Congress.gov      │
               │  Regulations.gov   │
               │  LegiScan          │
               │  SEC EDGAR         │
               │  EUR-Lex           │
               │  UK Gov            │
               │  NIST              │
               │  CourtListener     │
               │  Generic RSS       │
               └───────────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- An Anthropic API key

### Setup

1. Clone the repository and copy the environment config:

```bash
cp .env.example .env
```

2. Edit `.env` and add your API keys (at minimum `ANTHROPIC_API_KEY`).

3. Start all services:

```bash
docker compose up --build
```

4. Run database migrations and seed sample data:

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend python seed.py
```

5. Access the dashboard at **http://localhost:3000** and the API at **http://localhost:8000/docs**.

### Development (without Docker)

**Backend:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set DATABASE_URL to point to a local PostgreSQL instance
export DATABASE_URL=postgresql://altum:password@localhost:5432/regtracker
export REDIS_URL=redis://localhost:6379/0

alembic upgrade head
python seed.py
uvicorn app.main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

**Celery worker:**

```bash
cd backend
celery -A app.tasks.celery_app worker --loglevel=info
```

**Celery beat (scheduler):**

```bash
cd backend
celery -A app.tasks.celery_app beat --loglevel=info
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /api/items` | GET | List regulatory items with filtering |
| `GET /api/items/{id}` | GET | Get item details |
| `PATCH /api/items/{id}` | PATCH | Update item status/notes/score |
| `POST /api/items/manual` | POST | Create manual item entry |
| `POST /api/items/{id}/tags/{name}` | POST | Add tag to item |
| `DELETE /api/items/{id}/tags/{name}` | DELETE | Remove tag from item |
| `GET /api/sources` | GET | List source configurations |
| `PATCH /api/sources/{id}` | PATCH | Update source config |
| `POST /api/sources/{id}/fetch` | POST | Trigger manual fetch |
| `GET /api/briefings` | GET | List briefing editions |
| `POST /api/briefings` | POST | Create new briefing |
| `GET /api/briefings/{id}/html` | GET | Get briefing as HTML |
| `GET /api/briefings/{id}/markdown` | GET | Get briefing as Markdown |
| `POST /api/briefings/{id}/publish` | POST | Publish a briefing |
| `GET /api/calendar` | GET | Get upcoming key dates |
| `GET /api/analytics` | GET | Get analytics overview |
| `GET /api/health` | GET | System health check |

### Filtering Items

The `GET /api/items` endpoint supports these query parameters:

- `page`, `page_size` — Pagination
- `source` — Filter by source name
- `vertical` — Filter by primary vertical
- `urgency` — Filter by urgency level
- `status` — Filter by status (new/reviewed/flagged/archived)
- `action_type` — Filter by action type
- `min_relevance` — Minimum relevance score
- `date_from`, `date_to` — Date range filter
- `search` — Full-text search across title, summary, and analysis
- `sub_category` — Filter by sub-category

## Monitored Sources

### Federal
- **Federal Register** — Proposed rules, final rules, notices from FAA, NHTSA, OSHA, CPSC, FDA, BIS, FTC, NIST, DOD, DOE
- **Congress.gov** — Bills and resolutions with relevant keywords
- **Regulations.gov** — Open comment periods on relevant dockets
- **SEC EDGAR** — Guidance and proposed rules affecting AI/tech companies

### State
- **LegiScan** — AI and robotics bills across all 50 states (priority: CA, NY, TX, CO, IL, VA, WA)

### International
- **EUR-Lex** — EU AI Act implementing regulations and delegated acts
- **EU AI Office** — Codes of practice, standards, guidance
- **UK Government** — AI regulation updates from DSIT, ICO guidance

### Industry & Standards
- **NIST** — AI Risk Management Framework updates
- **IEEE, ISO/IEC, ASTM** — Via configurable RSS feeds

### Litigation
- **CourtListener** — AI IP cases, autonomous systems liability, enforcement actions

## Classification Pipeline

Every ingested item is analyzed by Claude (claude-sonnet-4-5-20250929):

1. **Relevance scoring** (1-10) based on alignment with AI infrastructure and autonomous systems practice areas
2. **Categorization** into verticals, sub-categories, action types, and urgency levels
3. **Impact summary** — 2-3 sentence plain-English explanation for clients
4. **Detailed analysis** — For items scoring 7+, a 200-400 word analysis suitable for client briefings

## Scheduling

| Source Type | Default Frequency |
|---|---|
| Federal Register, Congress.gov, Regulations.gov | Every 6 hours |
| State legislation (LegiScan) | Daily |
| International sources | Daily |
| Litigation (CourtListener) | Daily |
| Industry/standards bodies | Weekly |

All schedules are configurable per source via the dashboard or API.

## Testing

```bash
cd backend
pip install -r requirements.txt
pytest --cov=app tests/
```

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI routes and Pydantic schemas
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── services/      # Business logic (classification, ingestion, briefing)
│   │   ├── sources/       # Source modules (Federal Register, Congress, etc.)
│   │   ├── tasks/         # Celery tasks and scheduling
│   │   ├── utils/         # Logging, alerting utilities
│   │   ├── config.py      # Settings from environment
│   │   └── main.py        # FastAPI application
│   ├── alembic/           # Database migrations
│   ├── tests/             # Unit and integration tests
│   ├── seed.py            # Sample data seeder
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/    # Shared React components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API client
│   │   └── types/         # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```
