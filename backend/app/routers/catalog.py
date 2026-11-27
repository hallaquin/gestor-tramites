from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..citizen_auth import optional_citizen
from ..interop_client import fetch_records
from ..models import Citizen, Institution, Procedure
from ..rules import RuleError, applicable_requirements, check_answers
from ..schemas import CaseIn
from ..text import normalize

router = APIRouter(prefix="/api", tags=["Catálogo"])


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
def list_procedures(q: str = Query("", max_length=80), db: Session = Depends(get_db)):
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
    v = p.current
    return {
        "slug": p.slug,
        "name": p.name,
        "summary": p.summary,
        "institution": {"acronym": p.institution.acronym, "name": p.institution.name},
        "version": v.number,
        "response_time": v.response_time,
        "cost": v.cost,
        "validity": v.validity,
        "channel": v.channel,
        "questions": v.questions,
        "offices": [{"name": o.name, "address": o.address, "hours": o.hours}
                    for o in p.institution.offices],
    }


@router.post("/procedures/{slug}/requirements")
def requirements_for_case(slug: str, data: CaseIn, db: Session = Depends(get_db),
                          citizen: Citizen | None = Depends(optional_citizen)):
    """Applicable requirements, split into already verified by the State and still to bring."""
    version = get_procedure(db, slug).current
    try:
        check_answers(version.questions, data.answers)
    except RuleError as e:
        raise HTTPException(422, str(e)) from e

    # Only the signed-in citizen's own document is ever checked with other entities.
    records = fetch_records(citizen.document_id) if citizen else None
    verified, pending, in_person = [], [], []
    for position, r in enumerate(applicable_requirements(version.requirements, data.answers)):
        item = {"id": position, "name": r["name"], "description": r["description"]}
        record = (records or {}).get(r["document_code"] or "")
        if record and record["status"] == "VIGENTE":
            verified.append({**item, "verified_by": record["entity"]})
        elif r["accepts_upload"]:
            pending.append(item)
        else:
            in_person.append(item)
    return {
        "verified": verified,
        "pending": pending,
        "in_person": in_person,
        "interop_failed": citizen is not None and records is None,
    }
