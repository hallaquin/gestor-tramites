import { useEffect, useState } from "react";
import { adminApi } from "../adminApi.js";
import VersionEditor, { emptyContent } from "./VersionEditor.jsx";
import { formatDate } from "../utils.js";

const NEW_PROCEDURE = { institution_id: "", name: "", category: "", keywords: "", summary: "" };

/** Edits an existing procedure (publishes a new version) or creates one. */
export default function ProcedureForm({ procedureId, onDone, onError }) {
  const isNew = procedureId === "new";
  const [data, setData] = useState(null);
  const [institutions, setInstitutions] = useState([]);
  const [meta, setMeta] = useState(NEW_PROCEDURE);
  const [content, setContent] = useState(isNew ? emptyContent : null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (isNew) {
      adminApi.institutions().then(setInstitutions).catch(onError);
    } else {
      adminApi.procedure(procedureId)
        .then((p) => {
          setData(p);
          setContent({ ...p.content, change_note: "" });
        })
        .catch(onError);
    }
  }, [isNew, procedureId, onError]);

  if (!content) return <p className="muted">Cargando…</p>;

  const set = (field) => (e) => setMeta({ ...meta, [field]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      if (isNew) await adminApi.create({ ...meta, institution_id: Number(meta.institution_id), content });
      else await adminApi.publish(procedureId, content);
      onDone();
    } catch (err) {
      if (err.status === 401) onError(err);
      else setError(err.message);
    }
  }

  return (
    <section>
      <button className="btn btn-light" onClick={onDone}>← Volver</button>
      <h1>{isNew ? "Nuevo trámite" : `${data.name} (versión ${data.version})`}</h1>
      <form onSubmit={submit} className="card fields">
        {isNew && (
          <>
            <div className="two">
              <label>
                Institución
                <select required value={meta.institution_id} onChange={set("institution_id")}>
                  <option value="" disabled>Seleccione</option>
                  {institutions.map((i) => <option key={i.id} value={i.id}>{i.acronym}</option>)}
                </select>
              </label>
              <label>Nombre del trámite<input required minLength={3} maxLength={200} value={meta.name} onChange={set("name")} /></label>
              <label>Categoría<input required minLength={3} maxLength={50} value={meta.category} onChange={set("category")} /></label>
              <label>Palabras clave<input maxLength={255} value={meta.keywords} onChange={set("keywords")} /></label>
            </div>
            <label>Descripción<textarea rows={2} maxLength={1000} value={meta.summary} onChange={set("summary")} /></label>
          </>
        )}
        <VersionEditor value={content} onChange={setContent} />
        <label>
          Motivo del cambio
          <input required minLength={3} maxLength={255} value={content.change_note}
                 onChange={(e) => setContent({ ...content, change_note: e.target.value })} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn">{isNew ? "Crear trámite" : "Publicar nueva versión"}</button>
      </form>

      {data && (
        <div className="card">
          <h2>Historial de versiones</h2>
          <ul className="procedure-list">
            {data.history.map((v) => (
              <li key={v.number} className="requirement">
                Versión {v.number}: {v.change_note}
                <span className="muted">{formatDate(v.published_at)} · {v.published_by}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
