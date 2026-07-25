import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: 380 }}>
      <div className="card">
        <h2>Team login</h2>
        <form onSubmit={submit}>
          <label>Email</label>
          <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <label>Password</label>
          <input required type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <div className="error">{error}</div>}
          <div style={{ marginTop: 16 }}>
            <button disabled={loading} type="submit">
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </div>
        </form>
        <p className="muted" style={{ marginTop: 14 }}>
          Demo: admin@demo.com / DemoAdmin123! or member@demo.com / DemoMember123!
        </p>
      </div>
    </div>
  );
}
