import { Link, Route, Routes } from "react-router-dom";
import Catalog from "./pages/Catalog.jsx";
import Procedure from "./pages/Procedure.jsx";
import Checklist from "./pages/Checklist.jsx";
import Verify from "./pages/Verify.jsx";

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
          <Route path="/tramite/:slug" element={<Procedure />} />
          <Route path="/lista/:id" element={<Checklist />} />
          <Route path="/verificar/:code" element={<Verify />} />
          <Route path="*" element={<p>Página no encontrada.</p>} />
        </Routes>
      </main>
    </>
  );
}
