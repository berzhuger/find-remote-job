import re

_REJECT = [
    r"\bus[\s-]?only\b",
    r"\busa[\s-]?only\b",
    r"\bunited states only\b",
    r"\bauthorized to work in (the )?(us|usa|uk|eu|canada)\b",
    r"\bmust be (located|based|residing) in\b",
    r"\buk[\s-]?only\b",
    r"\beu[\s-]?only\b",
    r"\beurope only\b",
    r"\bno (latam|latin america|south america|brazil)\b",
    r"\bclearance required\b",
    r"\bgreen card\b",
    r"\bsecurity clearance\b",
]

# Countries whose jobs should never appear. Matched against the location field only
# (not the description), so a job mentioning "offices in India" won't be rejected).
# A location like "Remote - India" is NOT blocked because it contains "remote".
_BLOCKED_COUNTRIES = [
    "india",
    "pakistan",
    "bangladesh",
    "philippines",
    "nigeria",
]

_ACCEPT = [
    r"\bworldwide\b",
    r"\bglobal(ly)?\b",
    r"\banywhere\b",
    r"\blatam\b",
    r"\blatin america\b",
    r"\ball timezones?\b",
    r"\bany timezones?\b",
    r"\bremote[\s-]?worldwide\b",
    r"\bopen to all\b",
    r"\bbrazil\b",
]

_GENERIC_REMOTE_LOCATIONS = {"", "remote", "worldwide", "anywhere", "global"}
_REMOTE_WORDS = re.compile(r"\b(remote|worldwide|anywhere|global)\b", re.I)


def _location_is_blocked(location: str) -> bool:
    """Return True if the location field exclusively names a blocked country."""
    loc = location.lower().strip()
    # If the location also contains a remote/worldwide indicator, it's open to all.
    if _REMOTE_WORDS.search(loc):
        return False
    return any(re.search(rf"\b{re.escape(c)}\b", loc) for c in _BLOCKED_COUNTRIES)


def is_brazil_friendly(job: dict) -> bool:
    location = job.get("location", "").lower()
    description = job.get("description", "").lower()
    text = f"{location} {description}"

    for pattern in _REJECT:
        if re.search(pattern, text, re.I):
            return False

    if _location_is_blocked(location):
        return False

    for pattern in _ACCEPT:
        if re.search(pattern, text, re.I):
            return True

    # No explicit restriction — assume OK if location is blank or generic
    return location.strip() in _GENERIC_REMOTE_LOCATIONS


def compute_relevance(job: dict, signals: list[str] = ()) -> float:
    tags = job.get("tags", [])
    tags_text = " ".join(tags) if isinstance(tags, list) else ""
    text = f"{job.get('title', '')} {job.get('description', '')} {tags_text}".lower()
    return float(sum(1 for s in signals if s in text))


def enrich(jobs: list[dict], signals: list[str] = ()) -> list[dict]:
    for job in jobs:
        job["brazil_friendly"] = is_brazil_friendly(job)
        job["relevance_score"] = compute_relevance(job, signals)
    return jobs
