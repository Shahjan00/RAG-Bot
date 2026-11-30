import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { listDocuments, uploadDocument, deleteDocument, listChatbots, createChatbot, updateChatbot, deleteChatbot, getSnippet, getStats, listConversations } from "../services/api";

const models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-pro-preview"];
const blankBot = { name: "", model: models[0], system_instructions: "You are a helpful assistant for question answering over business documents. Answer using only the context provided. If the context does not contain the answer, say you do not know.", temperature: 0, rate_limit_per_minute: 20, rate_limit_window: 60 };

export default function Dashboard() {
  const [tab, setTab] = useState("overview");
  const [stats, setStats] = useState(null);
  const [docs, setDocs] = useState([]);
  const [bots, setBots] = useState([]);
  const [convs, setConvs] = useState([]);
  const [file, setFile] = useState(null);
  const [bot, setBot] = useState(blankBot);
  const [editingId, setEditingId] = useState(null);
  const [snippets, setSnippets] = useState({});
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const navigate = useNavigate();

  async function loadAll() {
    const results = await Promise.allSettled([getStats(), listDocuments(), listChatbots(), listConversations()]);
    if (results[0].status === "fulfilled") setStats(results[0].value.data);
    if (results[1].status === "fulfilled") setDocs(results[1].value.data);
    if (results[2].status === "fulfilled") setBots(results[2].value.data);
    if (results[3].status === "fulfilled") setConvs(results[3].value.data);
  }
  useEffect(() => { loadAll(); }, []);
  function logout() { localStorage.removeItem("token"); navigate("/login"); }
  async function handleUpload(e) {
    e.preventDefault(); if (!file) return;
    setBusy(true); setNotice("");
    try { const form = new FormData(); form.append("uploaded_file", file); form.append("title", file.name); await uploadDocument(form); setFile(null); e.target.reset(); setNotice("Document uploaded."); await loadAll(); }
    catch (error) { setNotice(error.response?.data?.detail || "Upload failed. Please try again."); }
    finally { setBusy(false); }
  }
  async function handleBotSubmit(e) {
    e.preventDefault(); setBusy(true); setNotice("");
    try {
      const payload = { ...bot, temperature: Number(bot.temperature), rate_limit_per_minute: Number(bot.rate_limit_per_minute), rate_limit_window: Number(bot.rate_limit_window) };
      if (editingId) await updateChatbot(editingId, payload); else await createChatbot(payload);
      setBot(blankBot); setEditingId(null); setNotice(editingId ? "Chatbot updated." : "Chatbot created."); await loadAll();
    } catch (error) { setNotice(error.response?.data?.detail || "Could not save chatbot."); }
    finally { setBusy(false); }
  }
  function startEdit(item) { setBot({ ...blankBot, ...item }); setEditingId(item.id); window.scrollTo({ top: 0, behavior: "smooth" }); }
  async function copySnippet(id) {
    try { const response = await getSnippet(id); const code = response.data.script_tag; setSnippets((old) => ({ ...old, [id]: code })); await navigator.clipboard.writeText(code); setNotice("Embed snippet copied."); }
    catch { setNotice("Could not copy the embed snippet."); }
  }
  async function removeDocument(id) { try { await deleteDocument(id); await loadAll(); } catch (error) { setNotice(error.response?.data?.detail || "Could not delete document."); } }
  async function removeBot(id) { try { await deleteChatbot(id); setSnippets((old) => { const next = { ...old }; delete next[id]; return next; }); await loadAll(); } catch (error) { setNotice(error.response?.data?.detail || "Could not delete chatbot."); } }
  const nav = [["overview", "Overview"], ["documents", "Documents"], ["chatbots", "Chatbots"], ["conversations", "Conversations"]];
  const values = stats?.stats || {};
  const cards = [["Total documents", values.total_documents], ["Processed documents", values.processed_documents], ["Total conversations", values.total_conversations], ["Total tokens", values.total_tokens], ["Monthly tokens", values.monthly_tokens], ["Remaining tokens", stats?.remaining_tokens]];
  return <div className="dashboard">
    <aside className="dash-sidebar"><a href="/" className="brand"><span className="brand-mark">R</span> ragbot</a><nav className="side-nav">{nav.map(([key, label]) => <button key={key} className={tab === key ? "active" : ""} onClick={() => { setTab(key); setNotice(""); }}>{label}</button>)}</nav><div className="sidebar-bottom"><button onClick={logout}>Log out</button></div></aside>
    <nav className="mobile-nav">{nav.map(([key, label]) => <button key={key} className={tab === key ? "active" : ""} onClick={() => { setTab(key); setNotice(""); }}>{label}</button>)}<button onClick={logout}>Log out</button></nav>
    <main className="dash-main"><header className="dash-top"><h1>Workspace</h1><span>RAGBot dashboard</span></header><div className="dash-content">
      <div className="dash-heading"><div><span className="eyebrow">Your workspace</span><h2>{nav.find(([key]) => key === tab)?.[1]}</h2><p>Manage your knowledge, assistants, and customer questions.</p></div>{tab === "overview" && <button className="btn btn-dark" onClick={() => setTab("documents")}>Add documents ↗</button>}</div>
      {notice && <p className="form-error" role="status">{notice}</p>}
      {tab === "overview" && <div className="stat-grid">{cards.map(([label, value]) => <article className="stat-card" key={label}><span>{label}</span><strong>{Number(value || 0).toLocaleString()}</strong></article>)}</div>}
      {tab === "documents" && <><section className="panel"><h3>Upload a document</h3><form className="upload-row" onSubmit={handleUpload}><input type="file" accept=".txt,.pdf,.docx" onChange={(e) => setFile(e.target.files?.[0] || null)} required/><button className="btn btn-coral" disabled={busy}>{busy ? "Uploading..." : "Upload file"}</button></form><p className="row-meta">Supported formats: TXT, PDF, DOCX</p></section><section className="panel"><h3>Your documents</h3>{docs.length ? <div className="table-list">{docs.map((doc) => <div className="list-row" key={doc.id}><div className="row-main"><strong>{doc.title}</strong><div className="row-meta"><span className="status-pill">{doc.status}</span>{doc.error ? ` · ${doc.error}` : ""}</div></div><button className="small-btn danger" onClick={() => removeDocument(doc.id)}>Delete</button></div>)}</div> : <div className="empty-state">No documents yet. Upload a file to get started.</div>}</section></>}
      {tab === "chatbots" && <div className="bot-grid"><section className="panel"><h3>{editingId ? "Edit chatbot" : "Create a chatbot"}</h3><form className="bot-form" onSubmit={handleBotSubmit}><label>Chatbot name<input value={bot.name} onChange={(e) => setBot({ ...bot, name: e.target.value })} placeholder="Customer support" required/></label><label>System instructions<textarea value={bot.system_instructions} onChange={(e) => setBot({ ...bot, system_instructions: e.target.value })}/></label><label>Model<select value={bot.model} onChange={(e) => setBot({ ...bot, model: e.target.value })}>{models.map((model) => <option key={model} value={model}>{model}</option>)}</select></label><label>Temperature<input type="number" min="0" max="2" step="0.1" value={bot.temperature} onChange={(e) => setBot({ ...bot, temperature: e.target.value })}/></label><div className="form-pair"><label>Rate limit per minute<input type="number" min="1" value={bot.rate_limit_per_minute} onChange={(e) => setBot({ ...bot, rate_limit_per_minute: e.target.value })}/></label><label>Limit window (seconds)<input type="number" min="1" value={bot.rate_limit_window} onChange={(e) => setBot({ ...bot, rate_limit_window: e.target.value })}/></label></div><button className="btn btn-coral" disabled={busy}>{busy ? "Saving..." : editingId ? "Save changes" : "Create chatbot"}</button>{editingId && <button type="button" className="small-btn" onClick={() => { setBot(blankBot); setEditingId(null); }}>Cancel editing</button>}</form></section><section className="panel"><h3>Your chatbots</h3>{bots.length ? bots.map((item) => <article className="bot-card" key={item.id}><div className="row-main"><strong>{item.name}</strong><div className="row-meta">{item.model} · {item.rate_limit_per_minute} requests per minute</div></div><div className="row-actions" style={{marginTop:12}}><button className="small-btn" onClick={() => copySnippet(item.id)}>Copy snippet</button><button className="small-btn" onClick={() => startEdit(item)}>Edit</button><button className="small-btn danger" onClick={() => removeBot(item.id)}>Delete</button></div>{snippets[item.id] && <div className="snippet-box"><textarea value={snippets[item.id]} readOnly/><button className="small-btn" onClick={() => navigator.clipboard.writeText(snippets[item.id]).then(() => setNotice("Embed snippet copied."))}>Copy again</button></div>}</article>) : <div className="empty-state">Create your first chatbot to get started.</div>}</section></div>}
      {tab === "conversations" && <section className="panel"><h3>Customer conversations</h3>{convs.length ? convs.map((item) => <article className="conversation" key={item.id}><div className="row-meta">Conversation #{item.id}</div><p><strong>Question</strong><br/>{item.question}</p><p><strong>Answer</strong><br/>{item.answer}</p></article>) : <div className="empty-state">No conversations yet. They will show up here when customers start chatting.</div>}</section>}
    </div></main>
  </div>;
}
