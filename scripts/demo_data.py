"""Fills a running Gestor de Trámites with fictitious citizens and applications.

It only uses the public API, like real officials and citizens would.
To start over: docker compose down -v && docker compose up -d

Usage: python3 scripts/demo_data.py [http://localhost:8081]
"""
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8081"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin2026!")
CITIZEN_PASSWORD = "Ciudadano2026!"  # only for these demo accounts

# A tiny but well-formed PDF to stand for a scanned document.
SAMPLE_PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)

# (cedula prefix and number, name, procedure, answers, decision)
CITIZENS = [
    ("V", "12345678", "María González", None, None, None),  # free to show the flow live
    ("V", "23456789", "José Rodríguez", "licencia-conducir",
     {"solicitud": "renovacion", "vehiculo": "carro"}, None),  # waiting for review
    ("E", "81234567", "Ana Martínez", "pasaporte",
     {"edad": "mayor", "solicitud": "primera"}, {"approve": True}),
    ("V", "34567890", "Luis Hernández", "cedula-identidad",
     {"edad": "menor", "solicitud": "primera"},
     {"approve": False, "reason": "La partida de nacimiento no es legible"}),
]


def call(path, body=None, token=None, file=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if file is not None:
        boundary = uuid.uuid4().hex
        data = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="documento.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        ).encode() + file + f"\r\n--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    method = "GET" if data is None else "POST"
    request = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def citizen_session(admin, prefix, number, name):
    """Creates the account like SAIME would; returns the citizen's token, or None if it existed."""
    document = {"document_type": "CEDULA", "document_prefix": prefix, "document_number": number}
    try:
        temporary = call("/api/admin/citizens", {**document, "name": name}, admin)["temporary_password"]
    except urllib.error.HTTPError as error:
        if error.code == 409:
            return None
        raise
    token = call("/api/citizen/login", {**document, "password": temporary})["token"]
    call("/api/citizen/password",
         {"current_password": temporary, "new_password": CITIZEN_PASSWORD}, token)
    return token


def apply(token, slug, answers):
    checklist = call(f"/api/procedures/{slug}/checklists", {"answers": answers}, token)
    for item in checklist["items"]:
        if item["accepts_upload"] and not item["verified_by"]:
            call(f"/api/checklists/{checklist['id']}/items/{item['id']}/file",
                 token=token, file=SAMPLE_PDF)
    call(f"/api/checklists/{checklist['id']}/receipt", {}, token)
    call(f"/api/checklists/{checklist['id']}/submit", {}, token)
    return checklist["id"]


def main():
    admin = call("/api/admin/login", {"username": "admin", "password": ADMIN_PASSWORD})["token"]
    for prefix, number, name, slug, answers, decision in CITIZENS:
        token = citizen_session(admin, prefix, number, name)
        if token is None:
            print(f"{prefix}-{number}: ya existía, sin cambios")
            continue
        if slug:
            application = apply(token, slug, answers)
            if decision:
                call(f"/api/admin/applications/{application}/decision", decision, admin)
        print(f"{prefix}-{number} ({name}): listo")
    print(f"Clave de estas cuentas ciudadanas: {CITIZEN_PASSWORD}")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as error:
        raise SystemExit(f"No se pudo completar ({error}). ¿Está el sistema en {BASE_URL}?")
