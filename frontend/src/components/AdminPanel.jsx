import { useCallback, useEffect, useState } from "react";
import { adminApi } from "../adminApi.js";
import ProcedureForm from "./ProcedureForm.jsx";
import CitizenAccounts from "./CitizenAccounts.jsx";
import Applications from "./Applications.jsx";
import { formatDate } from "../utils.js";

export default function AdminPanel({ user, onLogout }) {
  const [procedures, setProcedures] = useState([]);
  const [log, setLog] = useState([]);
  const [editing, setEditing] = useState(null);
  const [tab, setTab] = useState("applications");
  const [visit, setVisit] = useState(0); // pressing a tab again shows fresh data
  const [error, setError] = useState(null);

  const onError = useCallback(
    (e) => (e.status === 401 ? onLogout() : setError(e.message)),
    [onLogout],
  );

  const load = useCallback(async () => {
    try {
      const [list, entries] = await Promise.all([adminApi.procedures(), adminApi.audit()]);
      setProcedures(list);
      setLog(entries);
    } catch (e) {
      onError(e);
    }
  }, [onError]);

  useEffect(() => { load(); }, [load]);

  if (editing) {
    return <ProcedureForm procedureId={editing} onError={onError}
                          onDone={() => { setEditing(null); load(); }} />;
  }

  return (
    <section>
      <div className="row">
        <h1>{user.institution ?? "Todas las instituciones"}</h1>
        <button className="btn btn-light" onClick={onLogout}>Cerrar sesión</button>
      </div>
      <p className="muted">{user.full_name}</p>
      {error && <p className="error" role="alert">{error}</p>}

      <div className="tabs">
        {[["applications", "Solicitudes"], ["procedures", "Trámites"], ...(user.manages_citizens ? [["citizens", "Ciudadanos"]] : [])].map(([key, label]) => (
          <button key={key} className={`btn ${tab === key ? "" : "btn-light"}`} onClick={() => { setTab(key); setVisit(visit + 1); load(); }}>
            {label}
          </button>
        ))}
      </div>

      {tab === "applications" && <Applications key={visit} onError={onError} onChange={load} />}
      {tab === "citizens" && <CitizenAccounts onError={onError} />}

      {tab === "procedures" && <div className="card">
        <div className="row">
          <h2>Trámites</h2>
          <button className="btn" onClick={() => setEditing("new")}>+ Nuevo trámite</button>
        </div>
        <ul className="procedure-list">
          {procedures.map((p) => (
            <li key={p.id} className="row admin-row">
              <span className="requirement">
                <strong>{p.name}</strong>
                <span className="muted">
                  {p.institution} · versión {p.version} · {formatDate(p.updated_at)} · {p.updated_by}
                </span>
              </span>
              <button className="btn btn-light" onClick={() => setEditing(p.id)}>Editar</button>
            </li>
          ))}
        </ul>
      </div>}

      <div className="card">
        <h2>Bitácora</h2>
        <ul className="procedure-list">
          {log.map((a, i) => (
            <li key={i} className="requirement">
              {a.detail}
              <span className="muted">{formatDate(a.created_at)} · {a.username}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
