"""Validation of procedure content before it is stored as JSON."""
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from .text import clean_text

SLUG = r"^[a-z0-9_]+$"

Words = AfterValidator(lambda v: clean_text(v, min_letters=3))  # names, questions, reasons
Plain = AfterValidator(clean_text)  # may be empty


def _meaningful(value: str) -> str:
    """Short data such as "10 años" or "Sí": needs at least a letter or a number."""
    value = clean_text(value)
    if not any(c.isalnum() for c in value):
        raise ValueError(f"Escriba un dato válido en lugar de '{value[:30]}'")
    return value


Datum = Annotated[str, AfterValidator(_meaningful)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Option(Strict):
    value: str = Field(pattern=SLUG, max_length=40)
    label: Datum = Field(min_length=1, max_length=150)


class Question(Strict):
    key: str = Field(pattern=SLUG, max_length=40)
    text: Annotated[str, Words] = Field(min_length=3, max_length=255)
    options: list[Option] = Field(min_length=2, max_length=6)


class Requirement(Strict):
    name: Annotated[str, Words] = Field(min_length=3, max_length=200)
    description: Annotated[str, Plain] = Field(default="", max_length=400)
    document_code: Literal["CEDULA", "RIF", "PARTIDA_NACIMIENTO", "PASAPORTE"] | None = None
    accepts_upload: bool = True
    # question key -> accepted option values
    conditions: dict[str, list[str]] = Field(default_factory=dict)


class VersionContent(Strict):
    response_time: Datum = Field(min_length=1, max_length=100)
    cost: Datum = Field(min_length=1, max_length=100)
    validity: Datum = Field(min_length=1, max_length=100)
    channel: Datum = Field(min_length=1, max_length=100)
    change_note: Annotated[str, Words] = Field(min_length=3, max_length=255)
    questions: list[Question] = Field(min_length=2, max_length=4)
    requirements: list[Requirement] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistent_rules(self):
        options = {q.key: {o.value for o in q.options} for q in self.questions}
        if len(options) != len(self.questions):
            raise ValueError("Hay preguntas repetidas")
        for q in self.questions:
            labels = {o.label.lower() for o in q.options}
            if len(options[q.key]) != len(q.options) or len(labels) != len(q.options):
                raise ValueError(f"La pregunta '{q.text}' tiene opciones repetidas")
        names = [r.name.lower() for r in self.requirements]
        if len(set(names)) != len(names):
            raise ValueError("Hay requisitos repetidos")
        for r in self.requirements:
            for key, values in r.conditions.items():
                if key not in options:
                    raise ValueError(f"'{r.name}': depende de una pregunta que no existe")
                if not values or not set(values) <= options[key]:
                    raise ValueError(f"'{r.name}': depende de una opción que no existe")
        return self
