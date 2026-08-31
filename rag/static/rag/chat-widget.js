(function () {
  var script = document.currentScript;
  if (!script) {
    return;
  }

  var publicKey = script.getAttribute("data-public-key");
  var apiKey = script.getAttribute("data-api-key");
  var chatUrl = script.getAttribute("data-chat-url");
  var chatbotName = script.getAttribute("data-chatbot-name") || "Chat Assistant";
  var chatbotWelcome = script.getAttribute("data-chatbot-welcome") || "Hello! How can I assist you with your business documents today?";

  if (!chatUrl || (!publicKey && !apiKey)) {
    return;
  }

  var style = document.createElement("style");
  style.textContent = ""
    + ".ragbot-widget{position:fixed;right:20px;bottom:20px;z-index:9999;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;}"
    + ".ragbot-toggle{background:#2563eb;color:#fff;border:none;border-radius:999px;padding:14px 20px;cursor:pointer;font-size:14px;font-weight:600;box-shadow:0 4px 12px rgba(37,99,235,0.3);transition:all 0.2s;}"
    + ".ragbot-toggle:hover{background:#1d4ed8;transform:translateY(-1px);}"
    + ".ragbot-panel{display:none;width:380px;height:500px;background:#fff;border:1px solid #e5e7eb;border-radius:12px;box-shadow:0 20px 40px rgba(0,0,0,0.15);overflow:hidden;}"
    + ".ragbot-panel.open{display:flex;flex-direction:column;}"
    + ".ragbot-header{padding:16px 18px;background:linear-gradient(135deg,#2563eb,#1d4ed8);color:#fff;font-size:16px;font-weight:600;}"
    + ".ragbot-messages{flex:1;padding:16px;overflow-y:auto;background:#f9fafb;display:flex;flex-direction:column;gap:12px;}"
    + ".ragbot-message{padding:12px 14px;border-radius:12px;max-width:85%;font-size:14px;line-height:1.5;white-space:pre-wrap;word-wrap:break-word;}"
    + ".ragbot-message.user{background:#2563eb;color:#fff;align-self:flex-end;}"
    + ".ragbot-message.bot{background:#fff;color:#1f2937;align-self:flex-start;border:1px solid #e5e7eb;}"
    + ".ragbot-sources{margin-top:8px;padding-top:8px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;}"
    + ".ragbot-source-item{display:block;padding:4px 0;color:#2563eb;}"
    + ".ragbot-form{display:flex;gap:10px;padding:14px;border-top:1px solid #e5e7eb;background:#fff;}"
    + ".ragbot-input{flex:1;padding:12px 14px;border:1px solid #d1d5db;border-radius:8px;font-size:14px;outline:none;transition:border-color 0.2s;}"
    + ".ragbot-input:focus{border-color:#2563eb;}"
    + ".ragbot-send{background:#2563eb;color:#fff;border:none;border-radius:8px;padding:12px 16px;cursor:pointer;font-size:14px;font-weight:600;transition:background 0.2s;}"
    + ".ragbot-send:hover{background:#1d4ed8;}"
    + ".ragbot-send:disabled{opacity:0.5;cursor:not-allowed;}";
  document.head.appendChild(style);

  var root = document.createElement("div");
  root.className = "ragbot-widget";
  root.innerHTML = ""
    + '<div class="ragbot-panel">'
    + '  <div class="ragbot-header">' + chatbotName + '</div>'
    + '  <div class="ragbot-messages"></div>'
    + '  <form class="ragbot-form">'
    + '    <input class="ragbot-input" type="text" placeholder="Ask a question..." />'
    + '    <button class="ragbot-send" type="submit">Send</button>'
    + "  </form>"
    + "</div>"
    + '<button class="ragbot-toggle" type="button">💬 Chat</button>';
  document.body.appendChild(root);

  var panel = root.querySelector(".ragbot-panel");
  var toggle = root.querySelector(".ragbot-toggle");
  var form = root.querySelector(".ragbot-form");
  var input = root.querySelector(".ragbot-input");
  var sendButton = root.querySelector(".ragbot-send");
  var messages = root.querySelector(".ragbot-messages");

  function addMessage(text, type, sources) {
    var item = document.createElement("div");
    item.className = "ragbot-message " + type;
    
    var content = document.createElement("div");
    content.textContent = text;
    item.appendChild(content);
    
    if (sources && sources.length > 0) {
      // Sources intentionally omitted in widget UI for a cleaner experience.
    }
    
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  async function sendQuestion(question) {
    sendButton.disabled = true;

    try {
      var headers = {
        "Content-Type": "application/json"
      };
      
      if (publicKey) {
        headers["X-Public-Key"] = publicKey;
      } else {
        headers["X-API-Key"] = apiKey;
      }

      var response = await fetch(chatUrl, {
        method: "POST",
        headers: headers,
        body: JSON.stringify({ question: question })
      });

      var data = null;
      try {
        data = await response.json();
      } catch (jsonError) {
        data = { detail: "The chat server returned an invalid response." };
      }

      if (!response.ok) {
        addMessage(data.detail || "Something went wrong.", "bot");
        return;
      }

      // Display assistant name and cleaned answer. Sources are not shown here.
      var assistant = data.assistant_name || chatbotName;
      var answer = data.answer || "No answer found.";
      addMessage(assistant + "\n\n" + answer, "bot");
    } catch (error) {
      addMessage("Unable to reach the chat server. Check the chatbot URL and CORS settings.", "bot");
    } finally {
      sendButton.disabled = false;
    }
  }

  toggle.addEventListener("click", function () {
    panel.classList.toggle("open");
    if (panel.classList.contains("open")) {
      input.focus();
      // Show welcome message when opening the panel
      if (chatbotWelcome) {
        addMessage(chatbotName + "\n\n" + chatbotWelcome, "bot");
      }
    }
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();

    var question = input.value.trim();
    if (!question) {
      return;
    }

    addMessage(question, "user");
    input.value = "";
    sendQuestion(question);
  });
})();
