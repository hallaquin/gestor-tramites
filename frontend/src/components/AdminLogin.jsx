import { useState } from "react";
import { adminApi, session } from "../adminApi.js";

export default function AdminLogin({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      const auth = await adminApi.login(username, password);
      session.set(auth);
      onLogin(auth);
    } catch (err) {
      setError(err.message);
      setPassword("");
    }
  }

  return (
    <section className="narrow">
      <h1>Acceso institucional</h1>
      <form onSubmit={submit} className="card fields">
        <label>
          Usuario
          <input required autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} />
        </label>
        <label>
          Clave
          <input required type="password" autoComplete="current-password" value={password}
                 onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn">Entrar</button>
      </form>
    </section>
  );
}
