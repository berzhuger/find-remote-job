import { useState, useEffect, useCallback, useRef } from "react";
import { fetchJobs, fetchStats, triggerScrape, setJobStatus, markVisited } from "./api";
import JobCard from "./components/JobCard";
import Filters from "./components/Filters";
import ScrapingBanner from "./components/ScrapingBanner";
import "./App.css";

const POLL_INTERVAL_MS = 6000;

const DEFAULT_FILTERS = {
  brazilFriendly: null,
  source: "",
  keyword: "",
  hideIrrelevant: true,
  appliedOnly: false,
};

export default function App() {
  const [jobs, setJobs] = useState([]);
  const [stats, setStats] = useState(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [loading, setLoading] = useState(false);
  const [scraping, setScraping] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  const loadStats = useCallback(async () => {
    try { setStats(await fetchStats()); } catch (_) {}
  }, []);

  const loadJobs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setJobs(await fetchJobs(filters));
    } catch {
      setError("Cannot reach the backend. Make sure uvicorn is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { loadJobs(); }, [loadJobs]);
  useEffect(() => { loadStats(); }, [loadStats]);

  const handleScrape = async () => {
    setScraping(true);
    try { await triggerScrape(); } catch { setScraping(false); return; }
    let attempts = 0;
    pollRef.current = setInterval(async () => {
      attempts++;
      await loadStats();
      await loadJobs();
      if (attempts >= 12) { clearInterval(pollRef.current); setScraping(false); }
    }, POLL_INTERVAL_MS);
  };

  useEffect(() => () => clearInterval(pollRef.current), []);

  // Optimistic status update — patches local state immediately, syncs to backend
  const handleStatusChange = useCallback((jobId, patch) => {
    setJobs((prev) =>
      prev
        .map((j) => (j.id === jobId ? { ...j, ...patch } : j))
        // hide irrelevant jobs from the list when the filter is active
        .filter((j) => !(filters.hideIrrelevant && j.irrelevant))
    );
    setJobStatus(jobId, patch).then(loadStats);
  }, [filters.hideIrrelevant, loadStats]);

  const handleVisit = useCallback((jobId) => {
    setJobs((prev) => prev.map((j) => (j.id === jobId ? { ...j, visited: 1 } : j)));
    markVisited(jobId);
  }, []);

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1 className="logo">Dream Job Finder</h1>
          <p className="tagline">Python · Microservices · Remote · Brazil-friendly</p>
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
          <button className="btn-scrape" onClick={handleScrape} disabled={scraping}>
            {scraping ? <><span className="spin">↻</span> Scraping...</> : "↻ Refresh Jobs"}
          </button>
        </div>
      </header>

      <ScrapingBanner active={scraping} />

      <div className="layout">
        <aside className="sidebar">
          <Filters filters={filters} onChange={setFilters} stats={stats} />
        </aside>

        <main className="main">
          {error ? (
            <div className="state-box error-box"><p>{error}</p></div>
          ) : loading ? (
            <div className="state-box">
              <span className="spin spin-lg">↻</span>
              <p>Loading jobs...</p>
            </div>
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
              <p className="result-count">{jobs.length} results</p>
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
            </>
          )}
        </main>
      </div>
    </div>
  );
}

function formatDate(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
  } catch { return ""; }
}
