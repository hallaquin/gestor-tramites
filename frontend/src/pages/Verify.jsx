import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

export default function Verify() {
  const { code } = useParams();
  const [params] = useSearchParams();
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const query = new URLSearchParams({ s: params.get("s") ?? "" });
    fetch(`/api/verify/${encodeURIComponent(code)}?${query}`)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then(setResult)
      .catch(() => setError("No fue posible verificar el comprobante."));
  }, [code, params]);

  if (!result) return <p className={error ? "error" : "muted"}>{error ?? "Verificando…"}</p>;

  if (!result.valid) {
    return (
      <section>
        <h1>Comprobante no válido</h1>
        <div className="card invalid">{result.reason}</div>
      </section>
    );
  }

  return (
    <section>
      <h1>Comprobante válido</h1>
      <div className="card verified">
        <p><strong>{result.code}</strong></p>
        <p>{result.procedure} · {result.institution}</p>
        <p>Solicitante: {result.document}</p>
        <p>Emitido: {new Date(result.issued_at).toLocaleString("es-VE", { dateStyle: "medium", timeStyle: "short" })}</p>
        <p>{result.done} de {result.total} documentos listos</p>
        <p className="muted">
          Versión de requisitos {result.version}{result.outdated && " (existe una más reciente)"}
        </p>
      </div>
    </section>
  );
}
