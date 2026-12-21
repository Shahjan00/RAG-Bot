import { useState, useEffect } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import Landing from "./pages/Landing";
import api, { getProfile } from "./services/api";

function readSession() {
  return { token: localStorage.getItem("token"), user: null };
}

function Pages() {
  const [{ user, token, failed }, setSession] = useState(readSession);
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  function logout() {
    localStorage.removeItem("token");
    setSession(readSession());
  }
  function signIn({ token, user }) {
    localStorage.setItem("token", token);
    setSession({ token, user });
  }
  useEffect(() => {
    function sync(event) {
      if (event.key === null || event.key === "token")
        setSession(readSession());
    }
    window.addEventListener("storage", sync);
    const id = api.interceptors.response.use(undefined, (error) => {
      const current = localStorage.getItem("token");
      if (
        error.response?.status === 401 &&
        current &&
        error.config?.headers?.Authorization === "Bearer " + current
      )
        logout();
      return Promise.reject(error);
    });
    return () => {
      window.removeEventListener("storage", sync);
      api.interceptors.response.eject(id);
    };
  }, []);
  useEffect(() => {
    if (!token || user || failed) return;
    let active = true;
    getProfile()
      .then(({ data }) => {
        if (active && token === localStorage.getItem("token"))
          setSession({ token, user: data });
      })
      .catch(() => {
        if (active && token === localStorage.getItem("token"))
          setSession({ token, failed: true });
      });
    return () => {
      active = false;
    };
  }, [token, user, failed]);
  useEffect(() => {
    if (!token) return;
    // The API validates the JWT. Its expiry also lets idle tabs update promptly.
    let expires;
    try {
      expires =
        JSON.parse(
          atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")),
        ).exp * 1000;
    } catch {
      return;
    }
    if (!Number.isFinite(expires)) return;
    let timer;
    function check() {
      if (token !== localStorage.getItem("token")) return;
      const delay = expires - Date.now();
      if (delay <= 0) logout();
      else timer = setTimeout(check, Math.min(delay, 2147483647));
    }
    check();
    return () => clearTimeout(timer);
  }, [token]);

  if (token && !user)
    return (
      <main className="session" role="status">
        {failed ? (
          <>
            <p>Couldn’t connect to your workspace.</p>
            <button className="btn" onClick={() => setSession(readSession())}>
              Try again
            </button>
            <button className="small-btn" onClick={logout}>
              Log out
            </button>
          </>
        ) : (
          "Opening your workspace…"
        )}
      </main>
    );
  const workspace = <Navigate to="/dashboard" replace />;
  return (
    <Routes>
      <Route path="/" element={<Landing user={user} logout={logout} />} />
      <Route
        path="/login"
        element={user ? workspace : <Login signIn={signIn} />}
      />
      <Route
        path="/register"
        element={user ? workspace : <Register signIn={signIn} />}
      />
      <Route
        path="/dashboard"
        element={
          user ? (
            <Dashboard key={user.id} user={user} logout={logout} />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <Pages />
    </BrowserRouter>
  );
}
