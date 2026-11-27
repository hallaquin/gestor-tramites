import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Questionnaire from "../components/Questionnaire.jsx";

export default function Procedure() {
  const { slug } = useParams();
  const [procedure, setProcedure] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setProcedure(null);
    setError(null);
    fetch(`/api/procedures/${slug}`)
      .then((res) => {
        if (res.ok) return res.json();
        throw new Error(res.status === 404 ? "Trámite no encontrado." : "No fue posible cargar el trámite.");
      })
      .then(setProcedure)
      .catch((e) => setError(e.message));
  }, [slug]);

  const back = <Link to="/" className="back">← Volver</Link>;

  if (!procedure) {
    return <section>{back}<p className={error ? "error" : "muted"}>{error ?? "Cargando…"}</p></section>;
  }

  const sheet = [
    ["Tiempo de respuesta", procedure.response_time],
    ["Costo", procedure.cost],
    ["Vigencia", procedure.validity],
    ["Canal de atención", procedure.channel],
  ];

  return (
    <section>
      {back}
      <h1>{procedure.name}</h1>
      <p className="muted">{procedure.institution.name}. {procedure.summary}</p>

      <dl className="sheet">
        {sheet.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <div className="card">
        <h2>Oficinas</h2>
        {procedure.offices.map((o) => (
          <p key={o.name}>
            <strong>{o.name}</strong><br />
            {o.address}<br />
            <span className="muted">{o.hours}</span>
          </p>
        ))}
      </div>

      <Questionnaire key={procedure.slug} slug={procedure.slug} questions={procedure.questions} />

      <p className="muted note">Datos de ejemplo. Confirme con la institución.</p>
    </section>
  );
}
