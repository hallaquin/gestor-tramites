import hmac
import json
import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..citizen_auth import current_citizen
from ..database import get_db
from ..interop_client import fetch_records
from ..models import Checklist, ChecklistItem, Citizen
from ..receipt import PUBLIC_URL, qr_png, receipt_pdf
from ..rules import RuleError, applicable_requirements, check_answers
from ..schemas import CaseIn
from ..security import sign
from ..uploads import delete_upload, save_upload
from .catalog import get_procedure

router = APIRouter(prefix="/api", tags=["Lista de requisitos"])


def get_checklist(db: Session, checklist_id: str, citizen: Citizen) -> Checklist:
    checklist = db.get(Checklist, checklist_id)
    # Same answer for someone else's list, so its existence is not revealed.
    if not checklist or checklist.citizen_id != citizen.id:
        raise HTTPException(404, "Lista no encontrada")
    return checklist


def require_editable(checklist: Checklist) -> None:
    if checklist.status in ("SUBMITTED", "APPROVED"):
        raise HTTPException(409, "La solicitud ya fue consignada; no se pueden cambiar sus archivos")


def signature_for(checklist: Checklist) -> str:
    """Covers everything the receipt asserts; any later change in the database breaks it."""
    payload = {
        "code": checklist.code,
        "procedure": checklist.version.procedure.slug,
        "version": checklist.version.number,
        "document": checklist.document_id,
        "answers": checklist.answers,
        "issued_at": checklist.issued_at.isoformat(timespec="seconds"),
        "items": [[i.name, i.accepts_upload, i.verified_by, i.file_sha256] for i in checklist.items],
    }
    return sign(json.dumps(payload, sort_keys=True, ensure_ascii=False))


def verification_path(checklist: Checklist) -> str:
    return f"/verificar/{checklist.code}?s={checklist.signature[:16]}"


def void_receipt(checklist: Checklist) -> None:
    """Changing the files voids the receipt; it must be generated again."""
    checklist.code = checklist.signature = checklist.issued_at = None


def mask(document_id: str) -> str:
    prefix, _, rest = document_id.partition("-")
    return f"{prefix}-{'*' * max(len(rest) - 3, 0)}{rest[-3:]}"


def view(checklist: Checklist) -> dict:
    procedure = checklist.version.procedure
    return {
        "id": checklist.id,
        "procedure": {"slug": procedure.slug, "name": procedure.name},
        "version": checklist.version.number,
        "outdated": procedure.current.number != checklist.version.number,
        "document_id": checklist.document_id,
        "status": checklist.status,
        "reason": checklist.reason,
        "submitted_at": checklist.submitted_at,
        "code": checklist.code,
        "verification_path": verification_path(checklist) if checklist.code else None,
        "items": [
            {
                "id": i.id,
                "name": i.name,
                "description": i.description,
                "accepts_upload": i.accepts_upload,
                "verified_by": i.verified_by,
                "file_name": i.file_name,
                "done": i.done,
            }
            for i in checklist.items
        ],
    }


@router.post("/procedures/{slug}/checklists", status_code=201)
def create_checklist(slug: str, data: CaseIn, db: Session = Depends(get_db),
                     citizen: Citizen = Depends(current_citizen)):
    version = get_procedure(db, slug).current
    try:
        check_answers(version.questions, data.answers)
    except RuleError as e:
        raise HTTPException(422, str(e)) from e

    records = fetch_records(citizen.document_id) or {}
    checklist = Checklist(version=version, document_id=citizen.document_id, citizen=citizen,
                          answers=data.answers)
    for r in applicable_requirements(version.requirements, data.answers):
        record = records.get(r["document_code"] or "")
        valid = record and record["status"] == "VIGENTE"
        checklist.items.append(ChecklistItem(
            name=r["name"], description=r["description"], accepts_upload=r["accepts_upload"],
            verified_by=record["entity"] if valid else None))
    db.add(checklist)
    db.commit()
    return view(checklist)


@router.get("/checklists/{checklist_id}")
def read_checklist(checklist_id: str, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    return view(get_checklist(db, checklist_id, citizen))


def get_uploadable_item(checklist: Checklist, item_id: int) -> ChecklistItem:
    item = next((i for i in checklist.items if i.id == item_id), None)
    if not item:
        raise HTTPException(404, "Requisito no encontrado")
    if item.verified_by:
        raise HTTPException(409, "Este documento ya está consignado")
    if not item.accepts_upload:
        raise HTTPException(409, "Este requisito se presenta en taquilla")
    return item


@router.post("/checklists/{checklist_id}/items/{item_id}/file")
def upload_file(checklist_id: str, item_id: int, file: UploadFile, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    checklist = get_checklist(db, checklist_id, citizen)
    require_editable(checklist)
    item = get_uploadable_item(checklist, item_id)
    previous = item.file_path
    item.file_name, item.file_path, item.file_sha256 = save_upload(file)
    void_receipt(checklist)
    db.commit()
    delete_upload(previous)
    return view(checklist)


@router.delete("/checklists/{checklist_id}/items/{item_id}/file")
def remove_file(checklist_id: str, item_id: int, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    checklist = get_checklist(db, checklist_id, citizen)
    require_editable(checklist)
    item = get_uploadable_item(checklist, item_id)
    previous = item.file_path
    item.file_name = item.file_path = item.file_sha256 = None
    void_receipt(checklist)
    db.commit()
    delete_upload(previous)
    return view(checklist)


@router.post("/checklists/{checklist_id}/receipt")
def issue_receipt(checklist_id: str, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    checklist = get_checklist(db, checklist_id, citizen)
    if not checklist.code:
        checklist.code = f"PV-{secrets.token_hex(5).upper()}"
        checklist.issued_at = datetime.now().replace(microsecond=0)
        checklist.signature = signature_for(checklist)
        db.commit()
    return view(checklist)


@router.get("/verify/{code}")
def verify(code: str, s: str = "", db: Session = Depends(get_db)):
    """Used by the QR at the counter: checks the signature without exposing personal data."""
    checklist = db.scalar(select(Checklist).where(Checklist.code == code))
    if not checklist:
        return {"valid": False, "reason": "No existe un comprobante vigente con ese código"}
    expected = signature_for(checklist)
    if not hmac.compare_digest(expected, checklist.signature) or not (
        len(s) >= 16 and hmac.compare_digest(expected[: len(s)].encode(), s.encode())
    ):
        return {"valid": False, "reason": "La firma no coincide: el comprobante fue alterado"}
    uploadable = [i for i in checklist.items if i.verified_by or i.accepts_upload]
    return {
        "valid": True,
        "code": code,
        "procedure": checklist.version.procedure.name,
        "institution": checklist.version.procedure.institution.acronym,
        "version": checklist.version.number,
        "outdated": checklist.version.procedure.current.number != checklist.version.number,
        "document": mask(checklist.document_id),
        "issued_at": checklist.issued_at,
        "done": sum(i.done for i in uploadable),
        "total": len(uploadable),
    }


def issued_checklist(db: Session, checklist_id: str, citizen: Citizen) -> Checklist:
    checklist = get_checklist(db, checklist_id, citizen)
    if not checklist.code:
        raise HTTPException(409, "Primero genere el comprobante")
    return checklist


@router.get("/checklists/{checklist_id}/qr.png")
def receipt_qr(checklist_id: str, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    checklist = issued_checklist(db, checklist_id, citizen)
    return Response(qr_png(PUBLIC_URL + verification_path(checklist)), media_type="image/png")


@router.get("/checklists/{checklist_id}/receipt.pdf")
def download_receipt(checklist_id: str, db: Session = Depends(get_db),
                   citizen: Citizen = Depends(current_citizen)):
    checklist = issued_checklist(db, checklist_id, citizen)
    return Response(
        receipt_pdf(checklist, PUBLIC_URL + verification_path(checklist)),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{checklist.code}.pdf"'},
    )



@router.get("/citizen/checklists", tags=["Ciudadano"])
def my_checklists(db: Session = Depends(get_db), citizen: Citizen = Depends(current_citizen)):
    lists = db.scalars(select(Checklist).where(Checklist.citizen_id == citizen.id)
                       .order_by(Checklist.created_at.desc()))
    return [
        {"id": c.id, "procedure": c.version.procedure.name, "status": c.status, "reason": c.reason,
         "done": sum(i.done for i in c.items), "total": sum(i.done or i.accepts_upload for i in c.items)}
        for c in lists
    ]


@router.post("/checklists/{checklist_id}/submit")
def submit(checklist_id: str, db: Session = Depends(get_db), citizen: Citizen = Depends(current_citizen)):
    """Sends the application to the institution. Missing documents are allowed."""
    checklist = get_checklist(db, checklist_id, citizen)
    require_editable(checklist)
    procedure = checklist.version.procedure
    if procedure.current.number != checklist.version.number:
        raise HTTPException(409, "Los requisitos cambiaron. Genere una lista nueva")
    pending = db.scalars(select(Checklist).where(Checklist.citizen_id == citizen.id,
                                                 Checklist.status == "SUBMITTED"))
    if any(c.version.procedure_id == procedure.id for c in pending):
        raise HTTPException(409, "Ya tiene una solicitud en revisión para este trámite")
    checklist.status = "SUBMITTED"
    checklist.reason = ""
    checklist.submitted_at = datetime.now().replace(microsecond=0)
    db.commit()
    return view(checklist)
