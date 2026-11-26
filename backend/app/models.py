from sqlalchemy import ForeignKey, String, Text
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
