import { useState } from "react";
import { useNavigate } from "react-router-dom";
import DocumentInput, { EMPTY_DOCUMENT, toApiDocument } from "./DocumentInput.jsx";

function errorMessage(body) {
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d.msg.replace(/^Value error, /, "")).join(". ");
  return "No fue posible consultar los requisitos.";
}

function RequirementList({ title, items, verified }) {
  if (!items.length) return null;
  return (
    <div className={`card ${verified ? "verified" : ""}`}>
      <h2>{title}</h2>
      <ul className="procedure-list">
        {items.map((r) => (
          <li key={r.id} className="requirement">
            {verified ? `✓ ${r.name}` : r.name}
            {verified && <span className="muted">Verificado por {r.verified_by}</span>}
            {!verified && r.description && <span className="muted">{r.description}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function Questionnaire({ slug, questions }) {
  const [answers, setAnswers] = useState({});
  const [idDocument, setIdDocument] = useState(EMPTY_DOCUMENT);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const complete = questions.every((q) => answers[q.key]);

  // Any change makes the previous list stale.
  function answer(key, value) {
    setAnswers({ ...answers, [key]: value });
    setResult(null);
  }

  function changeDocument(value) {
    setIdDocument(value);
    setResult(null);
  }

  async function save() {
    setError(null);
    try {
      const res = await fetch(`/api/procedures/${slug}/checklists`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers, document: toApiDocument(idDocument) }),
      });
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error(errorMessage(body));
      navigate(`/lista/${body.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function submit(e) {
    e.preventDefault();
    setError(null);
    const document = idDocument.number.trim() ? toApiDocument(idDocument) : null;
    try {
      const res = await fetch(`/api/procedures/${slug}/requirements`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers, document }),
      });
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error(errorMessage(body));
      setResult(body);
    } catch (err) {
      setResult(null);
      setError(err.message);
    }
  }

  return (
    <>
      <form className="card" onSubmit={submit}>
        <h2>Datos de la solicitud</h2>
        {questions.map((q, index) => (
          <fieldset key={q.key}>
            <legend>{index + 1}. {q.text}</legend>
            <div className="options">
              {q.options.map((o) => (
                <label key={o.value} className={answers[q.key] === o.value ? "selected" : ""}>
                  <input type="radio" name={q.key} checked={answers[q.key] === o.value}
                         onChange={() => answer(q.key, o.value)} />
                  {o.label}
                </label>
              ))}
            </div>
          </fieldset>
        ))}
        <div className="form-field">
          <DocumentInput value={idDocument} onChange={changeDocument} />
          <span className="muted note">Permite saber qué documentos ya están consignados.</span>
        </div>
        {error && <p className="error">{error}</p>}
        <button className="btn" disabled={!complete}>Consultar requisitos</button>
      </form>

      {result && (
        <div aria-live="polite">
          {result.interop_failed && (
            <p className="error">No fue posible verificar el documento. Se muestran todos los requisitos.</p>
          )}
          <RequirementList title="Ya consignado" items={result.verified} verified />
          <RequirementList title="Por consignar" items={result.pending} />
          <RequirementList title="Presentar en taquilla" items={result.in_person} />
          {idDocument.number.trim() ? (
            <button type="button" className="btn" onClick={save}>Guardar lista</button>
          ) : (
            <p className="muted note">Indique su documento para guardar la lista y cargar archivos.</p>
          )}
        </div>
      )}
    </>
  );
}
