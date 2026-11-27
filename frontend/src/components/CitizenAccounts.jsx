import { useState } from "react";
import { adminApi } from "../adminApi.js";
import DocumentInput, { EMPTY_DOCUMENT, toApiDocument } from "./DocumentInput.jsx";

export default function CitizenAccounts({ onError }) {
  const [idDocument, setIdDocument] = useState(EMPTY_DOCUMENT);
  const [name, setName] = useState("");
  const [created, setCreated] = useState(null);
  const [error, setError] = useState(null);

  async function run(action) {
    setError(null);
    setCreated(null);
    try {
      setCreated(await action());
      setName("");
      setIdDocument(EMPTY_DOCUMENT);
    } catch (e) {
      if (e.status === 401) onError(e);
      else setError(e.message);
    }
  }

  function create(e) {
    e.preventDefault();
    run(() => adminApi.createCitizen({ ...toApiDocument(idDocument), name }));
  }

  return (
    <div className="card">
      <h2>Cuentas de ciudadanos</h2>
      <p className="muted">Verifique la cédula física antes de crear o restablecer una cuenta.</p>
      <form onSubmit={create} className="fields">
        <DocumentInput value={idDocument} onChange={setIdDocument} />
        <label>
          Nombre y apellido
          <input minLength={3} maxLength={60} value={name}
                 onChange={(e) => setName(e.target.value.replace(/[^\p{L}\p{M} '’.-]/gu, ""))} />
        </label>
        <div className="actions">
          <button className="btn" disabled={name.trim().length < 3 || !idDocument.number}>Crear cuenta</button>
          <button type="button" className="btn btn-light" disabled={!idDocument.number}
                  onClick={() => window.confirm("¿Restablecer la clave de este ciudadano?")
                    && run(() => adminApi.resetCitizen(toApiDocument(idDocument)))}>
            Restablecer clave
          </button>
        </div>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      {created && (
        <div className="card verified">
          <p>Clave temporal de {created.document_id}:</p>
          <p className="secret">{created.temporary_password}</p>
          <p className="muted note">Entréguela al ciudadano. No se volverá a mostrar.</p>
        </div>
      )}
    </div>
  );
}
