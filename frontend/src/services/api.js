import axios from "axios";

const api = axios.create({
  baseURL: "/api",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = "Bearer " + token;
  }
  return config;
});

export function register(data) {
  return api.post("/auth/register", data);
}

export function login(data) {
  return api.post("/auth/login", data);
}

export function getProfile() {
  return api.get("/auth/profile");
}

export function listDocuments() {
  return api.get("/documents/");
}

export function uploadDocument(formData) {
  return api.post("/documents/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function deleteDocument(id) {
  return api.delete("/documents/" + id);
}

export function listChatbots() {
  return api.get("/chatbots/");
}

export function createChatbot(data) {
  return api.post("/chatbots/", data);
}

export function updateChatbot(id, data) {
  return api.put("/chatbots/" + id, data);
}

export function deleteChatbot(id) {
  return api.delete("/chatbots/" + id);
}

export function getSnippet(id) {
  return api.get("/chatbots/" + id + "/snippet");
}

export function getStats() {
  return api.get("/dashboard/stats");
}

export function getUsage(days) {
  return api.get("/dashboard/usage", { params: { days: days || 30 } });
}

export function listConversations() {
  return api.get("/dashboard/conversations");
}

export function chatPublic(publicKey, question) {
  return axios.post("/api/chat/", { question: question, top_k: 5 }, {
    headers: { "X-Public-Key": publicKey },
  });
}

export default api;