import { useState } from "react";

export default function Questionnaire({ slug, questions }) {
  const [answers, setAnswers] = useState({});
  const [requirements, setRequirements] = useState(null);
  const [error, setError] = useState(null);

  const complete = questions.every((q) => answers[q.key]);

  function answer(key, value) {
    setAnswers({ ...answers, [key]: value });
    setRequirements(null); // the previous list no longer matches
  }

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      const res = await fetch(`/api/procedures/${slug}/requirements`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
      });
      if (!res.ok) throw new Error();
      setRequirements(await res.json());
    } catch {
      setError("No fue posible consultar los requisitos.");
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

      {requirements && (
        <div className="card" aria-live="polite">
          <h2>Por consignar</h2>
          <ul className="procedure-list">
            {requirements.map((r) => (
              <li key={r.id} className="requirement">
                {r.name}
                {r.description && <span className="muted">{r.description}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}
