import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Receipt from "../components/Receipt.jsx";
import Submission from "../components/Submission.jsx";
import { citizenRequest, isReady, useCitizen } from "../citizenApi.js";

export default function Checklist() {
  const { id } = useParams();
  const [list, setList] = useState(null);
  const [error, setError] = useState(null);
  const signedIn = isReady(useCitizen());

  // Every endpoint returns the updated list.
  async function request(path = "", options) {
    setError(null);
    try {
      setList(await citizenRequest(`/api/checklists/${id}${path}`, options));
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => { if (signedIn) request(); }, [id, signedIn]);

  function upload(item, event) {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) return setError("El archivo es muy grande. Máximo 5 MB.");
    if (!/\.(pdf|jpe?g|png)$/i.test(file.name)) return setError("Solo se aceptan fotos (JPG, PNG) o PDF.");
    const form = new FormData();
    form.append("file", file);
    request(`/items/${item.id}/file`, { method: "POST", form });
  }

  if (!signedIn) {
    return (
      <p className="card">
        <Link to={`/cuenta?volver=/lista/${id}`}>Ingrese a su cuenta</Link> para ver esta lista.
      </p>
    );
  }
  if (!list) return <p className={error ? "error" : "muted"}>{error ?? "Cargando…"}</p>;

  const verified = list.items.filter((i) => i.verified_by);
  const pending = list.items.filter((i) => !i.verified_by && i.accepts_upload);
  const inPerson = list.items.filter((i) => !i.verified_by && !i.accepts_upload);
  // What is shown at the counter does not count towards progress.
  const total = verified.length + pending.length;
  const done = list.items.filter((i) => i.done).length;
  const locked = list.status === "SUBMITTED" || list.status === "APPROVED";

  return (
    <section>
      <Link to={`/tramite/${list.procedure.slug}`} className="back">← Volver</Link>
      <h1>{list.procedure.name}: requisitos</h1>
      <p className="muted">Solicitante: {list.document_id}</p>
      <progress className="progress" value={done} max={total} aria-label="Documentos listos" />
      <p>{done} de {total} documentos listos</p>
      {error && <p className="error" role="alert">{error}</p>}
      {list.outdated && (
        <p className="card invalid">
          La institución actualizó los requisitos.{" "}
          <Link to={`/tramite/${list.procedure.slug}`}>Genere una lista nueva</Link>.
        </p>
      )}

      {verified.length > 0 && (
        <div className="card verified">
          <h2>Ya lo tenemos</h2>
          <ul className="procedure-list">
            {verified.map((i) => (
              <li key={i.id} className="requirement">
                ✓ {i.name}
                <span className="muted">Verificado por {i.verified_by}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {pending.length > 0 && (
        <div className="card">
          <h2>Le falta</h2>
          <ul className="procedure-list">
            {pending.map((i) => (
              <li key={i.id} className="requirement">
                <strong><span aria-hidden="true">{i.done ? "✓" : "○"}</span> {i.name}</strong>
                {i.description && <span className="muted">{i.description}</span>}
                {locked ? (
                  <span className="muted">{i.file_name ?? "Sin archivo"}</span>
                ) : i.file_name ? (
                  <span className="file-row">
                    {i.file_name}
                    <button className="btn btn-light" onClick={() => request(`/items/${i.id}/file`, { method: "DELETE" })}>
                      Quitar
                    </button>
                  </span>
                ) : (
                  <label className="btn upload">
                    Subir foto o PDF
                    <input type="file" accept=".pdf,.jpg,.jpeg,.png" aria-label={`Subir ${i.name}`}
                           className="sr-only" onChange={(e) => upload(i, e)} />
                  </label>
                )}
              </li>
            ))}
          </ul>
          <p className="muted note">Foto o PDF, hasta 5 MB.</p>
        </div>
      )}

      {inPerson.length > 0 && (
        <div className="card">
          <h2>Lleve a la oficina</h2>
          <ul className="procedure-list">
            {inPerson.map((i) => <li key={i.id} className="requirement">{i.name}</li>)}
          </ul>
        </div>
      )}

      <Submission list={list} missing={pending.filter((i) => !i.done)}
                  onSubmit={() => request("/submit", { method: "POST" })} />

      <Receipt list={list} missing={pending.filter((i) => !i.done)}
               onGenerate={() => request("/receipt", { method: "POST" })} />

      <p className="muted note">Guarde el enlace de esta página para volver a su lista.</p>
    </section>
  );
}
