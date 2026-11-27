from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .auth import DUMMY_HASH, SESSION_HOURS, bearer_token
from .database import get_db
from .models import Citizen, CitizenSession
from .rate_limit import check_login_allowed, failed_login_limiter
from .schemas import Document
from .security import hash_password, new_token, token_hash, verify_password

router = APIRouter(prefix="/api/citizen", tags=["Ciudadano"])


class CitizenLogin(Document):
    password: str = Field(max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def not_trivial(cls, v: str) -> str:
        if len(v.strip()) < 8 or len(set(v)) < 4:
            raise ValueError("Esa clave es muy fácil. Mezcle letras y números")
        return v


def citizen_view(citizen: Citizen) -> dict:
    return {"name": citizen.name, "document_id": citizen.document_id,
            "must_change_password": citizen.must_change_password}


def session_citizen(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> Citizen:
    """Signed in, possibly still with the temporary password."""
    session = db.get(CitizenSession, token_hash(token))
    if not session or session.expires_at < datetime.now():
        raise HTTPException(401, "Sesión vencida o inválida")
    return session.citizen


def current_citizen(citizen: Citizen = Depends(session_citizen)) -> Citizen:
    if citizen.must_change_password:
        raise HTTPException(403, "Primero cree su propia clave")
    return citizen


def optional_citizen(authorization: str | None = Header(default=None),
                     db: Session = Depends(get_db)) -> Citizen | None:
    if not authorization:
        return None
    return current_citizen(session_citizen(bearer_token(authorization), db))


@router.post("/login")
def login(data: CitizenLogin, request: Request, db: Session = Depends(get_db)):
    ip_key = check_login_allowed(request, "citizen")
    document_key = f"citizen:{data.document_id}"
    if failed_login_limiter.retry_after(document_key):
        raise HTTPException(429, "Demasiados intentos para este documento. Intente más tarde.")
    citizen = db.scalar(select(Citizen).where(Citizen.document_id == data.document_id))
    valid = verify_password(data.password, citizen.password_hash if citizen else DUMMY_HASH)
    if not citizen or not valid:
        failed_login_limiter.add(ip_key)
        failed_login_limiter.add(document_key)
        raise HTTPException(401, "Documento o clave incorrectos")
    failed_login_limiter.reset(ip_key)
    failed_login_limiter.reset(document_key)
    db.execute(delete(CitizenSession).where(CitizenSession.expires_at < datetime.now()))
    token = new_token()
    db.add(CitizenSession(token_hash=token_hash(token), citizen_id=citizen.id,
                          expires_at=datetime.now() + timedelta(hours=SESSION_HOURS)))
    db.commit()
    return {"token": token, "citizen": citizen_view(citizen)}


@router.post("/password")
def change_password(data: PasswordChange, citizen: Citizen = Depends(session_citizen),
                    token: str = Depends(bearer_token), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, citizen.password_hash):
        raise HTTPException(400, "La clave actual no es correcta")
    if data.new_password == data.current_password:
        raise HTTPException(400, "La clave nueva debe ser distinta")
    citizen.password_hash = hash_password(data.new_password)
    citizen.must_change_password = False
    # Close every other session of this account.
    db.execute(delete(CitizenSession).where(CitizenSession.citizen_id == citizen.id,
                                            CitizenSession.token_hash != token_hash(token)))
    db.commit()
    return citizen_view(citizen)


@router.post("/logout", status_code=204)
def logout(token: str = Depends(bearer_token), db: Session = Depends(get_db)):
    db.execute(delete(CitizenSession).where(CitizenSession.token_hash == token_hash(token)))
    db.commit()
    return Response(status_code=204)
