import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Sparkles,
  ArrowRight,
  CirclePlay,
  Files,
  SlidersHorizontal,
  ChartNoAxesCombined,
  FileText,
  SendHorizontal,
  RotateCcw,
  Bot,
  Check,
  CodeXml,
  UploadCloud,
} from "lucide-react";
import Brand from "../Brand";

const examples = [
  [
    "Do you offer free shipping?",
    "Yes! Orders over $75 ship free within the continental US. Most orders arrive in 3–5 business days.",
    "Shipping policy.pdf",
    /ship|delivery|arrive/,
  ],
  [
    "Can I return my order?",
    "You can return unused items within 30 days of delivery. Include your order number when requesting a return.",
    "Returns.pdf",
    /return|refund|exchange/,
  ],
  [
    "How do I track my order?",
    "Open the tracking link in your shipping confirmation email to see the latest update from the carrier.",
    "Order tracking.pdf",
    /track|status|where/,
  ],
];
function Demo() {
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState(examples[0]);
  function ask(e) {
    e.preventDefault();
    const question = message.trim();
    if (!question) return;
    const match = [examples[2], examples[1], examples[0]].find((item) =>
      item[3].test(question.toLowerCase()),
    );
    setChat([
      question,
      match?.[1] ||
        "This demo covers shipping, returns and tracking. Try asking “Can I return my order?”",
      match?.[2],
    ]);
    setMessage("");
  }
  return (
    <section className="demo" aria-label="Sample support chat">
      <header>
        <span className="avatar">
          <Bot />
        </span>
        <div>
          <strong>Support Assistant</strong>
          <small>Online · Demo</small>
        </div>
        <button
          title="Reset demo"
          aria-label="Reset demo"
          onClick={() => {
            setChat(examples[0]);
            setMessage("");
          }}
        >
          <RotateCcw size={17} />
        </button>
      </header>
      <div className="thread" aria-live="polite">
        <div className="question">{chat[0]}</div>
        <div className="reply">
          <span className="avatar">
            <Bot size={18} />
          </span>
          <div>
            <div className="answer">{chat[1]}</div>
            {chat[2] && (
              <span className="source">
                <FileText size={14} />
                {chat[2]}
              </span>
            )}
          </div>
        </div>
      </div>
      <form onSubmit={ask}>
        <input
          aria-label="Ask a sample question"
          placeholder="Ask a question..."
          maxLength={100}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
        />
        <button aria-label="Send question" disabled={!message.trim()}>
          <SendHorizontal size={17} />
        </button>
      </form>
    </section>
  );
}
const features = [
  [
    Files,
    "Grounded answers",
    "Give customers specific answers drawn from your own documents.",
  ],
  [
    SlidersHorizontal,
    "Custom behavior",
    "Choose a model and set the tone and instructions for your assistant.",
  ],
  [
    ChartNoAxesCombined,
    "Conversation insights",
    "Review customer questions and track token usage in one workspace.",
  ],
];
const steps = [
  [
    UploadCloud,
    "Upload your documents",
    "Add PDF, DOCX or TXT files with your policies, guides and product details.",
  ],
  [
    Bot,
    "Create your assistant",
    "Name your chatbot and tell it how to respond to customer questions.",
  ],
  [
    CodeXml,
    "Embed on your site",
    "Copy the snippet from your workspace and paste it into your website.",
  ],
];
export default function Landing({ user, logout }) {
  const target = user ? "/dashboard" : "/register";
  return (
    <main>
      <nav className="site-nav wrap">
        <Brand />
        <div className="links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
        </div>
        <div className="account">
          {user ? (
            <button onClick={logout}>Log out</button>
          ) : (
            <Link to="/login">Log in</Link>
          )}
          <Link className="btn" to={target}>
            {user ? "Dashboard" : "Get started"}
            <ArrowRight />
          </Link>
        </div>
      </nav>
      <div className="sky">
        <svg
          className="waves"
          viewBox="0 0 1000 600"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          {Array.from({ length: 46 }, (_, i) => (
            <path
              key={i}
              d={`M0 ${400 + i * 5} C340 ${620 - i * 10} 390 ${-90 + i * 16} 650 ${270 + i * 5} S900 ${360 - i * 7} 1050 ${80 + i * 6}`}
            />
          ))}
        </svg>
        <section className="hero wrap">
          <div>
            <span className="badge">
              <Sparkles size={15} /> AI-powered customer support
            </span>
            <h1>
              Your knowledge.
              <br />
              <em>Ready to talk.</em>
            </h1>
            <p>
              Turn your business documents into an AI assistant that answers
              customer questions directly on your website.
            </p>
            <div className="hero-actions">
              <Link className="btn" to={target}>
                {user ? "Open dashboard" : "Build your assistant"}
                <ArrowRight />
              </Link>
              <a className="btn light" href="#how-it-works">
                <CirclePlay />
                How it works
              </a>
            </div>
            <div className="note">
              <Check /> PDF, DOCX and TXT supported
            </div>
          </div>
          <Demo />
        </section>
      </div>
      <section id="features" className="wrap trio">
        {features.map(([Icon, title, copy]) => (
          <article key={title}>
            <span className="icon">
              <Icon />
            </span>
            <h3>{title}</h3>
            <p>{copy}</p>
          </article>
        ))}
      </section>
      <section id="how-it-works">
        <div className="wrap">
          <h2>How it works</h2>
          <div className="trio">
            {steps.map(([Icon, title, copy], i) => (
              <article key={title}>
                <Icon />
                <h3>
                  {i + 1}. {title}
                </h3>
                <p>{copy}</p>
              </article>
            ))}
          </div>
          <Link className="btn" to={target}>
            {user ? "Open dashboard" : "Create your workspace"}
            <ArrowRight />
          </Link>
        </div>
      </section>
      <footer className="wrap">
        <Brand />
        <a href="#features">Features</a>
        <a href="#how-it-works">How it works</a>
      </footer>
    </main>
  );
}
