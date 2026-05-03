const BASE = "http://localhost:8000";

// ── Profiles ──────────────────────────────────────────────────────────────────

export async function fetchProfiles() {
  const res = await fetch(`${BASE}/api/profiles`);
  if (!res.ok) throw new Error("Failed to fetch profiles");
  return res.json();
}

export async function createProfile(name, signals = [], searchTerms = []) {
  const res = await fetch(`${BASE}/api/profiles`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, signals, search_terms: searchTerms }),
  });
  if (!res.ok) throw new Error("Failed to create profile");
  return res.json();
}

export async function saveProfile(profileId, { name, signals, searchTerms } = {}) {
  const body = {};
  if (name !== undefined) body.name = name;
  if (signals !== undefined) body.signals = signals;
  if (searchTerms !== undefined) body.search_terms = searchTerms;
  const res = await fetch(`${BASE}/api/profiles/${encodeURIComponent(profileId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error("Failed to update profile");
  return res.json();
}

export async function removeProfile(profileId) {
  const res = await fetch(`${BASE}/api/profiles/${encodeURIComponent(profileId)}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("Failed to delete profile");
  return res.json();
}

// ── Jobs ──────────────────────────────────────────────────────────────────────

export async function fetchJobs({
  profileId,
  brazilFriendly,
  source,
  keyword,
  hideIrrelevant = true,
  appliedOnly = false,
  hideApplied = false,
  limit = 25,
  offset = 0,
} = {}) {
  const params = new URLSearchParams();
  if (profileId) params.set("profile_id", profileId);
  if (brazilFriendly !== null && brazilFriendly !== undefined) params.set("brazil_friendly", brazilFriendly);
  if (source) params.set("source", source);
  if (keyword) params.set("keyword", keyword);
  params.set("hide_irrelevant", hideIrrelevant);
  params.set("applied_only", appliedOnly);
  if (hideApplied) params.set("hide_applied", true);
  params.set("limit", limit);
  params.set("offset", offset);
  const res = await fetch(`${BASE}/api/jobs?${params}`);
  if (!res.ok) throw new Error("Failed to fetch jobs");
  return res.json(); // { jobs, total, limit, offset }
}

export async function triggerScrape(profileId) {
  const params = new URLSearchParams({ profile_id: profileId });
  const res = await fetch(`${BASE}/api/scrape?${params}`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to trigger scrape");
  return res.json();
}

export async function fetchStats(profileId) {
  const params = profileId ? new URLSearchParams({ profile_id: profileId }) : "";
  const res = await fetch(`${BASE}/api/stats${params ? `?${params}` : ""}`);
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
