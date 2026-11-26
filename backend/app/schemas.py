from typing import Literal

from pydantic import BaseModel, Field, model_validator

ALLOWED_PREFIXES = {"CEDULA": {"V", "E"}, "RIF": {"V", "E", "J", "G"}}


class Document(BaseModel):
    """Venezuelan ID: cédula (V/E) or RIF (V/E/J/G)."""

    document_type: Literal["CEDULA", "RIF"]
    document_prefix: Literal["V", "E", "J", "G"]
    document_number: str = Field(max_length=20)

    @model_validator(mode="after")
    def validate_document(self):
        if self.document_prefix not in ALLOWED_PREFIXES[self.document_type]:
            raise ValueError(f"Prefijo {self.document_prefix} no válido para {self.document_type}")
        digits = "".join(c for c in self.document_number if c.isdigit())
        if self.document_type == "CEDULA" and not 5 <= len(digits) <= 9:
            raise ValueError("La cédula debe tener entre 5 y 9 dígitos")
        if self.document_type == "RIF" and len(digits) != 9:
            raise ValueError("El RIF debe tener 9 dígitos (ej. 12345678-9)")
        self.document_number = digits
        return self

    @property
    def document_id(self) -> str:
        n = self.document_number
        if self.document_type == "RIF":
            return f"{self.document_prefix}-{n[:8]}-{n[8]}"
        return f"{self.document_prefix}-{n}"


class CaseIn(BaseModel):
    answers: dict[str, str] = Field(max_length=10)
    # Optional: without it the citizen just sees the full list.
    document: Document | None = None


class ChecklistIn(CaseIn):
    document: Document  # a saved list always belongs to someone
