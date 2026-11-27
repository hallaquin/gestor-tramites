import os
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .database import get_db
from .models import AuditLog, User, UserSession
from .rate_limit import check_login_allowed, failed_login_limiter
from .security import hash_password, new_token, token_hash, verify_password

SESSION_HOURS = float(os.getenv("SESSION_HOURS", "8"))
# Verified when the user does not exist, so timing does not reveal valid usernames.
DUMMY_HASH = hash_password("not-a-real-password")

router = APIRouter(prefix="/api/admin", tags=["Acceso institucional"])


class LoginIn(BaseModel):
    username: str = Field(max_length=50)
    password: str = Field(max_length=128)


def audit(db: Session, username: str, action: str, detail: str) -> None:
    db.add(AuditLog(username=username, action=action, detail=detail[:255]))


def bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Inicie sesión para continuar")
    return authorization[7:].strip()


def current_user(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> User:
    session = db.get(UserSession, token_hash(token))
    if not session or session.expires_at < datetime.now():
        raise HTTPException(401, "Sesión vencida o inválida")
    return session.user


def require_institution(user: User, institution_id: int) -> None:
    """Officials may only touch their own institution; the administrator, any."""
    if user.institution_id is not None and user.institution_id != institution_id:
        raise HTTPException(403, "No tiene permiso sobre otra institución")


def user_view(user: User) -> dict:
    return {"manages_citizens": user.institution is None or user.institution.acronym == "SAIME",
            "username": user.username, "full_name": user.full_name,
            "institution_id": user.institution_id,
            "institution": user.institution.acronym if user.institution else None}


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    key = check_login_allowed(request, "official")
    user = db.scalar(select(User).where(User.username == data.username.strip().lower()))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        failed_login_limiter.add(key)
        raise HTTPException(401, "Usuario o clave incorrectos")
    failed_login_limiter.reset(key)
    db.execute(delete(UserSession).where(UserSession.expires_at < datetime.now()))
    token = new_token()
    db.add(UserSession(token_hash=token_hash(token), user_id=user.id,
                       expires_at=datetime.now() + timedelta(hours=SESSION_HOURS)))
    audit(db, user.username, "LOGIN", "Inicio de sesión")
    db.commit()
    return {"token": token, "user": user_view(user)}


@router.post("/logout", status_code=204)
def logout(token: str = Depends(bearer_token), db: Session = Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_hash == token_hash(token)))
    db.commit()
    return Response(status_code=204)
