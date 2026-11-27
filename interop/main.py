"""Mock of the State interoperability bus: which documents other entities already hold.

All records are fictitious. Only document status is returned, never personal data.
"""
import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException

API_KEY = os.getenv("INTEROP_API_KEY", "interop-demo-key")

SAIME = "SAIME (simulado)"
SENIAT = "SENIAT (simulado)"
CIVIL = "Registro Civil (simulado)"


def record(code: str, entity: str, status: str = "VIGENTE") -> dict:
    return {"code": code, "entity": entity, "status": status}


RECORDS: dict[str, list[dict]] = {
    # Adult with everything on file
    "V-12345678": [record("CEDULA", SAIME), record("RIF", SENIAT), record("PARTIDA_NACIMIENTO", CIVIL),
                   record("PASAPORTE", SAIME, "VENCIDO")],
    # Expired RIF
    "V-23456789": [record("CEDULA", SAIME), record("RIF", SENIAT, "VENCIDO")],
    # Minor
    "V-34567890": [record("CEDULA", SAIME), record("PARTIDA_NACIMIENTO", CIVIL)],
    # Foreign resident
    "E-81234567": [record("CEDULA", SAIME), record("PASAPORTE", "Autoridad extranjera (simulado)")],
    # Company
    "J-31234567-8": [record("RIF", SENIAT)],
}

app = FastAPI(title="Interoperabilidad (simulada)", version="1.0.0")


def check_api_key(x_api_key: str = Header(default="")) -> None:
    if not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "API key inválida")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/citizens/{document_id}/records", dependencies=[Depends(check_api_key)])
def citizen_records(document_id: str):
    return {"document_id": document_id, "records": RECORDS.get(document_id, [])}
