import { useState } from "react";
import { submitPublicLead } from "../api";

const initial = { full_name: "", email: "", phone: "", company: "", message: "" };

export default function PublicCaptureForm() {
  const [form, setForm] = useState(initial);
  const [status, setStatus] = useState("idle"); // idle | sending | done | error
  const [error, setError] = useState("");

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setStatus("sending");
    setError("");
    try {
      await submitPublicLead(form);
      setStatus("done");
      setForm(initial);
    } catch (err) {
      setStatus("error");
      setError(err.message);
    }
  };

  if (status === "done") {
    return (
      <div className="container">
        <div className="card">
          <h2>Thanks — we got it.</h2>
          <p className="muted">Someone from our team will reach out shortly.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: 560 }}>
      <div className="card">
        <h2>Talk to us</h2>
        <p className="muted">Tell us a bit about what you need and we'll follow up.</p>
        <form onSubmit={submit}>
          <label>Full name</label>
          <input required value={form.full_name} onChange={update("full_name")} />

          <label>Email</label>
          <input required type="email" value={form.email} onChange={update("email")} />

          <label>Phone</label>
          <input value={form.phone} onChange={update("phone")} />

          <label>Company</label>
          <input value={form.company} onChange={update("company")} />

          <label>What are you looking for?</label>
          <textarea rows={4} value={form.message} onChange={update("message")} />

          {error && <div className="error">{error}</div>}

          <div style={{ marginTop: 16 }}>
            <button disabled={status === "sending"} type="submit">
              {status === "sending" ? "Sending…" : "Submit"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
