import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

// Everyday procedures, offered without having to know which institution handles them.
const SHORTCUTS = ["cedula-identidad", "pasaporte", "rif", "licencia-conducir"];

export default function Catalog() {
  const [query, setQuery] = useState("");
  const [institutions, setInstitutions] = useState(null);
  const [error, setError] = useState(null);

  const searching = query.trim() !== "";
  const all = institutions?.flatMap((i) => i.procedures.map((p) => ({ ...p, institution: i.acronym }))) ?? [];
  const shortcuts = searching ? [] : SHORTCUTS.map((slug) => all.find((p) => p.slug === slug)).filter(Boolean);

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
      <h1>¿Qué trámite necesita?</h1>
      <input type="search" className="search" aria-label="Buscar un trámite" maxLength={80}
             placeholder="Escriba qué necesita. Ej: pasaporte" value={query}
             onChange={(e) => setQuery(e.target.value)} />
      {error && <p className="error" role="alert">{error}</p>}
      {!institutions && !error && <p className="muted">Cargando…</p>}
      {institutions?.length === 0 && <p className="muted">Sin resultados.</p>}

      {shortcuts.length > 0 && (
        <>
          <h2 className="section-title">Los más buscados</h2>
          <ul className="shortcuts">
            {shortcuts.map((p) => (
              <li key={p.slug}>
                <Link to={`/tramite/${p.slug}`}>
                  <strong>{p.name}</strong>
                  <span>{p.institution}</span>
                </Link>
              </li>
            ))}
          </ul>
          <h2 className="section-title">Por institución</h2>
        </>
      )}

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
