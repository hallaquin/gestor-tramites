from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Institution

router = APIRouter(prefix="/api", tags=["Catálogo"])


@router.get("/procedures")
def list_procedures(db: Session = Depends(get_db)):
    """Procedures grouped by institution."""
    institutions = db.scalars(select(Institution).order_by(Institution.acronym))
    return [
        {
            "acronym": i.acronym,
            "name": i.name,
            "procedures": [
                {"slug": p.slug, "name": p.name, "category": p.category}
                for p in sorted(i.procedures, key=lambda p: p.name)
            ],
        }
        for i in institutions
        if i.procedures
    ]
