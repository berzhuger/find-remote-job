import html
import re
import requests

API_URL = "https://remotive.com/api/remote-jobs"


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()[:3000]


def scrape() -> list[dict]:
    params = {"category": "software-dev", "limit": 150}
    resp = requests.get(API_URL, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    jobs = []
    for item in data.get("jobs", []):
        jobs.append(
            {
                "id": f"remotive_{item['id']}",
                "title": item.get("title", ""),
                "company": item.get("company_name", ""),
                "location": item.get("candidate_required_location", "Worldwide") or "Worldwide",
                "description": _clean(item.get("description", "")),
                "url": item.get("url", ""),
                "source": "remotive",
                "salary": item.get("salary", "") or "",
                "tags": [t.lower() for t in (item.get("tags") or [])],
                "posted_at": item.get("publication_date", ""),
            }
        )
    return jobs
