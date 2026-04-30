import html
import re
import requests

API_URL = "https://remoteok.com/api"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; DreamJobBot/1.0)"}


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()[:3000]


def scrape() -> list[dict]:
    resp = requests.get(API_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    jobs = []
    for item in data[1:]:  # first element is a legal notice
        if not isinstance(item, dict):
            continue
        salary = ""
        if item.get("salary_min") and item.get("salary_max"):
            salary = f"${item['salary_min']:,} – ${item['salary_max']:,}"
        elif item.get("salary_min"):
            salary = f"${item['salary_min']:,}+"

        jobs.append(
            {
                "id": f"remoteok_{item.get('id', '')}",
                "title": _clean(item.get("position", "")),
                "company": _clean(item.get("company", "")),
                "location": item.get("location", "Worldwide") or "Worldwide",
                "description": _clean(item.get("description", "")),
                "url": item.get("url", ""),
                "source": "remoteok",
                "salary": salary,
                "tags": [t.lower() for t in (item.get("tags") or [])],
                "posted_at": item.get("date", ""),
            }
        )
    return jobs
