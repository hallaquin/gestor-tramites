import { useState } from "react";
import { citizenRequest, citizenSession } from "../citizenApi.js";
import DocumentInput, { EMPTY_DOCUMENT, toApiDocument } from "./DocumentInput.jsx";

export default function CitizenLogin() {
  const [idDocument, setIdDocument] = useState(EMPTY_DOCUMENT);
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      citizenSession.set(await citizenRequest("/api/citizen/login", {
        method: "POST", body: { ...toApiDocument(idDocument), password },
      }));
    } catch (err) {
      setError(err.message);
      setPassword("");
    }
  }

  return (
    <section className="narrow">
      <h1>Ingresar</h1>
      <form onSubmit={submit} className="card fields">
        <DocumentInput value={idDocument} onChange={setIdDocument} />
        <label>
          Clave
          <input type="password" required autoComplete="current-password" value={password}
                 onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn">Entrar</button>
      </form>
      <p className="muted note">
        ¿No tiene cuenta? Solicítela en una oficina SAIME presentando su cédula.
      </p>
    </section>
  );
}
