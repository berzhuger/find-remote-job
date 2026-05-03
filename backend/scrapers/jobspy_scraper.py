import math

SEARCH_TERMS = ["python developer remote", "python backend remote", "python microservices remote"]
RESULTS_PER_TERM = 20


def _safe(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    return str(val).strip()


def _build_salary(row) -> str:
    try:
        mn = row.get("min_amount")
        mx = row.get("max_amount")
        if not mn or (isinstance(mn, float) and math.isnan(mn)):
            return ""
        currency = _safe(row.get("currency")) or "USD"
        s = f"{currency} {int(mn):,}"
        if mx and not (isinstance(mx, float) and math.isnan(mx)):
            s += f" – {int(mx):,}"
        return s
    except Exception:
        return ""


def scrape(search_terms: list[str] | None = None) -> list[dict]:
    # Import here so missing package doesn't break other scrapers
    try:
        from jobspy2 import scrape_jobs
    except ImportError:
        print("[jobspy] jobspy2 not installed — skipping")
        return []

    terms = search_terms if search_terms is not None else SEARCH_TERMS
    seen_urls: set[str] = set()
    jobs: list[dict] = []

    for term in terms:
        try:
            df = scrape_jobs(
                site_name=["linkedin", "indeed"],
                search_term=term,
                location="remote",
                results_wanted=RESULTS_PER_TERM,
                hours_old=168,
                country_indeed="worldwide",
                linkedin_fetch_description=True,
            )
        except Exception as exc:
            print(f"[jobspy] '{term}' failed: {exc}")
            continue

        for _, row in df.iterrows():
            url = _safe(row.get("job_url"))
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            source = _safe(row.get("site")) or "jobspy"
            jobs.append(
                {
                    "id": f"{source}_{abs(hash(url))}",
                    "title": _safe(row.get("title")),
                    "company": _safe(row.get("company")),
                    "location": _safe(row.get("location")) or "Remote",
                    "description": _safe(row.get("description"))[:3000],
                    "url": url,
                    "source": source,
                    "salary": _build_salary(row),
                    "tags": [],
                    "posted_at": _safe(row.get("date_posted")),
                }
            )

    return jobs
