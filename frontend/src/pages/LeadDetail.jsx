import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { apiFetch, getMe } from "../api";
import StatusBadge from "../components/StatusBadge.jsx";

const STATUS_OPTIONS = ["new", "contacted", "qualified", "won", "lost"];

export default function LeadDetail() {
  const { id } = useParams();
  const me = getMe();
  const [lead, setLead] = useState(null);
  const [users, setUsers] = useState([]);
  const [noteText, setNoteText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Server enforces this too — this is just so members don't see controls
  // they can't use. Never trust this flag alone for anything sensitive.
  const canEdit = lead && (me.role === "admin" || lead.assigned_to?.id === me.id);

  const load = () => apiFetch(`/leads/${id}/`).then(setLead).catch((e) => setError(e.message));

  useEffect(() => {
    load();
    if (me.role === "admin") {
      apiFetch("/users/").then(setUsers).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const updateStatus = async (status) => {
    setBusy(true);
    setError("");
    try {
      await apiFetch(`/leads/${id}/`, { method: "PATCH", body: JSON.stringify({ status }) });
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const assign = async (userId) => {
    setBusy(true);
    setError("");
    try {
      await apiFetch(`/leads/${id}/assign/`, {
        method: "POST",
        body: JSON.stringify({ user_id: userId || null }),
      });
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const addNote = async (e) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setBusy(true);
    setError("");
    try {
      await apiFetch(`/leads/${id}/notes/`, { method: "POST", body: JSON.stringify({ content: noteText }) });
      setNoteText("");
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (error && !lead) {
    return (
      <div className="container">
        <div className="error">{error}</div>
      </div>
    );
  }
  if (!lead) return <div className="container muted">Loading…</div>;

  return (
    <div className="container">
      <Link to="/dashboard" className="muted">
        ← Back to dashboard
      </Link>

      <div className="card" style={{ marginTop: 14 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2 style={{ margin: 0 }}>{lead.full_name}</h2>
            <p className="muted" style={{ margin: "4px 0" }}>
              {lead.email} {lead.phone && `· ${lead.phone}`} {lead.company && `· ${lead.company}`}
            </p>
          </div>
          <StatusBadge status={lead.status} />
        </div>

        {lead.message && <p style={{ marginTop: 10 }}>{lead.message}</p>}

        {error && <div className="error">{error}</div>}

        <div style={{ display: "flex", gap: 24, marginTop: 16, flexWrap: "wrap" }}>
          <div style={{ flex: "1 1 200px" }}>
            <label>Status</label>
            <select value={lead.status} disabled={!canEdit || busy} onChange={(e) => updateStatus(e.target.value)}>
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {!canEdit && <p className="muted">Only the assigned member or an admin can change this.</p>}
          </div>

          {me.role === "admin" && (
            <div style={{ flex: "1 1 200px" }}>
              <label>Assigned to</label>
              <select value={lead.assigned_to?.id || ""} disabled={busy} onChange={(e) => assign(e.target.value)}>
                <option value="">Unassigned</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.email} ({u.role})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      <div style={{ display: "flex", gap: 18, marginTop: 18, flexWrap: "wrap" }}>
        <div className="card" style={{ flex: "1 1 320px" }}>
          <h3 style={{ marginTop: 0 }}>Notes</h3>
          {canEdit && (
            <form onSubmit={addNote} style={{ marginBottom: 14 }}>
              <textarea
                rows={3}
                placeholder="Add a note…"
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
              />
              <button style={{ marginTop: 8 }} disabled={busy} type="submit">
                Add note
              </button>
            </form>
          )}
          {lead.notes.length === 0 && <p className="muted">No notes yet.</p>}
          {lead.notes.map((n) => (
            <div key={n.id} className="note-item">
              <div>{n.content}</div>
              <div className="muted">
                {n.author?.email || "Unknown"} · {new Date(n.created_at).toLocaleString()}
              </div>
            </div>
          ))}
        </div>

        <div className="card" style={{ flex: "1 1 320px" }}>
          <h3 style={{ marginTop: 0 }}>Activity trail</h3>
          {lead.activity.length === 0 && <p className="muted">No activity yet.</p>}
          {lead.activity.map((a) => (
            <div key={a.id} className="activity-item">
              <strong>{a.action.replace("_", " ")}</strong> — {a.detail}
              <div className="muted">
                {a.actor?.email || "system"} · {new Date(a.created_at).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
