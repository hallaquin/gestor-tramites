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

    @validates("keywords")
    def normalize_keywords(self, key: str, value: str) -> str:
        return normalize(value)
