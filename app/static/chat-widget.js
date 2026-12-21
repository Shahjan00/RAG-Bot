(function () {
  var script = document.currentScript;
  var publicKey = script.getAttribute("data-public-key");
  var chatUrl = script.getAttribute("data-chat-url") || "/api/chat/";
  try {
    var scriptOrigin = script.src
      ? new URL(script.src).origin
      : window.location.origin;
    chatUrl = new URL(chatUrl, scriptOrigin + "/").href;
  } catch (e) {}
  var botName = script.getAttribute("data-chatbot-name") || "Chatbot";
  var welcome =
    script.getAttribute("data-chatbot-welcome") ||
    "Hello! How can I help you today?";
  var storageKey = "ragbot-chat-" + publicKey;
  var sessionKey = "ragbot-session-" + publicKey;
  var sessionId = null;
  try {
    sessionId = window.localStorage.getItem(sessionKey);
    if (!sessionId) {
      sessionId =
        window.crypto && window.crypto.randomUUID
          ? window.crypto.randomUUID()
          : "sess-" +
            Date.now().toString(36) +
            "-" +
            Math.random().toString(36).slice(2) +
            Math.random().toString(36).slice(2);
      window.localStorage.setItem(sessionKey, sessionId);
    }
  } catch (e) {
    if (!sessionId) {
      sessionId =
        "sess-" +
        Date.now().toString(36) +
        "-" +
        Math.random().toString(36).slice(2) +
        Math.random().toString(36).slice(2);
    }
  }
  var history = [];

  try {
    history = JSON.parse(localStorage.getItem(storageKey) || "[]");
  } catch (e) {
    history = [];
  }

  if (!Array.isArray(history)) history = [];

  // Isolate the widget from the embedding site's typography and controls.
  const host = document.createElement("div");
  const root = host.attachShadow({ mode: "open" });
  root.innerHTML = `
    <style>
      :host {
        all:initial;
        --blue:#2369f5;
        --edge:min(20px,4vw);
        font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;
        color:#192131;
      }
      * {box-sizing:border-box}
      [hidden]{display:none!important}
      button,input {font:inherit;border:0;color:inherit}
      button {display:grid;place-items:center;background:none;padding:0;cursor:pointer;border-radius:50%;width:36px;height:36px}
      button:hover {background:#ffffff24}
      button:focus-visible,input:focus-visible {outline:2px solid #143887;outline-offset:2px}
      svg {width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
      .launcher,.panel {position:fixed;bottom:var(--edge);right:var(--edge);z-index:2147483646}
      .launcher,.send {background:var(--blue);color:white}
      .launcher {width:58px;height:58px;box-shadow:0 5px 20px #1652cf4d}
      .launcher svg {width:29px;height:29px}
      .launcher:hover,.send:hover {background:#1254d8}
      .panel {
        width:min(370px,92vw);height:min(500px,92vh);height:min(500px,92dvh);
        display:flex;flex-direction:column;overflow:hidden;background:white;border-radius:18px;
        box-shadow:0 12px 44px #102e5a22,0 2px 8px #102e5a0d;
      }
      header {display:flex;align-items:center;flex:none;padding:13px 12px 13px 16px;background:var(--blue);color:white;position:relative}
      .avatar {flex:none;width:42px;height:42px;border-radius:50%;background:white;color:#353f4d;display:grid;place-items:center}
      .name {flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:550;font-size:18px;margin-left:12px}
      .download {position:absolute;right:15px;top:56px;background:white;color:#192131;border:1px solid #edf0f5;border-radius:10px;box-shadow:0 5px 18px #102e5a24;padding:11px 16px;text-decoration:none}
      .download:hover {background:#f3f6fc}
      .messages {flex:1;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:#d9dfe9 transparent;padding:30px 22px 12px}
      .bubble {background:#f2f3f5;border-radius:24px 24px 24px 4px;width:fit-content;max-width:81%;padding:12px 17px;white-space:pre-wrap;overflow-wrap:anywhere}
      .bubble+.bubble {margin-top:20px}
      .user {margin-left:auto;color:white;background:var(--blue);border-radius:24px 24px 4px 24px}
      .typing {display:flex;gap:5px;align-items:center;height:42px}
      .typing i {width:7px;height:7px;border-radius:50%;background:#64758e;animation:float 1.1s ease-in-out infinite}
      .typing i:nth-child(2){animation-delay:.14s}
      .typing i:nth-child(3){animation-delay:.28s}
      @keyframes float {0%,60%,100%{transform:translateY(0);opacity:.55}30%{transform:translateY(-5px);opacity:1}}
      @media(prefers-reduced-motion:reduce){.typing i{animation:none}}
      form {display:flex;gap:10px;padding:16px 18px 22px 22px;align-items:center}
      input {flex:1;min-width:0;background:#f3f4f6;padding:11px 14px;border-radius:13px}
      input::placeholder {color:#687385}
      .send {width:39px;height:39px}
      .send:disabled {cursor:wait;opacity:.55}
      @media(max-width:480px){input{font-size:16px}}
    </style>
    <button class="launcher" aria-label="Open chat">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a9 9 0 0 1-9 9 10 10 0 0 1-4-.9L3 21l1.3-5A9 9 0 1 1 21 11.5Z"/><path d="M8 10h8m-8 4h5"/></svg>
    </button>
    <section class="panel" role="dialog" aria-labelledby="name" hidden>
      <header>
        <span class="avatar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 14v-3a9 9 0 0 1 18 0v4q0 6-7 6"/><path fill="currentColor" d="M3 11h3v6H4q-2 0-2-2v-2q0-2 1-2Zm18 0h-3v6h2q2 0 2-2v-2q0-2-1-2Z"/><path stroke-width="3" d="M12 21h2"/></svg></span>
        <span class="name" id="name"></span>
        <button class="options" aria-label="Chat options" aria-expanded="false" aria-controls="download">
          <svg viewBox="0 0 24 24" aria-hidden="true" style="stroke-width:3"><path d="M12 6h.01M12 12h.01M12 18h.01"/></svg>
        </button>
        <a id="download" class="download" download="conversation.txt" href="#" hidden>Download conversation</a>
        <button class="close" aria-label="Close chat"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14M19 5 5 19"/></svg></button>
      </header>
      <div class="messages" role="log" aria-label="Chat messages"></div>
      <form>
        <input aria-label="Message" placeholder="Type a message…" autocomplete="off"/>
        <button class="send" aria-label="Send message">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" stroke="none" d="M2 2 23 12 2 22l2-8 12-2-12-2Z"/></svg>
        </button>
      </form>
    </section>`;

  const launcher = root.querySelector(".launcher");
  const panel = root.querySelector(".panel");
  const options = root.querySelector(".options");
  const download = root.querySelector(".download");
  const messages = root.querySelector(".messages");
  const input = root.querySelector("input");
  const send = root.querySelector(".send");
  root.querySelector(".name").textContent = botName;
  const typing = document.createElement("div");
  typing.className = "bubble typing";
  typing.setAttribute("role", "status");
  typing.setAttribute("aria-label", botName + " is typing");
  typing.innerHTML = "<i></i><i></i><i></i>";

  function scrollToLatest() {
    messages.scrollTop = messages.scrollHeight;
  }

  function renderMessage(text, isUser) {
    const item = document.createElement("div");
    item.className = isUser ? "bubble user" : "bubble";
    item.textContent = text;
    messages.appendChild(item);
  }

  function addMessage(text, isUser) {
    history.push({ text, isUser });
    try {
      localStorage.setItem(storageKey, JSON.stringify(history));
    } catch (e) {}
    renderMessage(text, isUser);
    scrollToLatest();
  }

  root.querySelector("form").addEventListener("submit", async function (event) {
    event.preventDefault();
    const question = input.value.trim();
    if (!question || send.disabled) return;
    addMessage(question, true);
    input.value = "";
    send.disabled = true;
    input.focus();
    messages.appendChild(typing);
    scrollToLatest();
    try {
      const response = await fetch(chatUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Public-Key": publicKey,
        },
        body: JSON.stringify({ question, top_k: 5, session_id: sessionId }),
      });
      if (!response.ok) throw new Error("Chat request failed");
      const data = await response.json();
      addMessage(data.answer || "No answer.", false);
    } catch (e) {
      renderMessage(
        "Sorry, I couldn’t get a response. Please try again.",
        false,
      );
    } finally {
      typing.remove();
      send.disabled = false;
      scrollToLatest();
    }
  });

  function toggleOptions(open) {
    download.hidden = !open;
    options.setAttribute("aria-expanded", String(open));
  }
  options.onclick = () => toggleOptions(download.hidden);
  download.onclick = () => {
    const transcript = history
      .map((entry) => (entry.isUser ? "You" : botName) + ": " + entry.text)
      .join("\n\n");
    download.href =
      "data:text/plain;charset=utf-8," + encodeURIComponent(transcript);
    toggleOptions(false);
    options.focus();
  };
  panel.addEventListener("pointerdown", (event) => {
    if (!options.contains(event.target) && event.target !== download)
      toggleOptions(false);
  });
  function closeChat() {
    toggleOptions(false);
    panel.hidden = true;
    launcher.hidden = false;
    launcher.focus();
  }
  panel.onkeydown = (event) => {
    if (event.key !== "Escape") return;
    if (download.hidden) closeChat();
    else {
      toggleOptions(false);
      options.focus();
    }
  };
  root.querySelector(".close").onclick = closeChat;
  launcher.onclick = () => {
    panel.hidden = false;
    launcher.hidden = true;
    scrollToLatest();
    input.focus();
  };
  history = history.filter((entry) => entry && typeof entry.text === "string");
  if (!history.length) addMessage(welcome, false);
  else history.forEach((entry) => renderMessage(entry.text, entry.isUser));
  document.body.appendChild(host);
})();
