from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import audit, current_user, require_institution
from ..content import Plain, Strict, VersionContent, Words
from ..database import get_db
from ..models import AuditLog, Institution, Procedure, User
from ..publish import has_changes, publish_version
from ..text import normalize

router = APIRouter(prefix="/api/admin", tags=["Gestión institucional"])


class ProcedureIn(Strict):
    institution_id: int
    name: Annotated[str, Words] = Field(min_length=3, max_length=200)
    category: Annotated[str, Words] = Field(min_length=3, max_length=50)
    summary: Annotated[str, Plain] = Field(default="", max_length=1000)
    keywords: Annotated[str, Plain] = Field(default="", max_length=255)
    content: VersionContent


def row(p: Procedure) -> dict:
    v = p.current
    return {"id": p.id, "name": p.name, "institution": p.institution.acronym, "version": v.number,
            "updated_at": v.published_at, "updated_by": v.published_by}


def owned(db: Session, procedure_id: int, user: User) -> Procedure:
    procedure = db.get(Procedure, procedure_id)
    if not procedure:
        raise HTTPException(404, "Trámite no encontrado")
    require_institution(user, procedure.institution_id)
    return procedure


@router.get("/institutions")
def institutions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Institution).order_by(Institution.acronym)
    if user.institution_id is not None:
        query = query.where(Institution.id == user.institution_id)
    return [{"id": i.id, "acronym": i.acronym} for i in db.scalars(query)]


@router.get("/procedures")
def list_procedures(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Procedure).order_by(Procedure.name)
    if user.institution_id is not None:
        query = query.where(Procedure.institution_id == user.institution_id)
    return [row(p) for p in db.scalars(query)]


@router.get("/procedures/{procedure_id}")
def get_procedure(procedure_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Current content, ready to be edited, plus the version history."""
    p = owned(db, procedure_id, user)
    content = {key: getattr(p.current, key) for key in VersionContent.model_fields}
    return {
        **row(p),
        "content": content,
        "history": [{"number": v.number, "published_at": v.published_at,
                     "published_by": v.published_by, "change_note": v.change_note}
                    for v in reversed(p.versions)],
    }


@router.post("/procedures/{procedure_id}/versions", status_code=201)
def new_version(procedure_id: int, content: VersionContent, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    """Content is validated first; if it fails nothing is stored."""
    p = owned(db, procedure_id, user)
    if not has_changes(p, content):
        raise HTTPException(409, "No hay cambios respecto a la versión actual")
    version = publish_version(db, p, content, user.username)
    audit(db, user.username, "NEW_VERSION", f"{p.name} v{version.number}: {content.change_note}")
    db.commit()
    return row(p)


@router.post("/procedures", status_code=201)
def create_procedure(data: ProcedureIn, user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    require_institution(user, data.institution_id)
    if not db.get(Institution, data.institution_id):
        raise HTTPException(404, "Institución no encontrada")
    if db.scalar(select(Procedure).where(Procedure.institution_id == data.institution_id,
                                         Procedure.name == data.name)):
        raise HTTPException(409, "Ya existe un trámite con ese nombre")
    base = normalize(data.name).replace(" ", "-")[:90] or "tramite"
    slug, n = base, 2
    while db.scalar(select(Procedure).where(Procedure.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    p = Procedure(institution_id=data.institution_id, slug=slug, name=data.name,
                  category=data.category.lower(), summary=data.summary, keywords=data.keywords)
    db.add(p)
    publish_version(db, p, data.content, user.username)
    audit(db, user.username, "CREATE_PROCEDURE", p.name)
    db.commit()
    return row(p)


@router.get("/audit")
def audit_log(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(AuditLog).order_by(AuditLog.id.desc()).limit(30)
    if user.institution_id is not None:
        query = query.where(AuditLog.username == user.username)
    return [{"username": a.username, "detail": a.detail, "created_at": a.created_at}
            for a in db.scalars(query)]
