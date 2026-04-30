import html
import re
import feedparser

RSS_URLS = [
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
]


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()[:3000]


def _parse_title(raw: str):
    """'Company Name: Job Title at Location' → (company, title)"""
    if ": " in raw:
        company, rest = raw.split(": ", 1)
        # strip trailing ' at LOCATION' if present
        title = re.sub(r"\s+at\s+.+$", "", rest, flags=re.I).strip()
        return company.strip(), title
    return "", raw.strip()


def scrape() -> list[dict]:
    jobs = []
    for url in RSS_URLS:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            company, title = _parse_title(entry.get("title", ""))
            link = entry.get("link", "")
            guid = entry.get("id", link)
            jobs.append(
                {
                    "id": f"wwr_{abs(hash(guid))}",
                    "title": title,
                    "company": company,
                    "location": "Remote",
                    "description": _clean(entry.get("summary", "")),
                    "url": link,
                    "source": "weworkremotely",
                    "salary": "",
                    "tags": [],
                    "posted_at": entry.get("published", ""),
                }
            )
    return jobs
