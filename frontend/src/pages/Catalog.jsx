import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

export default function Catalog() {
  const [query, setQuery] = useState("");
  const [institutions, setInstitutions] = useState(null);
  const [error, setError] = useState(null);

  const searching = query.trim() !== "";

  useEffect(() => {
    let stale = false; // ignore answers to a previous search
    const timer = setTimeout(() => {
      fetch(`/api/procedures?${new URLSearchParams({ q: query })}`)
        .then((res) => (res.ok ? res.json() : Promise.reject()))
        .then((data) => {
          if (stale) return;
          setInstitutions(data);
          setError(null);
        })
        .catch(() => !stale && setError("No fue posible cargar los trámites."));
    }, 250);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <section>
      <h1>Consulta de trámites</h1>
      <input type="search" className="search" aria-label="Buscar por palabra clave"
             placeholder="Buscar por palabra clave" value={query}
             onChange={(e) => setQuery(e.target.value)} />
      {error && <p className="error">{error}</p>}
      {!institutions && !error && <p className="muted">Cargando…</p>}
      {institutions?.length === 0 && <p className="muted">Sin resultados.</p>}

      {institutions?.map((institution) => (
        // Closed by default; opened while searching so matches are visible.
        <details className="card" key={`${institution.acronym}-${searching}`} open={searching}>
          <summary>
            <strong>{institution.acronym}</strong>
            <span className="muted">{institution.name}</span>
          </summary>
          <ul className="procedure-list">
            {institution.procedures.map((p) => (
              <li key={p.slug}>
                <Link to={`/tramite/${p.slug}`}>{p.name}</Link>
              </li>
            ))}
          </ul>
        </details>
      ))}
    </section>
  );
}
