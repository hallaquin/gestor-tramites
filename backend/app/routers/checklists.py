from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..interop_client import fetch_records
from ..models import Checklist, ChecklistItem
from ..rules import RuleError, applicable_requirements, check_answers
from ..schemas import ChecklistIn
from ..uploads import delete_upload, save_upload
from .catalog import get_procedure

router = APIRouter(prefix="/api", tags=["Lista de requisitos"])


def get_checklist(db: Session, checklist_id: str) -> Checklist:
    checklist = db.get(Checklist, checklist_id)
    if not checklist:
        raise HTTPException(404, "Lista no encontrada")
    return checklist


def view(checklist: Checklist) -> dict:
    return {
        "id": checklist.id,
        "procedure": {"slug": checklist.procedure.slug, "name": checklist.procedure.name},
        "document_id": checklist.document_id,
        "items": [
            {
                "id": i.id,
                "name": i.requirement.name,
                "description": i.requirement.description,
                "accepts_upload": i.requirement.accepts_upload,
                "verified_by": i.verified_by,
                "file_name": i.file_name,
                "done": i.done,
            }
            for i in checklist.items
        ],
    }


@router.post("/procedures/{slug}/checklists", status_code=201)
def create_checklist(slug: str, data: ChecklistIn, db: Session = Depends(get_db)):
    procedure = get_procedure(db, slug)
    try:
        check_answers(procedure, data.answers)
    except RuleError as e:
        raise HTTPException(422, str(e)) from e

    records = fetch_records(data.document.document_id) or {}
    checklist = Checklist(procedure=procedure, document_id=data.document.document_id,
                          answers=data.answers)
    for requirement in applicable_requirements(procedure, data.answers):
        record = records.get(requirement.document_code or "")
        valid = record and record["status"] == "VIGENTE"
        checklist.items.append(ChecklistItem(
            requirement=requirement, verified_by=record["entity"] if valid else None))
    db.add(checklist)
    db.commit()
    return view(checklist)


@router.get("/checklists/{checklist_id}")
def read_checklist(checklist_id: str, db: Session = Depends(get_db)):
    return view(get_checklist(db, checklist_id))


def get_uploadable_item(checklist: Checklist, item_id: int) -> ChecklistItem:
    item = next((i for i in checklist.items if i.id == item_id), None)
    if not item:
        raise HTTPException(404, "Requisito no encontrado")
    if item.verified_by:
        raise HTTPException(409, "Este documento ya está consignado")
    if not item.requirement.accepts_upload:
        raise HTTPException(409, "Este requisito se presenta en taquilla")
    return item


@router.post("/checklists/{checklist_id}/items/{item_id}/file")
def upload_file(checklist_id: str, item_id: int, file: UploadFile, db: Session = Depends(get_db)):
    checklist = get_checklist(db, checklist_id)
    item = get_uploadable_item(checklist, item_id)
    previous = item.file_path
    item.file_name, item.file_path, item.file_sha256 = save_upload(file)
    db.commit()
    delete_upload(previous)
    return view(checklist)


@router.delete("/checklists/{checklist_id}/items/{item_id}/file")
def remove_file(checklist_id: str, item_id: int, db: Session = Depends(get_db)):
    checklist = get_checklist(db, checklist_id)
    item = get_uploadable_item(checklist, item_id)
    previous = item.file_path
    item.file_name = item.file_path = item.file_sha256 = None
    db.commit()
    delete_upload(previous)
    return view(checklist)

