from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Institution, Procedure
from ..rules import RuleError, applicable_requirements, check_answers
from ..text import normalize

router = APIRouter(prefix="/api", tags=["Catálogo"])


class AnswersIn(BaseModel):
    answers: dict[str, str] = Field(max_length=10)


def get_procedure(db: Session, slug: str) -> Procedure:
    procedure = db.scalar(select(Procedure).where(Procedure.slug == slug))
    if not procedure:
        raise HTTPException(404, "Trámite no encontrado")
    return procedure


def matches(procedure: Procedure, words: list[str]) -> bool:
    """Every word must appear in the procedure or in its institution."""
    institution = procedure.institution
    haystack = normalize(" ".join([procedure.name, procedure.summary, procedure.keywords,
                                   institution.acronym, institution.name]))
    return all(word in haystack for word in words)


@router.get("/procedures")
def list_procedures(q: str = "", db: Session = Depends(get_db)):
    """Procedures grouped by institution, optionally filtered by keywords."""
    words = normalize(q).split()
    if q.strip() and not words:
        return []  # only numbers or symbols were typed: nothing to match

    groups = []
    for i in db.scalars(select(Institution).order_by(Institution.acronym)):
        found = [p for p in sorted(i.procedures, key=lambda p: p.name) if matches(p, words)]
        if found:
            groups.append({
                "acronym": i.acronym,
                "name": i.name,
                "procedures": [{"slug": p.slug, "name": p.name, "category": p.category} for p in found],
            })
    return groups


@router.get("/procedures/{slug}")
def procedure_detail(slug: str, db: Session = Depends(get_db)):
    """Standard data sheet of one procedure."""
    p = get_procedure(db, slug)
    return {
        "slug": p.slug,
        "name": p.name,
        "summary": p.summary,
        "institution": {"acronym": p.institution.acronym, "name": p.institution.name},
        "response_time": p.response_time,
        "cost": p.cost,
        "validity": p.validity,
        "channel": p.channel,
        "questions": [
            {"key": q.key, "text": q.text,
             "options": [{"value": o.value, "label": o.label} for o in q.options]}
            for q in p.questions
        ],
        "offices": [{"name": o.name, "address": o.address, "hours": o.hours}
                    for o in p.institution.offices],
    }


@router.post("/procedures/{slug}/requirements")
def requirements_for_case(slug: str, data: AnswersIn, db: Session = Depends(get_db)):
    """Only the requirements that apply to these answers."""
    procedure = get_procedure(db, slug)
    try:
        check_answers(procedure, data.answers)
    except RuleError as e:
        raise HTTPException(422, str(e)) from e
    return [{"id": r.id, "name": r.name, "description": r.description}
            for r in applicable_requirements(procedure, data.answers)]
