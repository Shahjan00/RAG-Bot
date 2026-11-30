import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  listDocuments,
  uploadDocument,
  deleteDocument,
  listChatbots,
  createChatbot,
  deleteChatbot,
  getSnippet,
  getStats,
  listConversations,
} from "../services/api";

export default function Dashboard() {
  const [tab, setTab] = useState("overview");
  const [stats, setStats] = useState(null);
  const [docs, setDocs] = useState([]);
  const [bots, setBots] = useState([]);
  const [convs, setConvs] = useState([]);
  const [file, setFile] = useState(null);
  const [botName, setBotName] = useState("");
  const [botModel, setBotModel] = useState("gemini-3.5-flash-lite");
  const [botLimit, setBotLimit] = useState(20);
  const [botWindow, setBotWindow] = useState(60);
  const [snippet, setSnippet] = useState("");
  const navigate = useNavigate();

  function loadAll() {
    getStats().then((r) => setStats(r.data)).catch(() => {});
    listDocuments().then((r) => setDocs(r.data)).catch(() => {});
    listChatbots().then((r) => setBots(r.data)).catch(() => {});
    listConversations().then((r) => setConvs(r.data)).catch(() => {});
  }

  useEffect(() => {
    loadAll();
  }, []);

  function logout() {
    localStorage.removeItem("token");
    navigate("/login");
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) return;
    const form = new FormData();
    form.append("uploaded_file", file);
    form.append("title", file.name);
    await uploadDocument(form);
    setFile(null);
    loadAll();
  }

  async function handleCreateBot(e) {
    e.preventDefault();
    await createChatbot({
      name: botName,
      model: botModel,
      rate_limit_per_minute: Number(botLimit),
      rate_limit_window: Number(botWindow),
    });
    setBotName("");
    loadAll();
  }

  async function handleSnippet(id) {
    const res = await getSnippet(id);
    setSnippet(res.data.script_tag);
  }

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h1>RAGBot Dashboard</h1>
        <button onClick={logout}>Log out</button>
      </div>
      <div style={{ display: "flex", gap: 8, marginBottom: 20 }}>
        <button onClick={() => setTab("overview")}>Overview</button>
        <button onClick={() => setTab("documents")}>Documents</button>
        <button onClick={() => setTab("chatbots")}>Chatbots</button>
        <button onClick={() => setTab("conversations")}>Conversations</button>
      </div>

      {tab === "overview" && stats && (
        <div>
          <p>Total documents: {stats.stats.total_documents}</p>
          <p>Processed documents: {stats.stats.processed_documents}</p>
          <p>Total conversations: {stats.stats.total_conversations}</p>
          <p>Total tokens: {stats.stats.total_tokens}</p>
          <p>Monthly tokens: {stats.stats.monthly_tokens}</p>
          <p>Remaining tokens: {stats.remaining_tokens}</p>
        </div>
      )}

      {tab === "documents" && (
        <div>
          <form onSubmit={handleUpload} style={{ display: "flex", gap: 8, marginBottom: 16 }}>
            <input type="file" accept=".txt,.pdf,.docx" onChange={(e) => setFile(e.target.files[0])} />
            <button type="submit">Upload</button>
          </form>
          {docs.map((d) => (
            <div key={d.id} style={{ display: "flex", justifyContent: "space-between", padding: 10, borderBottom: "1px solid #e5e7eb" }}>
              <span>{d.title} - {d.status}</span>
              <button onClick={async () => { await deleteDocument(d.id); loadAll(); }}>Delete</button>
            </div>
          ))}
        </div>
      )}

      {tab === "chatbots" && (
        <div>
          <form onSubmit={handleCreateBot} style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 20 }}>
            <input placeholder="Chatbot name" value={botName} onChange={(e) => setBotName(e.target.value)} required />
            <select value={botModel} onChange={(e) => setBotModel(e.target.value)}>
              <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite - cheap, fast</option>
              <option value="gemini-3.8-flash">gemini-3.8-flash - best, default</option>
              <option value="gemini-3.5-flash">gemini-3.5-flash</option>
              <option value="gemini-3.1-pro-preview">gemini-3.1-pro-preview - hard reasoning</option>
            </select>
            <input type="number" placeholder="Rate limit per minute" value={botLimit} onChange={(e) => setBotLimit(e.target.value)} />
            <input type="number" placeholder="Rate limit window seconds" value={botWindow} onChange={(e) => setBotWindow(e.target.value)} />
            <button type="submit">Create chatbot</button>
          </form>
          {snippet && <textarea value={snippet} readOnly rows={4} style={{ marginBottom: 16 }} />}
          {bots.map((b) => (
            <div key={b.id} style={{ display: "flex", justifyContent: "space-between", padding: 10, borderBottom: "1px solid #e5e7eb" }}>
              <span>{b.name} - {b.model} - {b.rate_limit_per_minute}/min</span>
              <span style={{ display: "flex", gap: 8 }}>
                <button onClick={() => handleSnippet(b.id)}>Snippet</button>
                <button onClick={async () => { await deleteChatbot(b.id); loadAll(); }}>Delete</button>
              </span>
            </div>
          ))}
        </div>
      )}

      {tab === "conversations" && (
        <div>
          {convs.map((c) => (
            <div key={c.id} style={{ padding: 10, borderBottom: "1px solid #e5e7eb" }}>
              <p><b>Q:</b> {c.question}</p>
              <p><b>A:</b> {c.answer}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}