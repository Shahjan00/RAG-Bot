import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { login } from "../services/api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  async function handleSubmit(event) {
    event.preventDefault(); setError(""); setBusy(true);
    try { const result = await login({ email, password }); localStorage.setItem("token", result.data.token); navigate("/dashboard"); }
    catch (err) { setError(err.response?.data?.detail || "Login failed. Check your details and try again."); }
    finally { setBusy(false); }
  }
  return <main className="auth-shell"><aside className="auth-side"><Link className="brand" to="/"><span className="brand-mark">R</span> ragbot</Link><div className="auth-promo"><span className="eyebrow" style={{color:"#f1c76b"}}>Knowledge, put to work</span><h2>Good answers start with what you know.</h2><p>Keep the information your customers need close at hand, with an assistant grounded in your business documents.</p><div className="auth-badge">100% grounded across 12 out of 12 evaluation questions.</div></div><span style={{fontSize:12,color:"#cbd7ce"}}>Helpful answers, built around your business.</span></aside><section className="auth-main"><div className="auth-card"><span className="eyebrow">Welcome back</span><h1>Log in to RAGBot</h1><p>Open your workspace and pick up where you left off.</p><form className="form-stack" onSubmit={handleSubmit}><div className="field"><label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" placeholder="you@company.com" value={email} onChange={(event) => setEmail(event.target.value)} required/></div><div className="field"><label htmlFor="password">Password</label><input id="password" type="password" autoComplete="current-password" placeholder="Your password" value={password} onChange={(event) => setPassword(event.target.value)} required/></div>{error && <div className="form-error" role="alert">{error}</div>}<button className="btn btn-coral" disabled={busy}>{busy ? "Logging in..." : "Log in to your workspace ↗"}</button></form><div className="auth-switch">New to RAGBot? <Link to="/register">Create an account</Link></div><p style={{textAlign:"center",marginTop:22}}><Link to="/" style={{fontSize:13,color:"var(--muted)"}}>← Back to home</Link></p></div></section></main>;
}
