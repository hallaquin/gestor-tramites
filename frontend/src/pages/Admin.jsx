import { useCallback, useState } from "react";
import { adminApi, session } from "../adminApi.js";
import AdminLogin from "../components/AdminLogin.jsx";

export default function Admin() {
  const [auth, setAuth] = useState(() => session.get());

  const logout = useCallback(async () => {
    await adminApi.logout().catch(() => {});
    session.clear();
    setAuth(null);
  }, []);

  if (!auth) return <AdminLogin onLogin={setAuth} />;

  return (
    <section>
      <div className="row">
        <h1>{auth.user.institution ?? "Todas las instituciones"}</h1>
        <button className="btn btn-light" onClick={logout}>Cerrar sesión</button>
      </div>
      <p className="muted">{auth.user.full_name}</p>
    </section>
  );
}
