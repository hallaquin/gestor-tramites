// Editor for the ficha, questions and requirement rules of a procedure.

// Internal keys the rules refer to; the official never types them.
const newKey = (prefix) => `${prefix}${Math.random().toString(36).slice(2, 7)}`;

const newOption = () => ({ value: newKey("o"), label: "" });
const newQuestion = () => ({ key: newKey("p"), text: "", options: [newOption(), newOption()] });
const newRequirement = () => ({ name: "", description: "", document_code: null, accepts_upload: true, conditions: {} });

export const emptyContent = () => ({
  response_time: "", cost: "", validity: "", channel: "Presencial", change_note: "Primera versión",
  questions: [newQuestion(), newQuestion()],
  requirements: [newRequirement()],
});

const DOCUMENT_CODES = [
  ["", "No se valida"],
  ["CEDULA", "Cédula"],
  ["RIF", "RIF"],
  ["PARTIDA_NACIMIENTO", "Partida de nacimiento"],
  ["PASAPORTE", "Pasaporte"],
];

const FICHA = [
  ["response_time", "Tiempo de respuesta"],
  ["cost", "Costo / arancel"],
  ["validity", "Vigencia"],
  ["channel", "Canal de atención"],
];

const replaceAt = (list, index, value) => list.map((item, i) => (i === index ? value : item));
const removeAt = (list, index) => list.filter((_, i) => i !== index);

export default function VersionEditor({ value, onChange }) {
  const set = (patch) => onChange({ ...value, ...patch });
  const setQuestion = (i, patch) => set({ questions: replaceAt(value.questions, i, { ...value.questions[i], ...patch }) });
  const setReq = (i, patch) => set({ requirements: replaceAt(value.requirements, i, { ...value.requirements[i], ...patch }) });

  // Drop conditions that point to a removed question or option.
  function setQuestions(questions) {
    const valid = Object.fromEntries(questions.map((q) => [q.key, q.options.map((o) => o.value)]));
    const requirements = value.requirements.map((r) => ({
      ...r,
      conditions: Object.fromEntries(
        Object.entries(r.conditions)
          .map(([key, values]) => [key, values.filter((v) => valid[key]?.includes(v))])
          .filter(([, values]) => values.length),
      ),
    }));
    set({ questions, requirements });
  }

  function toggle(i, key, option) {
    const conditions = { ...value.requirements[i].conditions };
    const current = conditions[key] ?? [];
    const next = current.includes(option) ? current.filter((v) => v !== option) : [...current, option];
    if (next.length) conditions[key] = next;
    else delete conditions[key];
    setReq(i, { conditions });
  }

  return (
    <>
      <div className="two">
        {FICHA.map(([field, label]) => (
          <label key={field}>
            {label}
            <input required maxLength={100} value={value[field]} onChange={(e) => set({ [field]: e.target.value })} />
          </label>
        ))}
      </div>

      <h2>Preguntas (de 2 a 4)</h2>
      <div>
        {value.questions.map((q, i) => (
          <div className="box" key={q.key}>
            <label>
              Pregunta {i + 1}
              <input required minLength={3} maxLength={255} value={q.text} onChange={(e) => setQuestion(i, { text: e.target.value })} />
            </label>
            {q.options.map((o, j) => (
              <div className="file-row" key={o.value}>
                <input required maxLength={150} aria-label={`Opción ${j + 1}`} placeholder={`Opción ${j + 1}`} className="option-input"
                       value={o.label}
                       onChange={(e) => setQuestions(replaceAt(value.questions, i, { ...q, options: replaceAt(q.options, j, { ...o, label: e.target.value }) }))} />
                {q.options.length > 2 && (
                  <button type="button" className="btn btn-light"
                          onClick={() => setQuestions(replaceAt(value.questions, i, { ...q, options: removeAt(q.options, j) }))}>
                    Quitar
                  </button>
                )}
              </div>
            ))}
            <div className="actions">
              {q.options.length < 6 && (
                <button type="button" className="btn btn-light" onClick={() => setQuestion(i, { options: [...q.options, newOption()] })}>
                  + Opción
                </button>
              )}
              {value.questions.length > 2 && (
                <button type="button" className="btn btn-light danger" onClick={() => setQuestions(removeAt(value.questions, i))}>
                  Eliminar pregunta
                </button>
              )}
            </div>
          </div>
        ))}
        {value.questions.length < 4 && (
          <button type="button" className="btn btn-light" onClick={() => set({ questions: [...value.questions, newQuestion()] })}>
            + Pregunta
          </button>
        )}
      </div>

      <h2>Requisitos y condiciones</h2>
      <p className="muted small">
        Sin casillas marcadas, el requisito aplica a todos. Marcando opciones, solo aplica a esas respuestas.
      </p>
      <div>
        {value.requirements.map((r, i) => (
          <div className="box" key={i}>
            <div className="two">
              <label>
                Requisito
                <input required minLength={3} maxLength={200} value={r.name} onChange={(e) => setReq(i, { name: e.target.value })} />
              </label>
              <label>
                Se valida por interoperabilidad
                <select value={r.document_code ?? ""} onChange={(e) => setReq(i, { document_code: e.target.value || null })}>
                  {DOCUMENT_CODES.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
                </select>
              </label>
            </div>
            <label>
              Detalle (opcional)
              <input maxLength={400} value={r.description} onChange={(e) => setReq(i, { description: e.target.value })} />
            </label>
            {value.questions.map((q, n) => (
              <div className="chips" key={q.key}>
                <strong>Pregunta {n + 1}:</strong>
                {q.options.map((o, j) => (
                  <label key={o.value}>
                    <input type="checkbox" checked={r.conditions[q.key]?.includes(o.value) ?? false}
                           onChange={() => toggle(i, q.key, o.value)} />
                    {o.label || `Opción ${j + 1}`}
                  </label>
                ))}
              </div>
            ))}
            <div className="chips">
              <label>
                <input type="checkbox" checked={r.accepts_upload} onChange={(e) => setReq(i, { accepts_upload: e.target.checked })} />
                Permite precargar archivo
              </label>
              {value.requirements.length > 1 && (
                <button type="button" className="btn btn-light danger" onClick={() => set({ requirements: removeAt(value.requirements, i) })}>
                  Eliminar requisito
                </button>
              )}
            </div>
          </div>
        ))}
        <button type="button" className="btn btn-light" onClick={() => set({ requirements: [...value.requirements, newRequirement()] })}>
          + Requisito
        </button>
      </div>
    </>
  );
}
