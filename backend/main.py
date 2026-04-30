from contextlib import asynccontextmanager
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import get_jobs, get_stats, init_db, mark_visited, update_job_status, upsert_jobs
from filters import enrich
from scrapers.jobspy_scraper import scrape as scrape_jobspy
from scrapers.remoteok import scrape as scrape_remoteok
from scrapers.remotive import scrape as scrape_remotive
from scrapers.weworkremotely import scrape as scrape_wwr


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Dream Job Finder", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SCRAPERS = [scrape_remoteok, scrape_remotive, scrape_wwr, scrape_jobspy]


def run_scrapers() -> dict:
    results = {}
    all_jobs: list[dict] = []
    for fn in SCRAPERS:
        try:
            jobs = fn()
            all_jobs.extend(jobs)
            results[fn.__module__.split(".")[-1]] = len(jobs)
        except Exception as exc:
            results[fn.__module__.split(".")[-1]] = f"error: {exc}"
    enriched = enrich(all_jobs)
    upsert_jobs(enriched)
    return results


@app.get("/api/jobs")
def list_jobs(
    brazil_friendly: bool = Query(None),
    source: str = Query(None),
    keyword: str = Query(None),
    hide_irrelevant: bool = Query(True),
    applied_only: bool = Query(False),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    return get_jobs(
        brazil_friendly=brazil_friendly,
        source=source,
        keyword=keyword,
        hide_irrelevant=hide_irrelevant,
        applied_only=applied_only,
        limit=limit,
        offset=offset,
    )


class StatusUpdate(BaseModel):
    applied: Optional[bool] = None
    irrelevant: Optional[bool] = None


@app.patch("/api/jobs/{job_id}/status")
def set_status(job_id: str, body: StatusUpdate):
    updated = update_job_status(job_id, applied=body.applied, irrelevant=body.irrelevant)
    return {"ok": updated}


@app.post("/api/jobs/{job_id}/visit")
def visit_job(job_id: str):
    mark_visited(job_id)
    return {"ok": True}


@app.post("/api/scrape")
def trigger_scrape(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_scrapers)
    return {"status": "scraping started"}


@app.get("/api/stats")
def stats():
    return get_stats()
