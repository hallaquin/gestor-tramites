import { useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import MyApplications from "../components/MyApplications.jsx";
import { citizenRequest, citizenSession, isReady, useCitizen } from "../citizenApi.js";
import CitizenLogin from "../components/CitizenLogin.jsx";
import ChangePassword from "../components/ChangePassword.jsx";

export default function Account() {
  const auth = useCitizen();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const back = params.get("volver");

  // Return to where the citizen was, only to paths inside this app.
  useEffect(() => {
    if (isReady(auth) && back?.startsWith("/") && !back.startsWith("//")) navigate(back, { replace: true });
  }, [auth, back, navigate]);

  async function logout() {
    await citizenRequest("/api/citizen/logout", { method: "POST" }).catch(() => {});
    citizenSession.set(null);
  }

  if (!auth) return <CitizenLogin />;
  if (auth.citizen.must_change_password) return <ChangePassword auth={auth} />;

  return (
    <section>
      <div className="row">
        <h1>{auth.citizen.name}</h1>
        <button className="btn btn-light" onClick={logout}>Cerrar sesión</button>
      </div>
      <p className="muted">{auth.citizen.document_id}</p>
      <MyApplications />
    </section>
  );
}
