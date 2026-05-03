from contextlib import asynccontextmanager
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import (
    create_profile, delete_profile, get_jobs, get_profile, get_profiles,
    get_stats, init_db, mark_visited, update_job_status, update_profile, upsert_jobs,
)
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


def run_scrapers(profile_id: str, signals: list[str], search_terms: list[str]) -> dict:
    results = {}
    all_jobs: list[dict] = []

    for fn in [scrape_remoteok, scrape_remotive, scrape_wwr]:
        try:
            jobs = fn()
            all_jobs.extend(jobs)
            results[fn.__module__.split(".")[-1]] = len(jobs)
        except Exception as exc:
            results[fn.__module__.split(".")[-1]] = f"error: {exc}"

    try:
        jobs = scrape_jobspy(search_terms=search_terms or None)
        all_jobs.extend(jobs)
        results["jobspy"] = len(jobs)
    except Exception as exc:
        results["jobspy"] = f"error: {exc}"

    # Tag each job with its profile and make id unique per profile
    for job in all_jobs:
        job["profile_id"] = profile_id
        job["id"] = f"{profile_id}_{job['id']}"

    upsert_jobs(enrich(all_jobs, signals=signals))
    return results


# ── Profile endpoints ─────────────────────────────────────────────────────────

@app.get("/api/profiles")
def list_profiles():
    return get_profiles()


class ProfileBody(BaseModel):
    name: str
    signals: list[str] = []
    search_terms: list[str] = []


class ProfilePatch(BaseModel):
    name: Optional[str] = None
    signals: Optional[list[str]] = None
    search_terms: Optional[list[str]] = None


@app.post("/api/profiles", status_code=201)
def add_profile(body: ProfileBody):
    return create_profile(body.name, body.signals, body.search_terms)


@app.patch("/api/profiles/{profile_id}")
def edit_profile(profile_id: str, body: ProfilePatch):
    profile = update_profile(profile_id, name=body.name, signals=body.signals, search_terms=body.search_terms)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@app.delete("/api/profiles/{profile_id}")
def remove_profile(profile_id: str):
    if not delete_profile(profile_id):
        raise HTTPException(status_code=400, detail="Cannot delete the last profile")
    return {"ok": True}


# ── Job endpoints ─────────────────────────────────────────────────────────────

@app.get("/api/jobs")
def list_jobs(
    profile_id: str = Query(None),
    brazil_friendly: bool = Query(None),
    source: str = Query(None),
    keyword: str = Query(None),
    hide_irrelevant: bool = Query(True),
    applied_only: bool = Query(False),
    hide_applied: bool = Query(False),
    limit: int = Query(25, le=200),
    offset: int = Query(0, ge=0),
):
    jobs, total = get_jobs(
        profile_id=profile_id,
        brazil_friendly=brazil_friendly,
        source=source,
        keyword=keyword,
        hide_irrelevant=hide_irrelevant,
        applied_only=applied_only,
        hide_applied=hide_applied,
        limit=limit,
        offset=offset,
    )
    return {"jobs": jobs, "total": total, "limit": limit, "offset": offset}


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
def trigger_scrape(background_tasks: BackgroundTasks, profile_id: str = Query(...)):
    profile = get_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    background_tasks.add_task(
        run_scrapers, profile_id, profile["signals"], profile["search_terms"]
    )
    return {"status": "scraping started", "profile": profile["name"]}


@app.get("/api/stats")
def stats(profile_id: str = Query(None)):
    return get_stats(profile_id=profile_id)
