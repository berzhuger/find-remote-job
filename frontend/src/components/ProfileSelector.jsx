import { useState, useEffect, useRef } from "react";
import "./ProfileSelector.css";

export default function ProfileSelector({ profiles, activeId, onSwitch, onSave, onCreate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState(null);
  const prevActiveId = useRef(activeId);

  const active = profiles.find((p) => p.id === activeId) ?? profiles[0];

  // Auto-open edit form for freshly created (empty) profiles
  useEffect(() => {
    if (activeId === prevActiveId.current) return;
    prevActiveId.current = activeId;
    const p = profiles.find((x) => x.id === activeId);
    if (p && p.signals.length === 0 && p.search_terms.length === 0) {
      openEdit(p);
    }
  }, [activeId, profiles]);

  function openEdit(p = active) {
    setForm({
      name: p.name,
      signals: p.signals.join("\n"),
      search_terms: p.search_terms.join("\n"),
    });
    setEditing(true);
  }

  function cancelEdit() {
    setEditing(false);
    setForm(null);
  }

  async function saveEdit() {
    await onSave(active.id, {
      name: form.name.trim() || active.name,
      signals: form.signals.split("\n").map((s) => s.trim()).filter(Boolean),
      searchTerms: form.search_terms.split("\n").map((s) => s.trim()).filter(Boolean),
    });
    setEditing(false);
    setForm(null);
  }

  async function handleDelete() {
    if (!window.confirm(`Delete "${active.name}" and all its jobs?`)) return;
    await onDelete(active.id);
    setEditing(false);
  }

  if (!profiles.length) return null;

  return (
    <div className="ps">
      <div className="ps-header">
        <span className="ps-label">Profile</span>
        <div className="ps-controls">
          <select
            className="ps-select"
            value={activeId ?? ""}
            onChange={(e) => onSwitch(e.target.value)}
            disabled={editing}
          >
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          {!editing && (
            <>
              <button className="ps-icon-btn" onClick={() => openEdit()} title="Edit profile">✏</button>
              <button className="ps-icon-btn ps-icon-btn--add" onClick={onCreate} title="New profile">+</button>
            </>
          )}
        </div>
      </div>

      {editing && form && (
        <div className="ps-form">
          <div className="ps-field">
            <label className="ps-field-label">Name</label>
            <input
              className="ps-input"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div className="ps-field">
            <label className="ps-field-label">
              Relevance keywords <span className="ps-hint">— one per line</span>
            </label>
            <textarea
              className="ps-textarea"
              value={form.signals}
              onChange={(e) => setForm({ ...form, signals: e.target.value })}
              rows={7}
              spellCheck={false}
              placeholder={"python\nfastapi\ndocker\naws"}
            />
          </div>

          <div className="ps-field">
            <label className="ps-field-label">
              LinkedIn / Indeed searches <span className="ps-hint">— one per line</span>
            </label>
            <textarea
              className="ps-textarea"
              value={form.search_terms}
              onChange={(e) => setForm({ ...form, search_terms: e.target.value })}
              rows={3}
              spellCheck={false}
              placeholder={"python developer remote\npython backend remote"}
            />
          </div>

          <div className="ps-actions">
            <button className="ps-btn ps-btn--save" onClick={saveEdit}>Save</button>
            <button className="ps-btn ps-btn--cancel" onClick={cancelEdit}>Cancel</button>
            {profiles.length > 1 && (
              <button className="ps-btn ps-btn--delete" onClick={handleDelete}>Delete</button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
