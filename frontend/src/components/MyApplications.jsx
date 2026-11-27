import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { citizenRequest } from "../citizenApi.js";
import { STATUS } from "../status.js";

export default function MyApplications() {
  const [lists, setLists] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    citizenRequest("/api/citizen/checklists").then(setLists).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="card">
      <h2>Mis solicitudes</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {lists?.length === 0 && <p className="muted">Aún no tiene solicitudes. <Link to="/">Consultar trámites</Link></p>}
      <ul className="procedure-list">
        {lists?.map((l) => (
          <li key={l.id}>
            <Link to={`/lista/${l.id}`}>
              <strong>{l.procedure}</strong> · {STATUS[l.status]}
              <br />
              <span className="muted">
                {l.done} de {l.total} documentos listos{l.reason && `. Motivo: ${l.reason}`}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
