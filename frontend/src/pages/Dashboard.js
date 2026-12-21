import { useEffect, useState } from "react";
import Brand from "../Brand";
import {
  LayoutDashboard,
  Files,
  Bot,
  MessagesSquare,
  LogOut,
  Plus,
  ArrowRight,
  Coins,
} from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import {
  listDocuments,
  uploadDocument,
  deleteDocument,
  listChatbots,
  createChatbot,
  updateChatbot,
  deleteChatbot,
  getSnippet,
  getStats,
  listConversations,
} from "../services/api";

const models = [
  "gemini-3.5-flash-lite",
  "gemini-3.8-flash",
  "gemini-3.5-flash",
  "gemini-3.1-pro-preview",
];
const blankBot = {
  name: "",
  model: "",
  system_instructions:
    "You are a friendly customer support assistant for this business. Help customers warmly, clearly, and concisely. If you do not have the answer, briefly apologize and ask the customer to contact our team for help. Never mention documents, context, or provided information, and never reply with only I do not know.",
  temperature: 0,
  rate_limit_per_minute: 20,
  rate_limit_window: 60,
};

const nav = [
  ["overview", "Overview", LayoutDashboard],
  ["documents", "Documents", Files],
  ["chatbots", "Chatbots", Bot],
  ["conversations", "Conversations", MessagesSquare],
];
export default function Dashboard({ user, logout }) {
  const [params] = useSearchParams();
  const [tab, title] = nav.find(([key]) => params.get("tab") === key) || nav[0];
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState({});
  const loaded = result.tab === tab && result.revision === revision;
  const { stats, docs = [], bots = [], convs = [], failed } = result;
  const [file, setFile] = useState(null);
  const [bot, setBot] = useState(blankBot);
  const [editingId, setEditingId] = useState(null);
  const [snippets, setSnippets] = useState({});
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  function refresh() {
    setRevision((value) => value + 1);
  }
  useEffect(() => {
    let active = true;
    async function load() {
      if (tab === "documents") return { docs: (await listDocuments()).data };
      if (tab === "chatbots") return { bots: (await listChatbots()).data };
      if (tab === "conversations")
        return { convs: (await listConversations()).data };
      const [{ data: stats }, { data: bots }] = await Promise.all([
        getStats(),
        listChatbots(),
      ]);
      return { stats, bots, convs: stats.recent_conversations };
    }
    load()
      .then((data) => {
        if (active) setResult({ tab, revision, ...data });
      })
      .catch(() => {
        if (active) setResult({ tab, revision, failed: true });
      });
    return () => {
      active = false;
    };
  }, [tab, revision]);
  useEffect(() => {
    setNotice("");
    setFile(null);
    window.scrollTo(0, 0);
  }, [tab]);

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setNotice("");
    try {
      const form = new FormData();
      form.append("uploaded_file", file);
      form.append("title", file.name);
      await uploadDocument(form);
      setFile(null);
      e.target.reset();
      setNotice("Document uploaded.");
      refresh();
    } catch (error) {
      setNotice(
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : "Upload failed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function handleBotSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const payload = {
        ...bot,
        temperature: Number(bot.temperature),
        rate_limit_per_minute: Number(bot.rate_limit_per_minute),
        rate_limit_window: Number(bot.rate_limit_window),
      };
      if (editingId) await updateChatbot(editingId, payload);
      else await createChatbot(payload);
      setBot(blankBot);
      setEditingId(null);
      setNotice(editingId ? "Chatbot updated." : "Chatbot created.");
      refresh();
    } catch (error) {
      setNotice(
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : "Could not save chatbot.",
      );
    } finally {
      setBusy(false);
    }
  }
  function startEdit(item) {
    setBot({ ...blankBot, ...item });
    setEditingId(item.id);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  async function copySnippet(id) {
    try {
      const response = await getSnippet(id);
      const code = response.data.script_tag;
      setSnippets((old) => ({ ...old, [id]: code }));
      await navigator.clipboard.writeText(code);
      setNotice("Embed snippet copied.");
    } catch {
      setNotice("Could not copy the embed snippet.");
    }
  }
  async function removeDocument(id) {
    if (!window.confirm("Delete this document from your knowledge base?"))
      return;
    try {
      await deleteDocument(id);
      refresh();
    } catch (error) {
      setNotice(
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : "Could not delete document.",
      );
    }
  }
  async function removeBot(id) {
    if (
      !window.confirm(
        "Delete this chatbot? Its website widget will stop working.",
      )
    )
      return;
    try {
      await deleteChatbot(id);
      if (editingId === id) {
        setEditingId(null);
        setBot(blankBot);
      }
      setSnippets((old) => {
        const next = { ...old };
        delete next[id];
        return next;
      });
      refresh();
    } catch (error) {
      setNotice(
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : "Could not delete chatbot.",
      );
    }
  }

  const values = stats?.stats;
  const used = values?.monthly_tokens;
  const limit = used + stats?.remaining_tokens;
  const cards = [
    ["Documents", values?.total_documents, Files, "documents"],
    ["Chatbots", bots.length, Bot, "chatbots"],
    [
      "Conversations",
      values?.total_conversations,
      MessagesSquare,
      "conversations",
    ],
  ];
  return (
    <div className="dashboard">
      <aside className="dash-sidebar">
        <Brand />
        <nav className="side-nav">
          {nav.map(([key, label, Icon]) => (
            <Link
              key={key}
              aria-current={key === tab ? "page" : undefined}
              to={key === "overview" ? "/dashboard" : "?tab=" + key}
            >
              <Icon />
              {label}
            </Link>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <button onClick={logout}>
            <LogOut />
            Log out
          </button>
        </div>
      </aside>
      <main className="dash-main">
        <header className="dash-top">
          <strong>Workspace</strong>
          <span>{user.email}</span>
        </header>
        <div className="dash-content">
          <div className="dash-heading">
            <div>
              <h1>{title}</h1>
              <p>
                {
                  {
                    overview: "Track your assistants, documents and usage.",
                    documents:
                      "Manage the files your assistants use to answer questions.",
                    chatbots:
                      "Configure assistants and copy their website embed code.",
                    conversations: "Review the questions your customers ask.",
                  }[tab]
                }
              </p>
            </div>
            {tab === "overview" && (
              <Link className="btn" to="?tab=documents">
                <Plus />
                Add documents
              </Link>
            )}
          </div>
          {notice && (
            <p className="notice" role="status">
              {notice}
            </p>
          )}
          {loaded && failed ? (
            <div className="panel" role="alert">
              <p>
                {user.business_id
                  ? "Couldn’t load this section."
                  : "This account has no business linked. Contact your administrator."}
              </p>
              <button className="small-btn" onClick={refresh}>
                Try again
              </button>
            </div>
          ) : !loaded ? (
            <p role="status">Loading workspace…</p>
          ) : (
            <>
              {tab === "overview" && values && (
                <>
                  <div className="stat-grid">
                    {cards.map(([label, value, Icon, key]) => (
                      <Link className="stat-card" key={key} to={"?tab=" + key}>
                        <Icon size={21} />
                        {label}
                        <strong>{value.toLocaleString()}</strong>
                      </Link>
                    ))}
                  </div>
                  <section className="panel">
                    <h3>
                      <Coins size={20} />
                      Monthly token usage
                    </h3>
                    <p>
                      {used.toLocaleString()} of {limit.toLocaleString()} tokens
                      used
                    </p>
                    <progress
                      aria-label="Monthly token usage"
                      max={limit || 1}
                      value={used}
                    />
                    <div className="row-meta">
                      {stats.remaining_tokens.toLocaleString()} remaining ·{" "}
                      {values.total_tokens.toLocaleString()} tokens used all
                      time
                    </div>
                  </section>
                  <section className="panel">
                    <h3>Recent conversations</h3>
                    {convs.length ? (
                      convs.slice(0, 3).map((item) => (
                        <Link
                          key={item.id}
                          className="list-row"
                          to="?tab=conversations"
                        >
                          {item.question}
                          <ArrowRight size={17} />
                        </Link>
                      ))
                    ) : (
                      <div className="empty-state">
                        Customer questions will appear here once your chatbot is
                        live.
                        <Link className="small-btn" to="?tab=chatbots">
                          {bots.length ? "Manage chatbots" : "Create a chatbot"}
                          <ArrowRight size={15} />
                        </Link>
                      </div>
                    )}
                  </section>
                </>
              )}
              {tab === "documents" && (
                <>
                  <section className="panel">
                    <h3>Upload a document</h3>
                    <form className="upload-row" onSubmit={handleUpload}>
                      <input
                        aria-label="Document"
                        type="file"
                        disabled={busy}
                        accept=".txt,.pdf,.docx"
                        onChange={(e) => setFile(e.target.files?.[0] || null)}
                        required
                      />
                      <button className="btn" disabled={busy}>
                        {busy ? "Uploading..." : "Upload file"}
                      </button>
                    </form>
                    <p className="row-meta">
                      Supported formats: TXT, PDF, DOCX
                    </p>
                  </section>
                  <section className="panel">
                    <h3>
                      Your documents ·{" "}
                      {docs.filter((doc) => doc.status === "completed").length}{" "}
                      processed
                    </h3>
                    {docs.length ? (
                      <div className="table-list">
                        {docs.map((doc) => (
                          <div className="list-row" key={doc.id}>
                            <div className="row-main">
                              <strong>{doc.title}</strong>
                              <div className="row-meta">
                                <span
                                  className="status-pill"
                                  data-status={doc.status}
                                >
                                  {doc.status}
                                </span>
                                {doc.error ? ` · ${doc.error}` : ""}
                              </div>
                            </div>
                            <button
                              className="small-btn danger"
                              onClick={() => removeDocument(doc.id)}
                            >
                              Delete
                            </button>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="empty-state">
                        No documents yet. Upload a file to get started.
                      </div>
                    )}
                  </section>
                </>
              )}
              {tab === "chatbots" && (
                <div className="bot-grid">
                  <section className="panel">
                    <h3>{editingId ? "Edit chatbot" : "Create a chatbot"}</h3>
                    <form className="bot-form" onSubmit={handleBotSubmit}>
                      <label>
                        Chatbot name
                        <input
                          value={bot.name}
                          onChange={(e) =>
                            setBot({ ...bot, name: e.target.value })
                          }
                          placeholder="Customer support"
                          required
                        />
                      </label>
                      <label>
                        System instructions
                        <textarea
                          value={bot.system_instructions}
                          onChange={(e) =>
                            setBot({
                              ...bot,
                              system_instructions: e.target.value,
                            })
                          }
                        />
                      </label>
                      <label>
                        Model
                        <select
                          value={bot.model}
                          onChange={(e) =>
                            setBot({ ...bot, model: e.target.value })
                          }
                        >
                          <option value="">Server default</option>
                          {bot.model && !models.includes(bot.model) && (
                            <option value={bot.model}>{bot.model}</option>
                          )}
                          {models.map((model) => (
                            <option key={model} value={model}>
                              {model}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Temperature
                        <input
                          type="number"
                          min="0"
                          max="2"
                          step="0.1"
                          value={bot.temperature}
                          onChange={(e) =>
                            setBot({ ...bot, temperature: e.target.value })
                          }
                        />
                      </label>
                      <div className="form-pair">
                        <label>
                          Rate limit per minute
                          <input
                            type="number"
                            min="1"
                            value={bot.rate_limit_per_minute}
                            onChange={(e) =>
                              setBot({
                                ...bot,
                                rate_limit_per_minute: e.target.value,
                              })
                            }
                          />
                        </label>
                        <label>
                          Limit window (seconds)
                          <input
                            type="number"
                            min="1"
                            value={bot.rate_limit_window}
                            onChange={(e) =>
                              setBot({
                                ...bot,
                                rate_limit_window: e.target.value,
                              })
                            }
                          />
                        </label>
                      </div>
                      <button className="btn" disabled={busy}>
                        {busy
                          ? "Saving..."
                          : editingId
                            ? "Save changes"
                            : "Create chatbot"}
                      </button>
                      {editingId && (
                        <button
                          type="button"
                          className="small-btn"
                          onClick={() => {
                            setBot(blankBot);
                            setEditingId(null);
                          }}
                        >
                          Cancel editing
                        </button>
                      )}
                    </form>
                  </section>
                  <section className="panel">
                    <h3>Your chatbots</h3>
                    {bots.length ? (
                      bots.map((item) => (
                        <article className="bot-card" key={item.id}>
                          <div className="row-main">
                            <strong>{item.name}</strong>
                            <div className="row-meta">
                              {item.model} · {item.rate_limit_per_minute}{" "}
                              requests per minute
                            </div>
                          </div>
                          <div
                            className="row-actions"
                            style={{ marginTop: 12 }}
                          >
                            <button
                              className="small-btn"
                              onClick={() => copySnippet(item.id)}
                            >
                              Copy snippet
                            </button>
                            <button
                              className="small-btn"
                              onClick={() => startEdit(item)}
                            >
                              Edit
                            </button>
                            <button
                              className="small-btn danger"
                              onClick={() => removeBot(item.id)}
                            >
                              Delete
                            </button>
                          </div>
                          {snippets[item.id] && (
                            <div className="snippet-box">
                              <textarea value={snippets[item.id]} readOnly />
                              <button
                                className="small-btn"
                                onClick={() => copySnippet(item.id)}
                              >
                                Copy again
                              </button>
                            </div>
                          )}
                        </article>
                      ))
                    ) : (
                      <div className="empty-state">
                        Create your first chatbot to get started.
                      </div>
                    )}
                  </section>
                </div>
              )}
              {tab === "conversations" && (
                <section className="panel">
                  <h3>Customer conversations</h3>
                  {convs.length ? (
                    convs.map((item) => (
                      <article className="conversation" key={item.id}>
                        <div className="row-meta">Conversation #{item.id}</div>
                        <p>
                          <strong>Question</strong>
                          <br />
                          {item.question}
                        </p>
                        <p>
                          <strong>Answer</strong>
                          <br />
                          {item.answer}
                        </p>
                      </article>
                    ))
                  ) : (
                    <div className="empty-state">
                      No conversations yet. They will show up here when
                      customers start chatting.
                    </div>
                  )}
                </section>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}
