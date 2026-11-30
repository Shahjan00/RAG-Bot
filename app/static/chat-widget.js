(function () {
  var script = document.currentScript;
  var publicKey = script.getAttribute("data-public-key");
  var chatUrl = script.getAttribute("data-chat-url") || "/api/chat/";
  var botName = script.getAttribute("data-chatbot-name") || "Chatbot";
  var welcome = script.getAttribute("data-chatbot-welcome") || "Hello! How can I help you today?";
  var storageKey = "ragbot-chat-" + publicKey;
  var history = [];

  try {
    history = JSON.parse(localStorage.getItem(storageKey) || "[]");
  } catch (e) {
    history = [];
  }

  var button = document.createElement("button");
  button.textContent = "Chat";
  button.style.position = "fixed";
  button.style.bottom = "20px";
  button.style.right = "20px";
  button.style.width = "60px";
  button.style.height = "60px";
  button.style.borderRadius = "50%";
  button.style.border = "none";
  button.style.background = "#111827";
  button.style.color = "#ffffff";
  button.style.cursor = "pointer";
  button.style.zIndex = "9999";

  var box = document.createElement("div");
  box.style.position = "fixed";
  box.style.bottom = "90px";
  box.style.right = "20px";
  box.style.width = "380px";
  box.style.height = "500px";
  box.style.background = "#ffffff";
  box.style.border = "1px solid #e5e7eb";
  box.style.borderRadius = "12px";
  box.style.display = "none";
  box.style.flexDirection = "column";
  box.style.zIndex = "9999";
  box.style.overflow = "hidden";

  var header = document.createElement("div");
  header.textContent = botName;
  header.style.padding = "14px";
  header.style.background = "#111827";
  header.style.color = "#ffffff";
  header.style.fontWeight = "bold";

  var messages = document.createElement("div");
  messages.style.flex = "1";
  messages.style.padding = "14px";
  messages.style.overflowY = "auto";

  var inputRow = document.createElement("div");
  inputRow.style.display = "flex";
  inputRow.style.padding = "10px";
  inputRow.style.borderTop = "1px solid #e5e7eb";

  var input = document.createElement("input");
  input.type = "text";
  input.placeholder = "Ask a question...";
  input.style.flex = "1";
  input.style.padding = "10px";
  input.style.border = "1px solid #e5e7eb";
  input.style.borderRadius = "8px";

  var send = document.createElement("button");
  send.textContent = "Send";
  send.style.marginLeft = "8px";
  send.style.padding = "10px 14px";
  send.style.background = "#111827";
  send.style.color = "#ffffff";
  send.style.border = "none";
  send.style.borderRadius = "8px";
  send.style.cursor = "pointer";

  function saveHistory() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(history));
    } catch (e) {}
  }

  function renderMessage(text, isUser) {
    var item = document.createElement("div");
    item.textContent = text;
    item.style.marginBottom = "10px";
    item.style.padding = "10px";
    item.style.borderRadius = "8px";
    item.style.background = isUser ? "#111827" : "#f3f4f6";
    item.style.color = isUser ? "#ffffff" : "#111827";
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  function addMessage(text, isUser) {
    history.push({ text: text, isUser: isUser });
    saveHistory();
    renderMessage(text, isUser);
  }

  function sendQuestion() {
    var question = input.value.trim();
    if (!question) {
      return;
    }
    addMessage(question, true);
    input.value = "";
    fetch(chatUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Public-Key": publicKey
      },
      body: JSON.stringify({ question: question, top_k: 5 })
    })
      .then(function (res) { return res.json(); })
      .then(function (data) { addMessage(data.answer || "No answer.", false); })
      .catch(function () { addMessage("Sorry, something went wrong.", false); });
  }

  send.addEventListener("click", sendQuestion);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      sendQuestion();
    }
  });

  button.addEventListener("click", function () {
    if (box.style.display === "none") {
      box.style.display = "flex";
    } else {
      box.style.display = "none";
    }
  });

  inputRow.appendChild(input);
  inputRow.appendChild(send);
  box.appendChild(header);
  box.appendChild(messages);
  box.appendChild(inputRow);
  document.body.appendChild(button);
  document.body.appendChild(box);

  if (history.length === 0) {
    addMessage(welcome, false);
  } else {
    for (var i = 0; i < history.length; i++) {
      renderMessage(history[i].text, history[i].isUser);
    }
  }
})();