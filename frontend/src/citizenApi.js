import { useEffect, useState } from "react";

const KEY = "tramites.citizen";
const CHANGED = "citizen-change";

// sessionStorage: the session ends when the tab is closed (shared computers).
export const citizenSession = {
  get() {
    try {
      return JSON.parse(sessionStorage.getItem(KEY));
    } catch {
      return null;
    }
  },
  set(value) {
    try {
      if (value) sessionStorage.setItem(KEY, JSON.stringify(value));
      else sessionStorage.removeItem(KEY);
    } catch {
      /* storage unavailable */
    }
    window.dispatchEvent(new Event(CHANGED));
  },
};

/** True when signed in with a password of their own. */
export const isReady = (auth) => Boolean(auth && !auth.citizen.must_change_password);

export function useCitizen() {
  const [auth, setAuth] = useState(citizenSession.get);
  useEffect(() => {
    const update = () => setAuth(citizenSession.get());
    window.addEventListener(CHANGED, update);
    return () => window.removeEventListener(CHANGED, update);
  }, []);
  return auth;
}

function message(body) {
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  // Only our own messages are in Spanish; the library's are replaced by a plain one.
  if (Array.isArray(detail)) {
    const ours = detail.filter((d) => d.msg.startsWith("Value error, "));
    return ours.length ? ours.map((d) => d.msg.replace(/^Value error, /, "")).join(". ")
      : "Revise los datos que escribió.";
  }
  return "No fue posible completar la operación.";
}

async function send(path, { method, body, form } = {}) {
  const auth = citizenSession.get();
  const headers = {};
  if (isReady(auth) || (auth && path.startsWith("/api/citizen/"))) headers.Authorization = `Bearer ${auth.token}`;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(path, { method, headers, body: form ?? (body && JSON.stringify(body)) });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    // An expired session signs the citizen out (a failed login is not one).
    if (res.status === 401 && auth && path !== "/api/citizen/login") citizenSession.set(null);
    throw Object.assign(new Error(message(data)), { status: res.status });
  }
  return res;
}

export async function citizenRequest(path, options) {
  const res = await send(path, options);
  return res.status === 204 ? null : res.json();
}

/** Protected files cannot be plain links: they need the Authorization header. */
export async function citizenBlob(path) {
  return (await send(path)).blob();
}
