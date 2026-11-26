import { Link, Route, Routes } from "react-router-dom";
import Catalog from "./pages/Catalog.jsx";

export default function App() {
  return (
    <>
      <header className="topbar">
        <img src="/logo-gob-mincyt.png" className="gov-logo"
             alt="República Bolivariana de Venezuela · Ministerio del Poder Popular para Ciencia y Tecnología" />
        <Link to="/" className="brand">Gestor de Trámites</Link>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<Catalog />} />
          <Route path="*" element={<p>Página no encontrada.</p>} />
        </Routes>
      </main>
    </>
  );
}
