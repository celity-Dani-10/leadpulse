import { Routes, Route, Navigate, Link, useNavigate } from "react-router-dom";
import { getMe, clearTokens } from "./api";
import PublicCaptureForm from "./pages/PublicCaptureForm.jsx";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import LeadDetail from "./pages/LeadDetail.jsx";

function RequireAuth({ children }) {
  const me = getMe();
  if (!me) return <Navigate to="/login" replace />;
  return children;
}

function TopBar() {
  const me = getMe();
  const navigate = useNavigate();
  return (
    <div className="topbar">
      <Link to="/" className="brand" style={{ color: "inherit", textDecoration: "none" }}>
        LeadPulse
      </Link>
      {me ? (
        <div className="who">
          {me.full_name || me.email} · <strong>{me.role}</strong>{" "}
          <button
            className="secondary"
            style={{ marginLeft: 10 }}
            onClick={() => {
              clearTokens();
              navigate("/login");
            }}
          >
            Log out
          </button>
        </div>
      ) : (
        <Link to="/login">Team login</Link>
      )}
    </div>
  );
}

export default function App() {
  return (
    <div className="app-shell">
      <TopBar />
      <Routes>
        <Route path="/" element={<PublicCaptureForm />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="/dashboard"
          element={
            <RequireAuth>
              <Dashboard />
            </RequireAuth>
          }
        />
        <Route
          path="/leads/:id"
          element={
            <RequireAuth>
              <LeadDetail />
            </RequireAuth>
          }
        />
      </Routes>
    </div>
  );
}
