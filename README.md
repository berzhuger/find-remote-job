# Dream Job Finder

A self-hosted job scraper and tracker for remote developers.
Aggregates listings from **RemoteOK**, **Remotive**, **We Work Remotely**, **LinkedIn**, and **Indeed**.
Automatically filters for Brazil-friendly positions and ranks results by how well they match your tech stack.

---

## Features

- One-click scrape across 5 job sources
- Brazil-friendly detection — rejects "US only", "must be authorized to work in the US", etc.
- Relevance scoring — jobs matching your keywords appear first
- Track status per job: **Applied**, **Visited**, **Irrelevant**
- Filters: keyword search, source, BR-friendly, applied only, hide irrelevant
- Persistent SQLite — your status flags survive re-scrapes

---

## Requirements

| Tool | Minimum version |
|------|----------------|
| Python | 3.10 |
| Node.js | 18 |
| pip | any recent |

---

## Installation

### 1. Get the project

```bash
git clone git@github.com:berzhuger/find-remote-job.git
cd find-remote-job
```

### 2. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Running

### Option A — Bash / Git Bash (recommended)

```bash
./dev.sh
```

Both servers start in the same terminal. Press `Ctrl+C` to stop both.

### Option B — Windows Explorer

Double-click **`dev.bat`** — opens two separate console windows, one per server.

Then open **http://localhost:5173** and click **↻ Refresh Jobs** to run the first scrape.

> **Note:** LinkedIn and Indeed searches can take up to 60 seconds.
> The scraping banner at the top shows which source is currently being fetched.

---

## Project structure

```
find-my-dream-job/
├── backend/
│   ├── main.py                  # FastAPI app + REST endpoints
│   ├── database.py              # SQLite — jobs + status flags
│   ├── filters.py               # Brazil-friendly detection + relevance scoring  ← customize here
│   └── scrapers/
│       ├── remoteok.py          # RemoteOK public API
│       ├── remotive.py          # Remotive public API
│       ├── weworkremotely.py    # We Work Remotely RSS
│       └── jobspy_scraper.py    # LinkedIn + Indeed via jobspy2  ← search terms here
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── components/
│           ├── JobCard.jsx          # Job card with Apply / Applied / Irrelevant actions
│           ├── Filters.jsx          # Filter sidebar
│           └── ScrapingBanner.jsx   # Animated scraping progress bar
├── dev.sh           # Start both servers (bash)
├── dev.bat          # Start both servers (Windows)
└── requirements.txt
```

---

## Customizing for your tech stack

There are two places to change: the **relevance signals** in `backend/filters.py` and the **search terms** in `backend/scrapers/jobspy_scraper.py`.

### Python / Backend developer (default)

**`backend/filters.py` — `_PYTHON_SIGNALS`**

Jobs containing more of these words score higher and appear first.

```python
_PYTHON_SIGNALS = [
    "python",
    "fastapi",
    "django",
    "flask",
    "aiohttp",
    "sqlalchemy",
    "microservices",
    "micro-services",
    " api ",
    "rest api",
    "graphql",
    "backend",
    "back-end",
    "back end",
    "web developer",
    "fullstack",
    "full-stack",
    "docker",
    "kubernetes",
    "k8s",
    "aws",
    "gcp",
    "azure",
    "postgres",
    "postgresql",
    "redis",
    "celery",
    "pytest",
    "asyncio",
    "pydantic",
    "data engineer",
]
```

**`backend/scrapers/jobspy_scraper.py` — `SEARCH_TERMS`**

LinkedIn and Indeed are queried once per term.

```python
SEARCH_TERMS = [
    "python developer remote",
    "python backend remote",
    "python microservices remote",
]
```

---

### Frontend developer

Replace the two blocks above with the following.

**`backend/filters.py` — `_PYTHON_SIGNALS`**

```python
_PYTHON_SIGNALS = [
    "react",
    "vue",
    "angular",
    "svelte",
    "next.js",
    "nextjs",
    "nuxt",
    "typescript",
    "javascript",
    "frontend",
    "front-end",
    "front end",
    "css",
    "tailwind",
    "sass",
    "scss",
    "html",
    "webpack",
    "vite",
    "redux",
    "zustand",
    "graphql",
    "rest api",
    "node.js",
    "nodejs",
    "web developer",
    "ui developer",
    "jest",
    "vitest",
    "cypress",
    "playwright",
    "figma",
    "storybook",
    "spa",
    "pwa",
]
```

**`backend/scrapers/jobspy_scraper.py` — `SEARCH_TERMS`**

```python
SEARCH_TERMS = [
    "react developer remote",
    "frontend developer remote",
    "javascript typescript developer remote",
]
```

> After editing either file, restart the backend (`Ctrl+C` then `./dev.sh` again)
> and click **↻ Refresh Jobs** to re-score all jobs with the new keywords.

---

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/jobs` | List jobs with optional filters |
| `POST` | `/api/scrape` | Trigger a background scrape |
| `GET` | `/api/stats` | Counts by source / status |
| `PATCH` | `/api/jobs/{id}/status` | Set `applied` or `irrelevant` flag |
| `POST` | `/api/jobs/{id}/visit` | Mark job as visited |

Query params for `GET /api/jobs`: `brazil_friendly`, `source`, `keyword`, `hide_irrelevant`, `applied_only`, `limit`, `offset`.
