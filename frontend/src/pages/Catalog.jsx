import { useEffect, useState } from "react";

export default function Catalog() {
  const [institutions, setInstitutions] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch("/api/procedures")
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then(setInstitutions)
      .catch(() => setError("No fue posible cargar los trámites."));
  }, []);

  return (
    <section>
      <h1>Consulta de trámites</h1>
      {error && <p className="error">{error}</p>}
      {!institutions && !error && <p className="muted">Cargando…</p>}

      {institutions?.map((institution) => (
        <div className="card" key={institution.acronym}>
          <h2>{institution.acronym}</h2>
          <p className="muted">{institution.name}</p>
          <ul className="procedure-list">
            {institution.procedures.map((p) => (
              <li key={p.slug}>{p.name}</li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
