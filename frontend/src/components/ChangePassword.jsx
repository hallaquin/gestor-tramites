import { useState } from "react";
import { citizenRequest, citizenSession } from "../citizenApi.js";

export default function ChangePassword({ auth }) {
  const [form, setForm] = useState({ current: "", next: "", confirm: "" });
  const [error, setError] = useState(null);
  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError(null);
    if (form.next !== form.confirm) {
      setError("Las claves nuevas no coinciden");
      return;
    }
    try {
      const citizen = await citizenRequest("/api/citizen/password", {
        method: "POST", body: { current_password: form.current, new_password: form.next },
      });
      citizenSession.set({ ...auth, citizen });
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="narrow">
      <h1>Cree su clave</h1>
      <p className="muted">Reemplace la clave temporal que recibió en la oficina.</p>
      <form onSubmit={submit} className="card fields">
        <label>Clave temporal<input type="password" required value={form.current} onChange={update("current")} /></label>
        <label>Clave nueva (mínimo 8 caracteres)
          <input type="password" required minLength={8} autoComplete="new-password" value={form.next} onChange={update("next")} />
        </label>
        <label>Repita la clave nueva
          <input type="password" required minLength={8} autoComplete="new-password" value={form.confirm} onChange={update("confirm")} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn">Guardar clave</button>
      </form>
    </section>
  );
}
