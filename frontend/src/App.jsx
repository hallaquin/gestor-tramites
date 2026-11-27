import { Link, NavLink, Route, Routes } from "react-router-dom";
import Catalog from "./pages/Catalog.jsx";
import Procedure from "./pages/Procedure.jsx";
import Checklist from "./pages/Checklist.jsx";
import Verify from "./pages/Verify.jsx";
import Admin from "./pages/Admin.jsx";
import Account from "./pages/Account.jsx";
import { useCitizen } from "./citizenApi.js";

export default function App() {
  const citizen = useCitizen();
  return (
    <>
      <header className="topbar">
        <img src="/logo-gob-mincyt.png" className="gov-logo"
             alt="República Bolivariana de Venezuela · Ministerio del Poder Popular para Ciencia y Tecnología" />
        <Link to="/" className="brand">Gestor de Trámites</Link>
        <nav className="header-links">
          <NavLink to="/cuenta">{citizen ? "Mi cuenta" : "Ingresar"}</NavLink>
          <NavLink to="/admin">Acceso institucional</NavLink>
        </nav>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<Catalog />} />
          <Route path="/tramite/:slug" element={<Procedure />} />
          <Route path="/lista/:id" element={<Checklist />} />
          <Route path="/verificar/:code" element={<Verify />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/cuenta" element={<Account />} />
          <Route path="*" element={<p>Página no encontrada.</p>} />
        </Routes>
      </main>
    </>
  );
}
