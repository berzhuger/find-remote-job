import { useState, useEffect, useCallback, useRef } from "react";
import {
  fetchJobs, fetchStats, fetchProfiles,
  triggerScrape, setJobStatus, markVisited,
  createProfile, saveProfile, removeProfile,
} from "./api";
import JobCard from "./components/JobCard";
import Filters from "./components/Filters";
import ProfileSelector from "./components/ProfileSelector";
import ScrapingBanner from "./components/ScrapingBanner";
import "./App.css";

const POLL_INTERVAL_MS = 6000;
const PAGE_SIZE = 25;

const DEFAULT_FILTERS = {
  brazilFriendly: null,
  source: "",
  keyword: "",
  hideIrrelevant: true,
  hideApplied: false,
  appliedOnly: false,
};

export default function App() {
  const [profiles, setProfiles] = useState([]);
  const [activeProfileId, setActiveProfileId] = useState(
    () => localStorage.getItem("activeProfileId") ?? null
  );

  const [jobs, setJobs] = useState([]);
  const [stats, setStats] = useState(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [page, setPage] = useState(0);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [profilesReady, setProfilesReady] = useState(false);
  const [scraping, setScraping] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);
  const mainRef = useRef(null);

  // ── Profile management ──────────────────────────────────────────────────────

  const loadProfiles = useCallback(async () => {
    try {
      const ps = await fetchProfiles();
      setProfiles(ps);
      setActiveProfileId((prev) => {
        const valid = ps.find((p) => p.id === prev);
        const next = valid ? prev : (ps[0]?.id ?? null);
        if (next) localStorage.setItem("activeProfileId", next);
        return next;
      });
    } catch (_) {
    } finally {
      setProfilesReady(true);
    }
  }, []);

  useEffect(() => { loadProfiles(); }, [loadProfiles]);

  const handleProfileSwitch = useCallback((profileId) => {
    setActiveProfileId(profileId);
    localStorage.setItem("activeProfileId", profileId);
    setPage(0);
    setFilters(DEFAULT_FILTERS);
  }, []);

  const handleProfileSave = useCallback(async (profileId, data) => {
    const updated = await saveProfile(profileId, data);
    setProfiles((prev) => prev.map((p) => (p.id === profileId ? updated : p)));
  }, []);

  const handleProfileCreate = useCallback(async () => {
    const created = await createProfile("New Profile", [], []);
    setProfiles((prev) => [...prev, created]);
    handleProfileSwitch(created.id);
  }, [handleProfileSwitch]);

  const handleProfileDelete = useCallback(async (profileId) => {
    await removeProfile(profileId);
    const remaining = profiles.filter((p) => p.id !== profileId);
    setProfiles(remaining);
    if (activeProfileId === profileId) {
      handleProfileSwitch(remaining[0]?.id ?? null);
    }
  }, [profiles, activeProfileId, handleProfileSwitch]);

  // ── Data loading ────────────────────────────────────────────────────────────

  const loadStats = useCallback(async () => {
    if (!activeProfileId) return;
    try { setStats(await fetchStats(activeProfileId)); } catch (_) {}
  }, [activeProfileId]);

  const loadJobs = useCallback(async () => {
    if (!activeProfileId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchJobs({
        profileId: activeProfileId,
        ...filters,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      });
      setJobs(data.jobs);
      setTotalCount(data.total);
    } catch {
      setError("Cannot reach the backend. Make sure uvicorn is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }, [activeProfileId, filters, page]);

  useEffect(() => { loadJobs(); }, [loadJobs]);
  useEffect(() => { loadStats(); }, [loadStats]);

  // ── Filter & page helpers ───────────────────────────────────────────────────

  // React 18 batches both setters → single re-render → single loadJobs call
  const handleFilterChange = useCallback((newFilters) => {
    setFilters(newFilters);
    setPage(0);
  }, []);

  const handlePageChange = (newPage) => {
    setPage(newPage);
    mainRef.current?.scrollTo({ top: 0, behavior: "smooth" });
  };

  // ── Scraping ────────────────────────────────────────────────────────────────

  const handleScrape = async () => {
    if (!activeProfileId) return;
    setScraping(true);
    setPage(0);
    try { await triggerScrape(activeProfileId); } catch { setScraping(false); return; }
    let attempts = 0;
    pollRef.current = setInterval(async () => {
      attempts++;
      await loadStats();
      await loadJobs();
      if (attempts >= 12) { clearInterval(pollRef.current); setScraping(false); }
    }, POLL_INTERVAL_MS);
  };

  useEffect(() => () => clearInterval(pollRef.current), []);

  // ── Status helpers ──────────────────────────────────────────────────────────

  const handleStatusChange = useCallback((jobId, patch) => {
    setJobs((prev) =>
      prev
        .map((j) => (j.id === jobId ? { ...j, ...patch } : j))
        .filter((j) => !(filters.hideIrrelevant && j.irrelevant))
        .filter((j) => !(filters.hideApplied && j.applied))
    );
    setJobStatus(jobId, patch).then(loadStats);
  }, [filters.hideIrrelevant, filters.hideApplied, loadStats]);

  const handleVisit = useCallback((jobId) => {
    setJobs((prev) => prev.map((j) => (j.id === jobId ? { ...j, visited: 1 } : j)));
    markVisited(jobId);
  }, []);

  // ── Render ──────────────────────────────────────────────────────────────────

  const totalPages = Math.ceil(totalCount / PAGE_SIZE);
  const firstItem = totalCount === 0 ? 0 : page * PAGE_SIZE + 1;
  const lastItem = Math.min((page + 1) * PAGE_SIZE, totalCount);

  const activeProfile = profiles.find((p) => p.id === activeProfileId);

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1 className="logo">Dream Job Finder</h1>
          <p className="tagline">
            {activeProfile ? activeProfile.name : "Remote · Brazil-friendly"}
          </p>
        </div>
        <div className="header-right">
          {stats && (
            <div className="stat-pills">
              <span className="pill">{stats.total} jobs</span>
              <span className="pill pill-green">{stats.brazil_friendly} BR-friendly</span>
              {stats.applied > 0 && (
                <span className="pill pill-applied">{stats.applied} applied</span>
              )}
              {stats.last_scraped && (
                <span className="pill pill-muted">Updated {formatDate(stats.last_scraped)}</span>
              )}
            </div>
          )}
          <button className="btn-scrape" onClick={handleScrape} disabled={scraping || !activeProfileId}>
            {scraping ? <><span className="spin">↻</span> Scraping...</> : "↻ Refresh Jobs"}
          </button>
        </div>
      </header>

      <ScrapingBanner active={scraping} />

      <div className="layout">
        <aside className="sidebar">
          <ProfileSelector
            profiles={profiles}
            activeId={activeProfileId}
            onSwitch={handleProfileSwitch}
            onSave={handleProfileSave}
            onCreate={handleProfileCreate}
            onDelete={handleProfileDelete}
          />
          <div className="sidebar-divider" />
          <Filters filters={filters} onChange={handleFilterChange} stats={stats} />
        </aside>

        <main className="main" ref={mainRef}>
          {!profilesReady || (loading && jobs.length === 0) ? (
            <div className="state-box">
              <span className="spin spin-lg">↻</span>
              <p>Loading...</p>
            </div>
          ) : error ? (
            <div className="state-box error-box"><p>{error}</p></div>
          ) : jobs.length === 0 ? (
            <div className="state-box">
              <p className="empty-title">No jobs found</p>
              <p className="empty-hint">
                {stats?.total === 0
                  ? 'Click "↻ Refresh Jobs" to scrape the latest listings.'
                  : "Try adjusting your filters."}
              </p>
            </div>
          ) : (
            <>
              <p className="result-count">
                {totalCount > PAGE_SIZE
                  ? `Showing ${firstItem}–${lastItem} of ${totalCount} jobs`
                  : `${totalCount} job${totalCount !== 1 ? "s" : ""}`}
              </p>
              <div className="job-grid">
                {jobs.map((job) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    onStatusChange={handleStatusChange}
                    onVisit={handleVisit}
                  />
                ))}
              </div>
              {totalPages > 1 && (
                <Pagination page={page} totalPages={totalPages} onChange={handlePageChange} />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

function Pagination({ page, totalPages, onChange }) {
  const pages = getPageNums(page, totalPages);
  return (
    <div className="pagination">
      <button className="page-btn" onClick={() => onChange(page - 1)} disabled={page === 0}>
        ← Anterior
      </button>
      {pages.map((p, i) =>
        p === "..."
          ? <span key={`e${i}`} className="page-ellipsis">…</span>
          : <button
              key={p}
              className={`page-btn ${p === page ? "page-active" : ""}`}
              onClick={() => onChange(p)}
            >{p + 1}</button>
      )}
      <button className="page-btn" onClick={() => onChange(page + 1)} disabled={page >= totalPages - 1}>
        Próxima →
      </button>
    </div>
  );
}

function getPageNums(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i);
  if (current < 4)          return [0, 1, 2, 3, 4, "...", total - 1];
  if (current > total - 5)  return [0, "...", total - 5, total - 4, total - 3, total - 2, total - 1];
  return [0, "...", current - 1, current, current + 1, "...", total - 1];
}

function formatDate(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  } catch { return ""; }
}
