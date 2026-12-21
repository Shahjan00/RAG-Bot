import Brand from "../Brand";
import { useState } from "react";
import { Link } from "react-router-dom";
import { login } from "../services/api";

export default function Login({ signIn }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await login({ email, password });
      signIn(result.data);
    } catch (err) {
      setError(
        typeof err.response?.data?.detail === "string"
          ? err.response.data.detail
          : "Login failed. Check your details and try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth-shell">
      <Brand />
      <section className="auth-main">
        <div className="auth-card">
          <span className="eyebrow">Welcome back</span>
          <h1>Log in to RAGBot</h1>
          <p>Open your workspace and pick up where you left off.</p>
          <form className="form-stack" onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@company.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                placeholder="Your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            {error && (
              <div className="form-error" role="alert">
                {error}
              </div>
            )}
            <button className="btn" disabled={busy}>
              {busy ? "Logging in..." : "Log in to your workspace"}
            </button>
          </form>
          <div className="auth-switch">
            New to RAGBot? <Link to="/register">Create an account</Link>
          </div>
          <p style={{ textAlign: "center", marginTop: 22 }}>
            <Link to="/" style={{ fontSize: 13, color: "var(--muted)" }}>
              ← Back to home
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
