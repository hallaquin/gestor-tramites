import { useCallback, useState } from "react";
import { adminApi, session } from "../adminApi.js";
import AdminLogin from "../components/AdminLogin.jsx";
import AdminPanel from "../components/AdminPanel.jsx";

export default function Admin() {
  const [auth, setAuth] = useState(() => session.get());

  const logout = useCallback(async () => {
    await adminApi.logout().catch(() => {});
    session.clear();
    setAuth(null);
  }, []);

  if (!auth) return <AdminLogin onLogin={setAuth} />;

  return <AdminPanel user={auth.user} onLogout={logout} />;
}
