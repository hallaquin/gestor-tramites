from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Institution, Procedure
from ..text import normalize

router = APIRouter(prefix="/api", tags=["Catálogo"])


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
    p = db.scalar(select(Procedure).where(Procedure.slug == slug))
    if not p:
        raise HTTPException(404, "Trámite no encontrado")
    return {
        "slug": p.slug,
        "name": p.name,
        "summary": p.summary,
        "institution": {"acronym": p.institution.acronym, "name": p.institution.name},
        "response_time": p.response_time,
        "cost": p.cost,
        "validity": p.validity,
        "channel": p.channel,
        "offices": [{"name": o.name, "address": o.address, "hours": o.hours}
                    for o in p.institution.offices],
    }
