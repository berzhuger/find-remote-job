import sqlite3
import json
import re
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "jobs.db"

DEFAULT_PROFILES = [
    {
        "id": "backend",
        "name": "Backend Developer",
        "signals": [
            "python", "fastapi", "django", "flask", "aiohttp", "sqlalchemy",
            "microservices", "micro-services", " api ", "rest api", "graphql",
            "backend", "back-end", "back end", "web developer", "fullstack",
            "full-stack", "docker", "kubernetes", "k8s", "aws", "gcp", "azure",
            "postgres", "postgresql", "redis", "celery", "pytest", "asyncio",
            "pydantic", "data engineer",
        ],
        "search_terms": [
            "python developer remote",
            "python backend remote",
            "python microservices remote",
        ],
    },
    {
        "id": "frontend",
        "name": "Frontend Developer",
        "signals": [
            "react", "vue", "angular", "svelte", "next.js", "nextjs", "nuxt",
            "typescript", "javascript", "frontend", "front-end", "front end",
            "css", "tailwind", "sass", "scss", "webpack", "vite", "redux",
            "zustand", "graphql", "rest api", "node.js", "nodejs",
            "web developer", "ui developer", "jest", "vitest", "cypress",
            "playwright", "figma", "storybook", "spa", "pwa",
        ],
        "search_terms": [
            "react developer remote",
            "frontend developer remote",
            "javascript typescript developer remote",
        ],
    },
    {
        "id": "infra",
        "name": "Infrastructure / DevOps",
        "signals": [
            "terraform", "ansible", "kubernetes", "k8s", "docker", "aws",
            "gcp", "azure", "devops", "devsecops", "sre", "platform engineer",
            "cloud engineer", "ci/cd", "github actions", "jenkins", "helm",
            "argocd", "observability", "prometheus", "grafana", "linux",
            "bash", "python", "go", "rust", "pulumi", "cloudformation",
        ],
        "search_terms": [
            "devops engineer remote",
            "sre engineer remote",
            "platform engineer remote",
            "cloud engineer remote",
        ],
    },
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _add_column_if_missing(conn, column: str, definition: str):
    try:
        conn.execute(f"ALTER TABLE jobs ADD COLUMN {column} {definition}")
    except Exception:
        pass  # already exists


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                signals     TEXT DEFAULT '[]',
                search_terms TEXT DEFAULT '[]',
                created_at  TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id              TEXT PRIMARY KEY,
                profile_id      TEXT NOT NULL DEFAULT 'backend',
                title           TEXT NOT NULL,
                company         TEXT,
                location        TEXT,
                description     TEXT,
                url             TEXT,
                source          TEXT,
                salary          TEXT,
                tags            TEXT DEFAULT '[]',
                posted_at       TEXT,
                fetched_at      TEXT,
                brazil_friendly INTEGER DEFAULT 0,
                relevance_score REAL    DEFAULT 0,
                applied         INTEGER DEFAULT 0,
                applied_at      TEXT,
                irrelevant      INTEGER DEFAULT 0,
                visited         INTEGER DEFAULT 0,
                visited_at      TEXT
            )
        """)

        # Migrate columns for existing databases
        for col, defn in [
            ("profile_id",  "TEXT NOT NULL DEFAULT 'backend'"),
            ("applied",     "INTEGER DEFAULT 0"),
            ("applied_at",  "TEXT"),
            ("irrelevant",  "INTEGER DEFAULT 0"),
            ("visited",     "INTEGER DEFAULT 0"),
            ("visited_at",  "TEXT"),
        ]:
            _add_column_if_missing(conn, col, defn)

        # Seed default profiles on first run
        if conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] == 0:
            now = datetime.utcnow().isoformat()
            for p in DEFAULT_PROFILES:
                conn.execute(
                    "INSERT OR IGNORE INTO profiles (id, name, signals, search_terms, created_at) VALUES (?, ?, ?, ?, ?)",
                    (p["id"], p["name"], json.dumps(p["signals"]), json.dumps(p["search_terms"]), now),
                )

        # Migrate unique constraint from (url) → (url, profile_id)
        conn.execute("DROP INDEX IF EXISTS idx_jobs_url")
        conn.execute("""
            DELETE FROM jobs WHERE rowid NOT IN (
                SELECT rowid FROM (
                    SELECT rowid,
                           ROW_NUMBER() OVER (
                               PARTITION BY url, profile_id
                               ORDER BY
                                   (COALESCE(applied,0)*4 + COALESCE(visited,0)*2 + COALESCE(irrelevant,0)) DESC,
                                   fetched_at DESC
                           ) AS rn
                    FROM jobs
                ) WHERE rn = 1
            )
        """)
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_url_profile ON jobs(url, profile_id)"
        )

        conn.commit()


# ── Profile CRUD ──────────────────────────────────────────────────────────────

def _parse_profile(row: dict) -> dict:
    for key in ("signals", "search_terms"):
        try:
            row[key] = json.loads(row[key])
        except Exception:
            row[key] = []
    return row


def get_profiles() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM profiles ORDER BY name").fetchall()
    return [_parse_profile(dict(r)) for r in rows]


def get_profile(profile_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    return _parse_profile(dict(row)) if row else None


def create_profile(name: str, signals: list, search_terms: list) -> dict:
    base_id = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "profile"
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        profile_id, i = base_id, 2
        while conn.execute("SELECT 1 FROM profiles WHERE id = ?", (profile_id,)).fetchone():
            profile_id = f"{base_id}_{i}"
            i += 1
        conn.execute(
            "INSERT INTO profiles (id, name, signals, search_terms, created_at) VALUES (?, ?, ?, ?, ?)",
            (profile_id, name, json.dumps(signals), json.dumps(search_terms), now),
        )
        conn.commit()
    return get_profile(profile_id)


def update_profile(profile_id: str, name: str | None = None,
                   signals: list | None = None, search_terms: list | None = None) -> dict | None:
    sets, params = [], []
    if name is not None:
        sets.append("name = ?"); params.append(name)
    if signals is not None:
        sets.append("signals = ?"); params.append(json.dumps(signals))
    if search_terms is not None:
        sets.append("search_terms = ?"); params.append(json.dumps(search_terms))
    if sets:
        params.append(profile_id)
        with get_conn() as conn:
            conn.execute(f"UPDATE profiles SET {', '.join(sets)} WHERE id = ?", params)
            conn.commit()
    return get_profile(profile_id)


def delete_profile(profile_id: str) -> bool:
    with get_conn() as conn:
        if conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] <= 1:
            return False  # cannot delete the last profile
        conn.execute("DELETE FROM jobs WHERE profile_id = ?", (profile_id,))
        conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        conn.commit()
    return True


# ── Jobs ──────────────────────────────────────────────────────────────────────

def upsert_jobs(jobs: list[dict]) -> int:
    """Insert or update job metadata — never overwrites user status fields."""
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO jobs
              (id, profile_id, title, company, location, description, url, source,
               salary, tags, posted_at, fetched_at, brazil_friendly, relevance_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url, profile_id) DO UPDATE SET
              title           = excluded.title,
              company         = excluded.company,
              location        = excluded.location,
              description     = excluded.description,
              source          = excluded.source,
              salary          = excluded.salary,
              tags            = excluded.tags,
              posted_at       = excluded.posted_at,
              fetched_at      = excluded.fetched_at,
              brazil_friendly = excluded.brazil_friendly,
              relevance_score = excluded.relevance_score
            """,
            [
                (
                    j["id"],
                    j.get("profile_id", "backend"),
                    j.get("title", ""),
                    j.get("company", ""),
                    j.get("location", ""),
                    j.get("description", ""),
                    j.get("url", ""),
                    j.get("source", ""),
                    j.get("salary", ""),
                    json.dumps(j.get("tags", [])),
                    j.get("posted_at", ""),
                    now,
                    int(j.get("brazil_friendly", False)),
                    j.get("relevance_score", 0),
                )
                for j in jobs
            ],
        )
        conn.commit()
    return len(jobs)


def get_jobs(
    profile_id: str = None,
    brazil_friendly=None,
    source: str = None,
    keyword: str = None,
    hide_irrelevant: bool = True,
    applied_only: bool = False,
    hide_applied: bool = False,
    limit: int = 25,
    offset: int = 0,
) -> tuple[list[dict], int]:
    conditions = ["1=1"]
    params: list = []

    if profile_id:
        conditions.append("profile_id = ?")
        params.append(profile_id)
    if brazil_friendly is not None:
        conditions.append("brazil_friendly = ?")
        params.append(int(brazil_friendly))
    if source:
        conditions.append("source = ?")
        params.append(source)
    if keyword:
        conditions.append("(title LIKE ? OR company LIKE ? OR tags LIKE ?)")
        kw = f"%{keyword}%"
        params.extend([kw, kw, kw])
    if hide_irrelevant:
        conditions.append("irrelevant = 0")
    if applied_only:
        conditions.append("applied = 1")
    elif hide_applied:
        conditions.append("applied = 0")

    where = " AND ".join(conditions)
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM jobs WHERE {where}"
            " ORDER BY applied DESC, relevance_score DESC, fetched_at DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()

    result = []
    for r in rows:
        d = dict(r)
        try:
            d["tags"] = json.loads(d["tags"])
        except Exception:
            d["tags"] = []
        result.append(d)
    return result, total


def update_job_status(job_id: str, applied: bool | None = None, irrelevant: bool | None = None) -> bool:
    sets, params = [], []
    now = datetime.utcnow().isoformat()

    if applied is not None:
        sets += ["applied = ?", "applied_at = ?"]
        params += [int(applied), now if applied else None]
    if irrelevant is not None:
        sets += ["irrelevant = ?"]
        params += [int(irrelevant)]

    if not sets:
        return False

    params.append(job_id)
    with get_conn() as conn:
        conn.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    return True


def mark_visited(job_id: str):
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.execute(
            "UPDATE jobs SET visited = 1, visited_at = COALESCE(visited_at, ?) WHERE id = ?",
            (now, job_id),
        )
        conn.commit()


def get_stats(profile_id: str = None) -> dict:
    and_p = "AND profile_id = ?" if profile_id else ""
    where_p = "WHERE profile_id = ?" if profile_id else ""
    p = [profile_id] if profile_id else []

    with get_conn() as conn:
        total      = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE irrelevant = 0 {and_p}", p).fetchone()[0]
        brazil     = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE brazil_friendly = 1 AND irrelevant = 0 {and_p}", p).fetchone()[0]
        applied    = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE applied = 1 {and_p}", p).fetchone()[0]
        visited    = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE visited = 1 {and_p}", p).fetchone()[0]
        last_fetch = conn.execute(f"SELECT MAX(fetched_at) FROM jobs {where_p}", p).fetchone()[0]
        sources    = conn.execute(
            f"SELECT source, COUNT(*) AS cnt FROM jobs WHERE irrelevant = 0 {and_p} GROUP BY source", p
        ).fetchall()

    return {
        "total": total,
        "brazil_friendly": brazil,
        "applied": applied,
        "visited": visited,
        "last_scraped": last_fetch,
        "by_source": {r["source"]: r["cnt"] for r in sources},
    }
