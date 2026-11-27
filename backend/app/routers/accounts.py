"""Citizen accounts, managed by SAIME officials (or the general administrator)."""
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..auth import audit, current_user
from ..database import get_db
from ..models import Citizen, CitizenSession, User
from ..schemas import Document
from ..security import hash_password
from ..text import person_name

router = APIRouter(prefix="/api/admin/citizens", tags=["Cuentas de ciudadanos"])

# No 0/O or 1/I: the temporary password is read aloud or copied by hand.
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class CitizenIn(Document):
    name: str = Field(max_length=100)

    @field_validator("name")
    @classmethod
    def valid_name(cls, v: str) -> str:
        return person_name(v)


def temporary_password() -> str:
    code = "".join(secrets.choice(ALPHABET) for _ in range(8))
    return f"{code[:4]}-{code[4:]}"


def can_manage_accounts(user: User) -> bool:
    return user.institution is None or user.institution.acronym == "SAIME"


def account_manager(user: User = Depends(current_user)) -> User:
    if not can_manage_accounts(user):
        raise HTTPException(403, "Solo SAIME puede gestionar cuentas de ciudadanos")
    return user


@router.post("", status_code=201)
def create_account(data: CitizenIn, user: User = Depends(account_manager), db: Session = Depends(get_db)):
    """The temporary password is returned only once."""
    if db.scalar(select(Citizen).where(Citizen.document_id == data.document_id)):
        raise HTTPException(409, "Ya existe una cuenta para este documento")
    password = temporary_password()
    db.add(Citizen(document_id=data.document_id, name=data.name,
                   password_hash=hash_password(password), created_by=user.username))
    audit(db, user.username, "CREATE_CITIZEN", f"Cuenta creada para {data.document_id}")
    db.commit()
    return {"document_id": data.document_id, "temporary_password": password}


@router.post("/reset")
def reset_password(data: Document, user: User = Depends(account_manager), db: Session = Depends(get_db)):
    citizen = db.scalar(select(Citizen).where(Citizen.document_id == data.document_id))
    if not citizen:
        raise HTTPException(404, "No existe una cuenta para este documento")
    password = temporary_password()
    citizen.password_hash = hash_password(password)
    citizen.must_change_password = True
    db.execute(delete(CitizenSession).where(CitizenSession.citizen_id == citizen.id))
    audit(db, user.username, "RESET_CITIZEN", f"Clave restablecida para {data.document_id}")
    db.commit()
    return {"document_id": data.document_id, "temporary_password": password}
