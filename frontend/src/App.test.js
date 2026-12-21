import { act } from "react";
import { createRoot } from "react-dom/client";
import { TextEncoder, TextDecoder } from "util";

// CRA uses Jest 27, which cannot resolve the react-router/dom subpath.
jest.mock("react-router-dom", () => jest.requireActual("react-router"));
Object.assign(global, {
  TextEncoder,
  TextDecoder,
  IS_REACT_ACT_ENVIRONMENT: true,
});
jest.mock("./services/api", () => ({
  __esModule: true,
  default: { interceptors: { response: { use: jest.fn(), eject: jest.fn() } } },
  login: jest.fn(),
  getProfile: jest.fn(),
  getStats: jest.fn(),
  listDocuments: jest.fn(),
  listChatbots: jest.fn(),
  listConversations: jest.fn(),
}));
const App = require("./App").default;
const {
  default: api,
  login,
  getProfile,
  getStats,
  listDocuments,
  listChatbots,
  listConversations,
} = require("./services/api");
const user = { email: "test@example.com", id: 1, business_id: 2 };
let root, host;
async function visit(path) {
  window.history.replaceState(null, "", path);
  await act(async () => root.render(<App />));
}
beforeEach(() => {
  window.scrollTo = jest.fn();
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
  getProfile.mockResolvedValue({ data: user });
  getStats.mockResolvedValue({
    data: {
      stats: {
        total_documents: 0,
        total_conversations: 0,
        total_tokens: 0,
        monthly_tokens: 0,
      },
      remaining_tokens: 100,
    },
  });
  for (const fn of [listDocuments, listChatbots, listConversations])
    fn.mockResolvedValue({ data: [] });
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
  localStorage.clear();
});
test("login, return home and logout update every call to action", async () => {
  login.mockResolvedValue({ data: { user, token: "saved" } });
  await visit("/login");
  await act(async () => {
    host
      .querySelector("form")
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  expect(host.textContent).toContain(user.email);
  await act(async () => host.querySelector(".brand").click());
  expect(window.location.pathname).toBe("/");
  expect(host.querySelector('a[href="/login"],a[href="/register"]')).toBeNull();
  expect(host.querySelectorAll('a[href="/dashboard"]')).toHaveLength(3);
  await act(async () => host.querySelector(".account button").click());
  expect(host.textContent).toContain("Log in");
  expect(localStorage.getItem("token")).toBeNull();
});
test.each(["/register", "/login"])(
  "restores saved session on %s and handles logout from another tab",
  async (path) => {
    localStorage.setItem("token", "saved");
    await visit(path);
    expect(window.location.pathname).toBe("/dashboard");
    await act(async () => {
      localStorage.removeItem("token");
      window.dispatchEvent(new StorageEvent("storage", { key: "token" }));
    });
    expect(window.location.pathname).toBe("/login");
  },
);
test("reload preserves the dashboard section and 401 clears the session", async () => {
  localStorage.setItem("token", "saved");
  await visit("/dashboard?tab=documents");
  expect(host.textContent).toContain("Upload a document");
  const reject = api.interceptors.response.use.mock.calls.at(-1)[1];
  await act(async () => {
    await reject({
      response: { status: 401 },
      config: { headers: { Authorization: "Bearer saved" } },
    }).catch(() => {});
  });
  expect(window.location.pathname).toBe("/login");
  expect(localStorage.getItem("token")).toBeNull();
});
test("a temporary network failure allows retry without losing the session", async () => {
  localStorage.setItem("token", "saved");
  getProfile.mockRejectedValueOnce(new Error("offline"));
  await visit("/");
  expect(host.textContent).toContain("Try again");
  await act(async () => host.querySelector("button").click());
  expect(host.textContent).toContain("Open dashboard");
});

test("an expired saved session returns to guest navigation", async () => {
  localStorage.setItem(
    "token",
    "header." + btoa(JSON.stringify({ exp: 1 })) + ".signature",
  );
  await visit("/");
  expect(localStorage.getItem("token")).toBeNull();
  expect(host.textContent).toContain("Log in");
});
test("an error in one dashboard section does not block the others", async () => {
  localStorage.setItem("token", "saved");
  getStats.mockRejectedValueOnce(new Error("failed"));
  await visit("/dashboard");
  expect(host.textContent).toContain("Couldn’t load");
  await act(async () =>
    host.querySelector('.side-nav a[href$="?tab=documents"]').click(),
  );
  expect(host.textContent).toContain("Upload a document");
});
