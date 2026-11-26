from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..interop_client import fetch_records
from ..models import Checklist, ChecklistItem
from ..rules import RuleError, applicable_requirements, check_answers
from ..schemas import ChecklistIn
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
