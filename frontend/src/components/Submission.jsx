import { useState } from "react";
import { STATUS } from "../status.js";

export default function Submission({ list, missing, onSubmit }) {
  const [confirming, setConfirming] = useState(false);

  function send() {
    setConfirming(false);
    onSubmit();
  }

  if (list.status === "SUBMITTED" || list.status === "APPROVED") {
    return (
      <div className="card verified">
        <h2>{STATUS[list.status]}</h2>
        <p>
          {list.status === "SUBMITTED"
            ? "La institución está revisando su solicitud."
            : "Aprobada. Lleve a la oficina lo que se indica."}
        </p>
      </div>
    );
  }

  return (
    <div className="card receipt">
      <h2>Enviar solicitud</h2>
      {list.status === "REJECTED" && (
        <p className="card invalid">Rechazada: {list.reason}. Corrija y envíe de nuevo.</p>
      )}
      {confirming ? (
        <div role="alertdialog" aria-label="Confirmar envío">
          <p>
            {missing.length
              ? `Faltan ${missing.length} ${missing.length === 1 ? "documento" : "documentos"}:`
              : "Después de enviar no podrá cambiar los archivos."}
          </p>
          {missing.length > 0 && <ul className="missing">{missing.map((i) => <li key={i.id}>{i.name}</li>)}</ul>}
          <div className="actions">
            <button className="btn" onClick={send}>Sí, enviar</button>
            <button className="btn btn-light" onClick={() => setConfirming(false)}>Volver</button>
          </div>
        </div>
      ) : (
        <button className="btn" onClick={() => setConfirming(true)}>Enviar</button>
      )}
    </div>
  );
}
