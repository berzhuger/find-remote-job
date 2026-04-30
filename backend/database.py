import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "jobs.db"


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
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                description TEXT,
                url TEXT,
                source TEXT,
                salary TEXT,
                tags TEXT DEFAULT '[]',
                posted_at TEXT,
                fetched_at TEXT,
                brazil_friendly INTEGER DEFAULT 0,
                relevance_score REAL DEFAULT 0,
                applied INTEGER DEFAULT 0,
                applied_at TEXT,
                irrelevant INTEGER DEFAULT 0,
                visited INTEGER DEFAULT 0,
                visited_at TEXT
            )
        """)
        # migrate existing databases that don't have the new columns yet
        for col, defn in [
            ("applied",     "INTEGER DEFAULT 0"),
            ("applied_at",  "TEXT"),
            ("irrelevant",  "INTEGER DEFAULT 0"),
            ("visited",     "INTEGER DEFAULT 0"),
            ("visited_at",  "TEXT"),
        ]:
            _add_column_if_missing(conn, col, defn)
        conn.commit()


def upsert_jobs(jobs: list[dict]) -> int:
    """Insert new jobs or update metadata — never overwrites user status fields."""
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO jobs
              (id, title, company, location, description, url, source,
               salary, tags, posted_at, fetched_at, brazil_friendly, relevance_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              title           = excluded.title,
              company         = excluded.company,
              location        = excluded.location,
              description     = excluded.description,
              url             = excluded.url,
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
    brazil_friendly=None,
    source: str = None,
    keyword: str = None,
    hide_irrelevant: bool = True,
    applied_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    conditions = ["1=1"]
    params: list = []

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

    params.extend([limit, offset])
    sql = (
        f"SELECT * FROM jobs WHERE {' AND '.join(conditions)}"
        " ORDER BY applied DESC, relevance_score DESC, fetched_at DESC LIMIT ? OFFSET ?"
    )

    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()

    result = []
    for r in rows:
        d = dict(r)
        try:
            d["tags"] = json.loads(d["tags"])
        except Exception:
            d["tags"] = []
        result.append(d)
    return result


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
        # only set visited_at on the first visit
        conn.execute(
            "UPDATE jobs SET visited = 1, visited_at = COALESCE(visited_at, ?) WHERE id = ?",
            (now, job_id),
        )
        conn.commit()


def get_stats() -> dict:
    with get_conn() as conn:
        total    = conn.execute("SELECT COUNT(*) FROM jobs WHERE irrelevant = 0").fetchone()[0]
        brazil   = conn.execute("SELECT COUNT(*) FROM jobs WHERE brazil_friendly = 1 AND irrelevant = 0").fetchone()[0]
        applied  = conn.execute("SELECT COUNT(*) FROM jobs WHERE applied = 1").fetchone()[0]
        visited  = conn.execute("SELECT COUNT(*) FROM jobs WHERE visited = 1").fetchone()[0]
        last_fetch = conn.execute("SELECT MAX(fetched_at) FROM jobs").fetchone()[0]
        sources  = conn.execute(
            "SELECT source, COUNT(*) AS cnt FROM jobs WHERE irrelevant = 0 GROUP BY source"
        ).fetchall()
    return {
        "total": total,
        "brazil_friendly": brazil,
        "applied": applied,
        "visited": visited,
        "last_scraped": last_fetch,
        "by_source": {r["source"]: r["cnt"] for r in sources},
    }
