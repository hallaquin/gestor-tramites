const SESSION_KEY = "tramites.session";

// sessionStorage: the session ends when the tab is closed.
export const session = {
  get() {
    try {
      return JSON.parse(sessionStorage.getItem(SESSION_KEY));
    } catch {
      return null;
    }
  },
  set(value) {
    try {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(value));
    } catch {
      /* storage unavailable */
    }
  },
  clear() {
    try {
      sessionStorage.removeItem(SESSION_KEY);
    } catch {
      /* storage unavailable */
    }
  },
};

const FIELDS = {
  name: "Nombre", category: "Categoría", change_note: "Motivo del cambio", response_time: "Tiempo de respuesta",
  cost: "Costo", validity: "Vigencia", channel: "Canal", questions: "Preguntas", requirements: "Requisitos",
  text: "Pregunta", options: "Opciones", label: "Opción", description: "Detalle",
};

function describe(error) {
  if (error.type === "value_error") return error.msg.replace(/^Value error, /, "");
  const field = [...error.loc].reverse().find((part) => FIELDS[part]);
  return `${FIELDS[field] ?? "Dato"}: vacío, demasiado corto o fuera de los límites`;
}

async function request(path, { method, body, blob } = {}) {
  const headers = { Authorization: `Bearer ${session.get()?.token}` };
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api/admin${path}`, { method, headers, body: body && JSON.stringify(body) });
  if (blob && res.ok) return res.blob();
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail.map(describe).join(". ") : detail;
    throw Object.assign(new Error(message ?? "No fue posible completar la operación."), { status: res.status });
  }
  return data;
}

export const adminApi = {
  login: (username, password) => request("/login", { method: "POST", body: { username, password } }),
  logout: () => request("/logout", { method: "POST" }),
  institutions: () => request("/institutions"),
  procedures: () => request("/procedures"),
  procedure: (id) => request(`/procedures/${id}`),
  create: (body) => request("/procedures", { method: "POST", body }),
  publish: (id, body) => request(`/procedures/${id}/versions`, { method: "POST", body }),
  audit: () => request("/audit"),
  applications: () => request("/applications"),
  application: (id) => request(`/applications/${id}`),
  decide: (id, body) => request(`/applications/${id}/decision`, { method: "POST", body }),
  file: (id, item) => request(`/applications/${id}/items/${item}/file`, { blob: true }),
  createCitizen: (body) => request("/citizens", { method: "POST", body }),
  resetCitizen: (body) => request("/citizens/reset", { method: "POST", body }),
};
