import uuid
from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .database import Base
from .text import normalize


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    acronym: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(200))

    procedures: Mapped[list["Procedure"]] = relationship(back_populates="institution")
    offices: Mapped[list["Office"]] = relationship()


class Office(Base):
    __tablename__ = "offices"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(String(255))
    hours: Mapped[str] = mapped_column(String(100))


class Procedure(Base):
    __tablename__ = "procedures"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(50))
    summary: Mapped[str] = mapped_column(Text, default="")
    keywords: Mapped[str] = mapped_column(String(255), default="")

    institution: Mapped[Institution] = relationship(back_populates="procedures")
    versions: Mapped[list["ProcedureVersion"]] = relationship(
        order_by="ProcedureVersion.number", back_populates="procedure")

    @property
    def current(self) -> "ProcedureVersion":
        return self.versions[-1]

    @validates("keywords")
    def normalize_keywords(self, key: str, value: str) -> str:
        return normalize(value)


class ProcedureVersion(Base):
    """Immutable snapshot. Editing a procedure adds a new row; old ones are kept."""

    __tablename__ = "procedure_versions"
    __table_args__ = (UniqueConstraint("procedure_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    procedure_id: Mapped[int] = mapped_column(ForeignKey("procedures.id"))
    number: Mapped[int]
    response_time: Mapped[str] = mapped_column(String(100))
    cost: Mapped[str] = mapped_column(String(100))
    validity: Mapped[str] = mapped_column(String(100))
    channel: Mapped[str] = mapped_column(String(100))
    # Both validated by content.VersionContent before being stored.
    questions: Mapped[list] = mapped_column(JSON)
    requirements: Mapped[list] = mapped_column(JSON)
    change_note: Mapped[str] = mapped_column(String(255))
    published_by: Mapped[str] = mapped_column(String(50))
    published_at: Mapped[datetime] = mapped_column(default=datetime.now)

    procedure: Mapped[Procedure] = relationship(back_populates="versions")


class Checklist(Base):
    __tablename__ = "checklists"

    # Used as the citizen's private link, so it must not be guessable.
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_id: Mapped[int] = mapped_column(ForeignKey("procedure_versions.id"))
    document_id: Mapped[str] = mapped_column(String(20))
    answers: Mapped[dict] = mapped_column(JSON)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("citizens.id"))
    # DRAFT -> SUBMITTED -> APPROVED | REJECTED (a rejected one can be fixed and sent again)
    status: Mapped[str] = mapped_column(String(10), default="DRAFT")
    reason: Mapped[str] = mapped_column(String(300), default="")
    submitted_at: Mapped[datetime | None]
    reviewed_by: Mapped[str | None] = mapped_column(String(50))
    reviewed_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    # Receipt, filled when the citizen generates it
    code: Mapped[str | None] = mapped_column(String(20), unique=True)
    signature: Mapped[str | None] = mapped_column(String(64))
    issued_at: Mapped[datetime | None]

    version: Mapped[ProcedureVersion] = relationship()
    citizen: Mapped["Citizen"] = relationship()
    items: Mapped[list["ChecklistItem"]] = relationship(order_by="ChecklistItem.id")


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    checklist_id: Mapped[str] = mapped_column(ForeignKey("checklists.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(400), default="")
    accepts_upload: Mapped[bool] = mapped_column(default=True)
    verified_by: Mapped[str | None] = mapped_column(String(150))
    file_name: Mapped[str | None] = mapped_column(String(150))
    file_path: Mapped[str | None] = mapped_column(String(100))
    file_sha256: Mapped[str | None] = mapped_column(String(64))

    @property
    def done(self) -> bool:
        """Done only when the State already has it or its file was uploaded."""
        return bool(self.verified_by or self.file_path)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    # None = administrator of every institution
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institutions.id"))

    institution: Mapped[Institution | None] = relationship()


class UserSession(Base):
    __tablename__ = "user_sessions"

    # Only the hash of the token is stored.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime]

    user: Mapped[User] = relationship()


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
    action: Mapped[str] = mapped_column(String(50))
    detail: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)


class Citizen(Base):
    """Account created in person by SAIME after checking the physical ID."""

    __tablename__ = "citizens"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(default=True)
    created_by: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)


class CitizenSession(Base):
    __tablename__ = "citizen_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("citizens.id"))
    expires_at: Mapped[datetime]

    citizen: Mapped[Citizen] = relationship()
