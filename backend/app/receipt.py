"""Pre-validation receipt as QR code and PDF."""
import io
import os

import segno
from fpdf import FPDF

from .models import Checklist

# Base address encoded in the QR. Use the computer's IP to scan it with a phone.
PUBLIC_URL = os.getenv("PUBLIC_URL", "http://localhost:5174").rstrip("/")

DISCLAIMER = ("Prototipo de demostración. Requisitos e interoperabilidad de ejemplo; "
              "no sustituye ningún documento oficial.")


def qr_png(url: str) -> bytes:
    buffer = io.BytesIO()
    segno.make(url, error="m").save(buffer, kind="png", scale=6, border=2)
    return buffer.getvalue()


def receipt_pdf(checklist: Checklist, url: str) -> bytes:
    procedure = checklist.procedure
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def line(text: str, size: int = 10, style: str = "", width: float = 0):
        pdf.set_font("Helvetica", style, size)
        # Core PDF fonts only cover Latin-1, enough for Spanish.
        text = text.encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(width, size * 0.55, text, new_x="LMARGIN", new_y="NEXT")

    def section(title: str, rows: list[str]):
        if rows:
            pdf.ln(3)
            line(title, 12, "B")
            for row in rows:
                line(f"- {row}")

    pdf.image(io.BytesIO(qr_png(url)), x=160, y=10, w=42)
    line("Comprobante de pre-validación", 15, "B", 140)
    line(f"Código: {checklist.code}", 12, "B", 140)
    line(f"Trámite: {procedure.name} ({procedure.institution.acronym})", width=140)
    line(f"Solicitante: {checklist.document_id}", width=140)
    line(f"Emitido: {checklist.issued_at:%d/%m/%Y %H:%M}", width=140)
    pdf.set_y(max(pdf.get_y(), 55))

    items = checklist.items
    section("Ya consignado", [f"{i.requirement.name}: verificado por {i.verified_by}"
                              for i in items if i.verified_by])
    section("Documentos cargados (llevar originales)",
            [i.requirement.name for i in items if i.file_path])
    section("Pendiente", [i.requirement.name for i in items
                          if not i.done and i.requirement.accepts_upload])
    section("Presentar en taquilla", [i.requirement.name for i in items
                                      if not i.done and not i.requirement.accepts_upload])
    section("Ruta de atención", [
        f"Canal: {procedure.channel}. Costo: {procedure.cost}. Respuesta: {procedure.response_time}",
        *[f"{o.name}: {o.address}. {o.hours}" for o in procedure.institution.offices],
    ])

    pdf.ln(5)
    line(f"Firma de integridad: {checklist.signature}", 7)
    line(f"Verificar en: {url}", 7)
    line(DISCLAIMER, 7, "I")
    return bytes(pdf.output())
