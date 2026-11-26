import Catalog from "./pages/Catalog.jsx";

export default function App() {
  return (
    <>
      <header className="topbar">
        <img src="/logo-gob-mincyt.png" className="gov-logo"
             alt="República Bolivariana de Venezuela · Ministerio del Poder Popular para Ciencia y Tecnología" />
        <span className="brand">Gestor de Trámites</span>
      </header>
      <main className="container">
        <Catalog />
      </main>
    </>
  );
}
