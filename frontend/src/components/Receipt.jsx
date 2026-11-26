import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { citizenBlob } from "../citizenApi.js";

export default function Receipt({ list, missing, onGenerate }) {
  const [confirming, setConfirming] = useState(false);
  const [qr, setQr] = useState(null);

  useEffect(() => {
    if (!list.code) return;
    let url;
    citizenBlob(`/api/checklists/${list.id}/qr.png`)
      .then((blob) => setQr((url = URL.createObjectURL(blob))))
      .catch(() => setQr(null));
    return () => url && URL.revokeObjectURL(url);
  }, [list.id, list.code]);

  async function download() {
    const url = URL.createObjectURL(await citizenBlob(`/api/checklists/${list.id}/receipt.pdf`));
    const link = Object.assign(document.createElement("a"), { href: url, download: `${list.code}.pdf` });
    link.click();
    URL.revokeObjectURL(url);
  }

  function generate() {
    setConfirming(false);
    onGenerate();
  }

  if (list.code) {
    return (
      <div className="card receipt">
        <h2>Comprobante</h2>
        {qr && <img src={qr} alt="Código QR de verificación" />}
        <p><strong>{list.code}</strong></p>
        <div className="actions">
          <button className="btn" onClick={download}>Descargar PDF</button>
          <Link className="btn btn-light" to={list.verification_path}>Ver verificación</Link>
        </div>
        <p className="muted note">Si cambia los archivos, deberá generar un comprobante nuevo.</p>
      </div>
    );
  }

  return (
    <div className="card receipt">
      <h2>Comprobante</h2>
      {confirming ? (
        <div role="alertdialog" aria-label="Confirmar comprobante">
          <p>Faltan {missing.length} {missing.length === 1 ? "documento" : "documentos"}:</p>
          <ul className="missing">
            {missing.map((i) => <li key={i.id}>{i.name}</li>)}
          </ul>
          <div className="actions">
            <button className="btn" onClick={generate}>Generar así</button>
            <button className="btn btn-light" onClick={() => setConfirming(false)}>Volver</button>
          </div>
        </div>
      ) : (
        <button className="btn" onClick={() => (missing.length ? setConfirming(true) : generate())}>
          Generar comprobante
        </button>
      )}
    </div>
  );
}
