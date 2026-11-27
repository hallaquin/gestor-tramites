"""Applications received by an institution."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import audit, current_user, require_institution
from ..database import get_db
from ..models import Checklist, User
from ..uploads import UPLOAD_DIR
from ..text import clean_text

router = APIRouter(prefix="/api/admin/applications", tags=["Solicitudes"])


class Decision(BaseModel):
    approve: bool
    reason: str = Field(default="", max_length=300)

    @field_validator("reason")
    @classmethod
    def readable(cls, v: str) -> str:
        return clean_text(v, min_letters=3) if v.strip() else ""


def get_application(db: Session, application_id: str, user: User) -> Checklist:
    application = db.get(Checklist, application_id)
    if not application or application.status == "DRAFT":
        raise HTTPException(404, "Solicitud no encontrada")
    require_institution(user, application.version.procedure.institution_id)
    return application


def summary(a: Checklist) -> dict:
    return {
        "id": a.id, "procedure": a.version.procedure.name,
        "institution": a.version.procedure.institution.acronym,
        "citizen": a.citizen.name, "document_id": a.document_id, "status": a.status,
        "reason": a.reason, "submitted_at": a.submitted_at, "reviewed_by": a.reviewed_by,
        "files": sum(bool(i.file_path) for i in a.items),
        "missing": sum(not i.done and i.accepts_upload for i in a.items),
    }


def detail(a: Checklist) -> dict:
    return {**summary(a), "items": [
        {"id": i.id, "name": i.name, "verified_by": i.verified_by, "file_name": i.file_name,
         "accepts_upload": i.accepts_upload}
        for i in a.items
    ]}


@router.get("")
def list_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    applications = db.scalars(select(Checklist).where(Checklist.status != "DRAFT")
                              .order_by(Checklist.submitted_at.desc()))
    return [summary(a) for a in applications
            if user.institution_id in (None, a.version.procedure.institution_id)]


@router.get("/{application_id}")
def read_application(application_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return detail(get_application(db, application_id, user))


@router.get("/{application_id}/items/{item_id}/file")
def download_file(application_id: str, item_id: int, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    """Every access to a citizen's document is logged."""
    application = get_application(db, application_id, user)
    item = next((i for i in application.items if i.id == item_id and i.file_path), None)
    if not item:
        raise HTTPException(404, "Archivo no encontrado")
    audit(db, user.username, "OPEN_FILE", f"Abrió '{item.name}' de {application.document_id}")
    db.commit()
    # Always downloaded, never rendered by the browser inside the application.
    return FileResponse(UPLOAD_DIR / item.file_path, filename=item.file_name,
                        media_type="application/octet-stream")


@router.post("/{application_id}/decision")
def decide(application_id: str, data: Decision, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    application = get_application(db, application_id, user)
    if application.status != "SUBMITTED":
        raise HTTPException(409, "Esta solicitud ya fue revisada")
    reason = data.reason.strip()
    if not data.approve and len(reason) < 3:
        raise HTTPException(422, "Indique el motivo del rechazo")
    application.status = "APPROVED" if data.approve else "REJECTED"
    application.reason = "" if data.approve else reason
    application.reviewed_by = user.username
    application.reviewed_at = datetime.now()
    verb = "Aprobó" if data.approve else "Rechazó"
    audit(db, user.username, application.status,
          f"{verb} {application.version.procedure.name} de {application.document_id}")
    db.commit()
    return detail(application)
