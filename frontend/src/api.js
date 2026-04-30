const BASE = "http://localhost:8000";

export async function fetchJobs({
  brazilFriendly,
  source,
  keyword,
  hideIrrelevant = true,
  appliedOnly = false,
  limit = 50,
  offset = 0,
} = {}) {
  const params = new URLSearchParams();
  if (brazilFriendly !== null && brazilFriendly !== undefined) params.set("brazil_friendly", brazilFriendly);
  if (source) params.set("source", source);
  if (keyword) params.set("keyword", keyword);
  params.set("hide_irrelevant", hideIrrelevant);
  params.set("applied_only", appliedOnly);
  params.set("limit", limit);
  params.set("offset", offset);
  const res = await fetch(`${BASE}/api/jobs?${params}`);
  if (!res.ok) throw new Error("Failed to fetch jobs");
  return res.json();
}

export async function triggerScrape() {
  const res = await fetch(`${BASE}/api/scrape`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to trigger scrape");
  return res.json();
}

export async function fetchStats() {
  const res = await fetch(`${BASE}/api/stats`);
  if (!res.ok) throw new Error("Failed to fetch stats");
  return res.json();
}

export async function setJobStatus(jobId, { applied, irrelevant } = {}) {
  const body = {};
  if (applied !== undefined) body.applied = applied;
  if (irrelevant !== undefined) body.irrelevant = irrelevant;
  await fetch(`${BASE}/api/jobs/${encodeURIComponent(jobId)}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function markVisited(jobId) {
  await fetch(`${BASE}/api/jobs/${encodeURIComponent(jobId)}/visit`, { method: "POST" });
}
