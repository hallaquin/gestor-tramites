"""Example data. Names are real; fees, times and offices are REFERENTIAL, not official."""
import os

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Institution, Office, Procedure, User
from .publish import publish_version
from .content import VersionContent
from .security import hash_password
from .seed_rules import RULES

INSTITUTIONS = {
    "SAIME": "Servicio Administrativo de Identificación, Migración y Extranjería",
    "SENIAT": "Servicio Nacional Integrado de Administración Aduanera y Tributaria",
    "INTT": "Instituto Nacional de Transporte Terrestre",
    "SAREN": "Servicio Autónomo de Registros y Notarías",
}

# slug -> (response time, cost, validity, channel)
DETAILS = {
    "cedula-identidad": ("Mismo día", "Gratuito", "10 años", "Presencial"),
    "pasaporte": ("30 días hábiles", "Arancel vigente", "10 años", "En línea y presencial"),
    "rif": ("Mismo día", "Gratuito", "3 años", "En línea y presencial"),
    "licencia-conducir": ("15 días hábiles", "Arancel vigente", "10 años", "Presencial"),
    "registro-compania": ("15 a 30 días hábiles", "Arancel vigente",
                          "Según el acta constitutiva", "En línea y presencial"),
}

# institution -> (office name, address)
OFFICES = {
    "SAIME": ("Oficina SAIME Caracas", "Av. Baralt, Caracas"),
    "SENIAT": ("Gerencia Regional Capital", "Los Ruices, Caracas"),
    "INTT": ("Oficina INTT Caracas", "Distrito Capital"),
    "SAREN": ("Registro Mercantil", "Municipio Libertador, Caracas"),
}
OFFICE_HOURS = "Lunes a viernes, 8:00 a. m. a 3:00 p. m."

# (institution, slug, name, category, summary, keywords)
PROCEDURES = [
    ("SAIME", "cedula-identidad", "Cédula de identidad", "identidad",
     "Obtención o renovación del documento de identidad.",
     "identificacion documento carnet"),
    ("SAIME", "pasaporte", "Pasaporte", "identidad",
     "Documento de viaje para salir del país.",
     "viaje exterior migracion visa"),
    ("SENIAT", "rif", "Registro Único de Información Fiscal (RIF)", "tributos",
     "Inscripción o actualización en el registro fiscal.",
     "impuestos contribuyente tributario"),
    ("INTT", "licencia-conducir", "Licencia de conducir", "transporte",
     "Licencia para conducir vehículos de uso particular.",
     "manejar vehiculo carro moto"),
    ("SAREN", "registro-compania", "Registro de compañía anónima", "registros",
     "Constitución de una compañía anónima ante el registro mercantil.",
     "empresa sociedad negocio mercantil"),
]


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(Institution).limit(1)):
            return  # already loaded

        institutions = {a: Institution(acronym=a, name=n) for a, n in INSTITUTIONS.items()}
        for acronym, (office, address) in OFFICES.items():
            institutions[acronym].offices.append(Office(name=office, address=address, hours=OFFICE_HOURS))
        db.add_all(institutions.values())
        for acronym, slug, name, category, summary, keywords in PROCEDURES:
            procedure = Procedure(institution=institutions[acronym], slug=slug, name=name,
                                  category=category, summary=summary, keywords=keywords)
            db.add(procedure)
            response_time, cost, validity, channel = DETAILS[slug]
            questions, requirements = RULES[slug]
            content = VersionContent(
                response_time=response_time, cost=cost, validity=validity, channel=channel,
                change_note="Carga inicial", questions=questions, requirements=requirements)
            publish_version(db, procedure, content, "seed")

        # Initial passwords: change them through the environment before the first start.
        db.add_all([
            User(username="admin", full_name="Administrador general",
                 password_hash=hash_password(os.getenv("ADMIN_PASSWORD", "Admin2026!"))),
            User(username="saime", full_name="Funcionario SAIME", institution=institutions["SAIME"],
                 password_hash=hash_password(os.getenv("OFFICIAL_PASSWORD", "Funcionario2026!"))),
        ])
        db.commit()
        print(f"Seed: {len(INSTITUTIONS)} institutions, {len(PROCEDURES)} procedures.")


if __name__ == "__main__":
    seed()
