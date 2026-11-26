"""Example data. Names are real; fees, times and offices are REFERENTIAL, not official."""
from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import (
    Institution,
    Office,
    Procedure,
    Question,
    QuestionOption,
    Requirement,
    RequirementCondition,
)
from .seed_rules import IN_PERSON, RULES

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


def add_rules(procedure: Procedure) -> None:
    question_data, requirement_data = RULES[procedure.slug]
    questions = {
        q["key"]: Question(key=q["key"], text=q["text"], position=n,
                           options=[QuestionOption(value=v, label=l) for v, l in q["options"]])
        for n, q in enumerate(question_data)
    }
    procedure.questions = list(questions.values())
    procedure.requirements = [
        Requirement(position=n, name=r["name"], description=r["description"],
                    document_code=r["code"],
                    accepts_upload=r["name"] not in IN_PERSON, conditions=[
            RequirementCondition(question=questions[key], option_value=value)
            for key, values in r["conditions"].items()
            for value in values
        ])
        for n, r in enumerate(requirement_data)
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
            response_time, cost, validity, channel = DETAILS[slug]
            procedure = Procedure(institution=institutions[acronym], slug=slug, name=name,
                             category=category, summary=summary, keywords=keywords,
                             response_time=response_time, cost=cost, validity=validity,
                             channel=channel)
            add_rules(procedure)
            db.add(procedure)
        db.commit()
        print(f"Seed: {len(INSTITUTIONS)} institutions, {len(PROCEDURES)} procedures.")


if __name__ == "__main__":
    seed()
