"""Example data. Names are real; descriptions are referential for the demo."""
from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Institution, Procedure

INSTITUTIONS = {
    "SAIME": "Servicio Administrativo de Identificación, Migración y Extranjería",
    "SENIAT": "Servicio Nacional Integrado de Administración Aduanera y Tributaria",
    "INTT": "Instituto Nacional de Transporte Terrestre",
    "SAREN": "Servicio Autónomo de Registros y Notarías",
}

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
        db.add_all(institutions.values())
        for acronym, slug, name, category, summary, keywords in PROCEDURES:
            db.add(Procedure(institution=institutions[acronym], slug=slug, name=name,
                             category=category, summary=summary, keywords=keywords))
        db.commit()
        print(f"Seed: {len(INSTITUTIONS)} institutions, {len(PROCEDURES)} procedures.")


if __name__ == "__main__":
    seed()
