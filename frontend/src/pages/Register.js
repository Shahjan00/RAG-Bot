import Brand from "../Brand";
import { useState } from "react";
import { Link } from "react-router-dom";
import { register } from "../services/api";

export default function Register({ signIn }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    if (password !== passwordConfirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      const result = await register({
        email,
        password,
        password_confirm: passwordConfirm,
        business_name: businessName.trim(),
        first_name: firstName,
        last_name: lastName,
      });
      signIn(result.data);
    } catch (err) {
      setError(
        typeof err.response?.data?.detail === "string"
          ? err.response.data.detail
          : "Registration failed. Please try again.",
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
          <span className="eyebrow">Get started</span>
          <h1>Create your workspace</h1>
          <p>Set up your account. You can add documents and assistants next.</p>
          <form className="form-stack" onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="business">Business name</label>
              <input
                id="business"
                required
                pattern=".*\S.*"
                autoComplete="organization"
                placeholder="Northstar Supply"
                value={businessName}
                onChange={(event) => setBusinessName(event.target.value)}
              />
            </div>
            <div className="form-pair">
              <div className="field">
                <label htmlFor="first">First name</label>
                <input
                  id="first"
                  autoComplete="given-name"
                  placeholder="First name"
                  value={firstName}
                  onChange={(event) => setFirstName(event.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="last">Last name</label>
                <input
                  id="last"
                  autoComplete="family-name"
                  placeholder="Last name"
                  value={lastName}
                  onChange={(event) => setLastName(event.target.value)}
                />
              </div>
            </div>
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
                autoComplete="new-password"
                placeholder="Create a password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="confirm">Confirm password</label>
              <input
                id="confirm"
                type="password"
                autoComplete="new-password"
                placeholder="Enter it again"
                value={passwordConfirm}
                onChange={(event) => setPasswordConfirm(event.target.value)}
                required
              />
            </div>
            {error && (
              <div className="form-error" role="alert">
                {error}
              </div>
            )}
            <button className="btn" disabled={busy}>
              {busy ? "Creating workspace..." : "Create account"}
            </button>
          </form>
          <div className="auth-switch">
            Already have an account? <Link to="/login">Log in</Link>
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
