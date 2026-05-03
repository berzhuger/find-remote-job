# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Self-hosted job scraper and tracker for remote developers targeting Brazil-friendly positions. It aggregates listings from RemoteOK, Remotive, We Work Remotely, LinkedIn, and Indeed, then scores and filters them by tech-stack relevance.

## Running the project

```bash
# Both servers at once (recommended)
./dev.sh          # bash / Git Bash
dev.bat           # Windows (opens two console windows)

# Or manually:
cd backend && python -m uvicorn main:app --reload --port 8000
cd frontend && npm run dev
```

- Backend: http://localhost:8000
- Frontend: http://localhost:5173

After starting, click **↻ Refresh Jobs** in the UI to trigger the first scrape. LinkedIn/Indeed can take up to 60 seconds.

## Frontend commands

```bash
cd frontend
npm run dev      # start dev server
npm run build    # production build
npm run lint     # ESLint
```

## Architecture

### Backend (Python / FastAPI)

| File | Role |
|---|---|
| `backend/main.py` | FastAPI app, all REST endpoints, scrape orchestration |
| `backend/database.py` | SQLite wrapper — `jobs.db` lives next to this file |
| `backend/filters.py` | Brazil-friendly detection + relevance scoring |
| `backend/scrapers/remoteok.py` | RemoteOK public JSON API |
| `backend/scrapers/remotive.py` | Remotive public JSON API |
| `backend/scrapers/weworkremotely.py` | We Work Remotely RSS feed |
| `backend/scrapers/jobspy_scraper.py` | LinkedIn + Indeed via `jobspy2` |

**Scrape flow:** `POST /api/scrape` starts a FastAPI `BackgroundTask`. Each scraper returns `list[dict]`. `filters.enrich()` adds `brazil_friendly` and `relevance_score` to every job. `database.upsert_jobs()` writes them to SQLite using `ON CONFLICT(url) DO UPDATE` — user status fields (`applied`, `irrelevant`, `visited`) are intentionally excluded from the update so they survive re-scrapes.

**Job deduplication:** The unique key is the job `url` column, not the `id` field. Two jobs with the same URL will merge on upsert.

**Relevance scoring:** `compute_relevance()` counts how many strings from `_PYTHON_SIGNALS` appear in the job's title + description + tags. Higher count = higher score = appears first in results.

### Frontend (React 19 + Vite 8)

| File | Role |
|---|---|
| `frontend/src/App.jsx` | Root component — all state, polling logic, optimistic updates |
| `frontend/src/api.js` | All fetch calls to `http://localhost:8000` |
| `frontend/src/components/JobCard.jsx` | Job card with Apply / Visited / Irrelevant actions |
| `frontend/src/components/Filters.jsx` | Filter sidebar |
| `frontend/src/components/ScrapingBanner.jsx` | Animated progress bar shown during scrape |

**Polling:** After triggering a scrape, the frontend polls `/api/jobs` and `/api/stats` every 6 seconds for up to 72 seconds (12 attempts).

**Optimistic updates:** Status changes (applied/irrelevant) update local state immediately, then sync to the backend asynchronously.

## Customizing for a different tech stack

Three lists in `backend/filters.py` and one in the scraper control what the tool finds:

1. **`_PYTHON_SIGNALS`**: keywords for relevance scoring — add/remove to match your stack.
2. **`_BLOCKED_COUNTRIES`**: location-only country filter — jobs whose `location` field exclusively names one of these countries (e.g. `"india"`, `"delhi, india"`) are marked `brazil_friendly=False`. A location like `"Remote - India"` is **not** blocked because it contains "remote".
3. **`backend/scrapers/jobspy_scraper.py` — `SEARCH_TERMS`**: LinkedIn and Indeed are queried once per term. `RESULTS_PER_TERM` controls how many results per search.

After editing either file, restart the backend and click **↻ Refresh Jobs** to re-score all jobs.

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/jobs` | List jobs — params: `brazil_friendly`, `source`, `keyword`, `hide_irrelevant`, `applied_only`, `limit`, `offset` |
| `POST` | `/api/scrape` | Start background scrape |
| `GET` | `/api/stats` | Counts by source/status |
| `PATCH` | `/api/jobs/{id}/status` | Set `applied` or `irrelevant` flag |
| `POST` | `/api/jobs/{id}/visit` | Mark job as visited |

## Dependencies

Backend: `fastapi`, `uvicorn[standard]`, `requests`, `feedparser`, `jobspy2`  
Frontend: React 19, Vite 8 (no state management library — all state lives in `App.jsx`)
