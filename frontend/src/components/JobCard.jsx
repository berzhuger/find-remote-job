import "./JobCard.css";

const SOURCE_META = {
  remoteok:       { label: "RemoteOK",  color: "#2563eb" },
  remotive:       { label: "Remotive",  color: "#7c3aed" },
  weworkremotely: { label: "WWR",       color: "#059669" },
  linkedin:       { label: "LinkedIn",  color: "#0a66c2" },
  indeed:         { label: "Indeed",    color: "#003a9b" },
};

export default function JobCard({ job, onStatusChange, onVisit }) {
  const meta = SOURCE_META[job.source] ?? { label: job.source, color: "#64748b" };
  const tags = Array.isArray(job.tags) ? job.tags.slice(0, 6) : [];
  const desc = job.description?.slice(0, 160).trim();

  const isApplied    = Boolean(job.applied);
  const isIrrelevant = Boolean(job.irrelevant);
  const isVisited    = Boolean(job.visited);

  function handleApply() {
    onVisit(job.id);
    window.open(job.url, "_blank", "noopener,noreferrer");
  }

  return (
    <div className={[
      "job-card",
      isApplied    ? "card-applied"    : "",
      isIrrelevant ? "card-irrelevant" : "",
    ].filter(Boolean).join(" ")}>

      <div className="card-top">
        <div className="card-title-block">
          <h3 className="job-title">{job.title}</h3>
          <p className="company">{job.company}</p>
        </div>
        <div className="card-badges">
          <span className="badge" style={{ background: meta.color }}>{meta.label}</span>
          {job.brazil_friendly ? <span className="badge badge-br">🇧🇷</span> : null}
        </div>
      </div>

      {(job.location || job.salary) && (
        <div className="card-meta">
          {job.location && <span className="meta-item">📍 {job.location}</span>}
          {job.salary   && <span className="meta-item">💰 {job.salary}</span>}
        </div>
      )}

      {desc && <p className="card-desc">{desc}{job.description?.length > 160 ? "…" : ""}</p>}

      {tags.length > 0 && (
        <div className="tag-row">
          {tags.map((t) => <span key={t} className="tag">{t}</span>)}
        </div>
      )}

      <div className="card-footer">
        <div className="card-actions">
          <button
            className={`action-btn ${isApplied ? "action-applied" : ""}`}
            onClick={() => onStatusChange(job.id, { applied: !isApplied })}
            title={isApplied ? "Unmark as applied" : "Mark as applied"}
          >
            {isApplied ? "✓ Applied" : "✓ Applied?"}
          </button>
          <button
            className={`action-btn ${isIrrelevant ? "action-irrelevant" : ""}`}
            onClick={() => onStatusChange(job.id, { irrelevant: !isIrrelevant })}
            title={isIrrelevant ? "Mark as relevant" : "Mark as irrelevant"}
          >
            ✕ Irrelevant
          </button>
        </div>

        <div className="card-right">
          {isVisited && <span className="visited-badge">Visited</span>}
          <span className="posted">{formatDate(job.posted_at)}</span>
          <button className="apply-btn" onClick={handleApply}>Apply →</button>
        </div>
      </div>
    </div>
  );
}

function formatDate(str) {
  if (!str) return "";
  try {
    return new Date(str).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  } catch { return str; }
}
