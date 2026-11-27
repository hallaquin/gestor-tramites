import { useCallback, useEffect, useState } from "react";
import { adminApi } from "../adminApi.js";
import { STATUS } from "../status.js";
import { formatDate } from "../utils.js";

export default function Applications({ onError, onChange }) {
  const [list, setList] = useState(null);
  const [open, setOpen] = useState(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState(null);

  const handle = useCallback((e) => (e.status === 401 ? onError(e) : setError(e.message)), [onError]);

  const load = useCallback(() => {
    adminApi.applications().then(setList).catch(handle);
  }, [handle]);

  useEffect(() => { load(); }, [load]);

  async function run(action) {
    setError(null);
    try {
      await action();
    } catch (e) {
      handle(e);
    }
  }

  const show = (id) => run(async () => {
    setReason("");
    setOpen(await adminApi.application(id));
  });

  const decide = (approve) => run(async () => {
    setOpen(await adminApi.decide(open.id, { approve, reason }));
    load();
    onChange();
  });

  const download = (item) => run(async () => {
    const url = URL.createObjectURL(await adminApi.file(open.id, item.id));
    Object.assign(document.createElement("a"), { href: url, download: item.file_name }).click();
    URL.revokeObjectURL(url);
    onChange(); // the access was logged
  });

  if (open) {
    return (
      <div className="card">
        <button className="btn btn-light" onClick={() => setOpen(null)}>← Solicitudes</button>
        <h2>{open.procedure}</h2>
        <p>{open.citizen} · {open.document_id}<br />
          <span className="muted">{STATUS[open.status]} · consignada el {formatDate(open.submitted_at)}</span></p>
        <ul className="procedure-list">
          {open.items.map((i) => (
            <li key={i.id} className="row admin-row">
              <span className="requirement">
                {i.name}
                <span className="muted">
                  {i.verified_by ? `Verificado por ${i.verified_by}`
                    : i.file_name ?? (i.accepts_upload ? "No consignado" : "Se presenta en taquilla")}
                </span>
              </span>
              {i.file_name && <button className="btn btn-light" onClick={() => download(i)}>Ver archivo</button>}
            </li>
          ))}
        </ul>
        {error && <p className="error" role="alert">{error}</p>}
        {open.status === "SUBMITTED" ? (
          <div className="fields">
            <label>
              Motivo (obligatorio para rechazar)
              <input maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} />
            </label>
            <div className="actions">
              <button className="btn" onClick={() => decide(true)}>Aprobar</button>
              <button className="btn btn-light danger" disabled={reason.trim().length < 3} onClick={() => decide(false)}>
                Rechazar
              </button>
            </div>
          </div>
        ) : (
          <p className="muted">Revisada por {open.reviewed_by}{open.reason && `: ${open.reason}`}</p>
        )}
      </div>
    );
  }

  return (
    <div className="card">
      <h2>Solicitudes recibidas</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {list?.length === 0 && <p className="muted">No hay solicitudes.</p>}
      <ul className="procedure-list">
        {list?.map((a) => (
          <li key={a.id} className="row admin-row">
            <span className="requirement">
              <strong>{a.procedure}</strong>
              <span className="muted">
                {a.citizen} · {a.document_id} · {STATUS[a.status]} · {a.files} {a.files === 1 ? "archivo" : "archivos"}
                {a.missing > 0 && `, faltan ${a.missing}`}
              </span>
            </span>
            <button className="btn btn-light" onClick={() => show(a.id)}>
              {a.status === "SUBMITTED" ? "Revisar" : "Ver"}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
