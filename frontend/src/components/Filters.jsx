import "./Filters.css";

const SOURCE_LABELS = {
  remoteok:       "RemoteOK",
  remotive:       "Remotive",
  weworkremotely: "We Work Remotely",
  linkedin:       "LinkedIn",
  indeed:         "Indeed",
};

export default function Filters({ filters, onChange, stats }) {
  const sources = stats?.by_source ? Object.keys(stats.by_source) : [];

  return (
    <div className="filters">
      <h2 className="filters-title">Filters</h2>

      <div className="filter-group">
        <label className="filter-label">Keyword</label>
        <input
          className="filter-input"
          type="text"
          placeholder="python, fastapi, aws…"
          value={filters.keyword}
          onChange={(e) => onChange({ ...filters, keyword: e.target.value })}
        />
      </div>

      <div className="filter-group">
        <label className="filter-label">Location</label>
        <button
          className={`toggle-btn ${filters.brazilFriendly === true ? "active" : ""}`}
          onClick={() =>
            onChange({ ...filters, brazilFriendly: filters.brazilFriendly === true ? null : true })
          }
        >
          🇧🇷 Brazil-friendly only
        </button>
      </div>

      <div className="filter-group">
        <label className="filter-label">Status</label>
        <button
          className={`toggle-btn ${filters.appliedOnly ? "active active-applied" : ""}`}
          onClick={() => onChange({ ...filters, appliedOnly: !filters.appliedOnly, hideApplied: false })}
        >
          ✓ Applied only {stats?.applied > 0 ? `(${stats.applied})` : ""}
        </button>
        <button
          className={`toggle-btn ${filters.hideApplied ? "active active-warn" : ""}`}
          onClick={() => onChange({ ...filters, hideApplied: !filters.hideApplied, appliedOnly: false })}
        >
          {filters.hideApplied ? "○ Applied hidden" : "○ Hide applied"}
        </button>
        <button
          className={`toggle-btn ${!filters.hideIrrelevant ? "active active-warn" : ""}`}
          onClick={() => onChange({ ...filters, hideIrrelevant: !filters.hideIrrelevant })}
        >
          {filters.hideIrrelevant ? "✕ Irrelevant hidden" : "✕ Showing irrelevant"}
        </button>
      </div>

      <div className="filter-group">
        <label className="filter-label">Source</label>
        <div className="source-list">
          <button
            className={`source-btn ${!filters.source ? "active" : ""}`}
            onClick={() => onChange({ ...filters, source: "" })}
          >
            All {stats?.total != null ? `(${stats.total})` : ""}
          </button>
          {sources.map((s) => (
            <button
              key={s}
              className={`source-btn ${filters.source === s ? "active" : ""}`}
              onClick={() => onChange({ ...filters, source: filters.source === s ? "" : s })}
            >
              {SOURCE_LABELS[s] ?? s}
              <span className="source-count">{stats.by_source[s]}</span>
            </button>
          ))}
        </div>
      </div>

      <button
        className="reset-btn"
        onClick={() => onChange({ brazilFriendly: null, source: "", keyword: "", hideIrrelevant: true, hideApplied: false, appliedOnly: false })}
      >
        Reset filters
      </button>
    </div>
  );
}
