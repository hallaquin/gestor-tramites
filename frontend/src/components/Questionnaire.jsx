import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { citizenRequest, isReady, useCitizen } from "../citizenApi.js";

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
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const navigate = useNavigate();
  const signedIn = isReady(useCitizen());

  const complete = questions.every((q) => answers[q.key]);

  // Any change makes the previous list stale.
  function answer(key, value) {
    setAnswers({ ...answers, [key]: value });
    setResult(null);
  }

  async function save() {
    setError(null);
    try {
      const list = await citizenRequest(`/api/procedures/${slug}/checklists`, { method: "POST", body: { answers } });
      navigate(`/lista/${list.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      setResult(await citizenRequest(`/api/procedures/${slug}/requirements`, { method: "POST", body: { answers } }));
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
          {signedIn ? (
            <button type="button" className="btn" onClick={save}>Guardar lista y cargar documentos</button>
          ) : (
            <p className="card">
              <Link to={`/cuenta?volver=/tramite/${slug}`}>Ingrese a su cuenta</Link> para saber qué
              documentos ya están consignados, cargar los suyos y consignar.
            </p>
          )}
        </div>
      )}
    </>
  );
}
