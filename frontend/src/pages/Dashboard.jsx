import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, getMe } from "../api";
import StatusBadge from "../components/StatusBadge.jsx";

const STATUS_OPTIONS = ["new", "contacted", "qualified", "won", "lost"];

export default function Dashboard() {
  const me = getMe();
  const navigate = useNavigate();
  const [leads, setLeads] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const pageSize = 10;

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("page", page);
    if (status) params.set("status", status);
    if (search) params.set("search", search);

    setLoading(true);
    apiFetch(`/leads/?${params.toString()}`)
      .then((data) => {
        setLeads(data.results);
        setCount(data.count);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [page, status, search]);

  const totalPages = Math.max(1, Math.ceil(count / pageSize));

  return (
    <div className="container">
      <div className="filters">
        <div>
          <label>Status</label>
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label>Search</label>
          <input
            placeholder="Name, email, or company"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </div>

      <div className="card">
        {error && <div className="error">{error}</div>}
        {loading ? (
          <p className="muted">Loading…</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Company</th>
                <th>Status</th>
                <th>Assigned to</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {leads.map((lead) => (
                <tr key={lead.id} className="clickable" onClick={() => navigate(`/leads/${lead.id}`)}>
                  <td>{lead.full_name}</td>
                  <td>{lead.company || "—"}</td>
                  <td>
                    <StatusBadge status={lead.status} />
                  </td>
                  <td>{lead.assigned_to ? lead.assigned_to.email : <span className="muted">Unassigned</span>}</td>
                  <td className="muted">{new Date(lead.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
              {leads.length === 0 && (
                <tr>
                  <td colSpan={5} className="muted">
                    No leads match these filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}

        <div className="pager">
          <button className="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Prev
          </button>
          <span className="muted" style={{ alignSelf: "center" }}>
            Page {page} of {totalPages}
          </span>
          <button className="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
