import uuid
from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text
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
    response_time: Mapped[str] = mapped_column(String(100))
    cost: Mapped[str] = mapped_column(String(100))
    validity: Mapped[str] = mapped_column(String(100))
    channel: Mapped[str] = mapped_column(String(100))

    institution: Mapped[Institution] = relationship(back_populates="procedures")
    questions: Mapped[list["Question"]] = relationship(order_by="Question.position")
    requirements: Mapped[list["Requirement"]] = relationship(order_by="Requirement.position")

    @validates("keywords")
    def normalize_keywords(self, key: str, value: str) -> str:
        return normalize(value)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    procedure_id: Mapped[int] = mapped_column(ForeignKey("procedures.id"))
    key: Mapped[str] = mapped_column(String(40))
    text: Mapped[str] = mapped_column(String(255))
    position: Mapped[int]

    options: Mapped[list["QuestionOption"]] = relationship(order_by="QuestionOption.id")


class QuestionOption(Base):
    __tablename__ = "question_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    value: Mapped[str] = mapped_column(String(40))
    label: Mapped[str] = mapped_column(String(150))


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(primary_key=True)
    procedure_id: Mapped[int] = mapped_column(ForeignKey("procedures.id"))
    position: Mapped[int]
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(400), default="")
    # When set, interoperability can verify it so the citizen need not bring it.
    document_code: Mapped[str | None] = mapped_column(String(40))
    # False for things shown at the counter that cannot be uploaded.
    accepts_upload: Mapped[bool] = mapped_column(default=True)

    conditions: Mapped[list["RequirementCondition"]] = relationship()


class RequirementCondition(Base):
    """Rule row: the requirement depends on this answer to this question."""

    __tablename__ = "requirement_conditions"

    id: Mapped[int] = mapped_column(primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    option_value: Mapped[str] = mapped_column(String(40))

    question: Mapped[Question] = relationship()


class Checklist(Base):
    __tablename__ = "checklists"

    # Used as the citizen's private link, so it must not be guessable.
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    procedure_id: Mapped[int] = mapped_column(ForeignKey("procedures.id"))
    document_id: Mapped[str] = mapped_column(String(20))
    answers: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    # Receipt, filled when the citizen generates it
    code: Mapped[str | None] = mapped_column(String(20), unique=True)
    signature: Mapped[str | None] = mapped_column(String(64))
    issued_at: Mapped[datetime | None]

    procedure: Mapped[Procedure] = relationship()
    items: Mapped[list["ChecklistItem"]] = relationship(order_by="ChecklistItem.id")


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    checklist_id: Mapped[str] = mapped_column(ForeignKey("checklists.id"))
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"))
    verified_by: Mapped[str | None] = mapped_column(String(150))
    file_name: Mapped[str | None] = mapped_column(String(150))
    file_path: Mapped[str | None] = mapped_column(String(100))
    file_sha256: Mapped[str | None] = mapped_column(String(64))

    requirement: Mapped[Requirement] = relationship()

    @property
    def done(self) -> bool:
        """Done only when the State already has it or its file was uploaded."""
        return bool(self.verified_by or self.file_path)
