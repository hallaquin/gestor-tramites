from sqlalchemy.orm import Session

from .content import VersionContent
from .models import Procedure, ProcedureVersion


def comparable(content: VersionContent) -> dict:
    """What actually counts as a change: not the note, nor the order options were ticked in."""
    data = content.model_dump(exclude={"change_note"})
    for requirement in data["requirements"]:
        requirement["conditions"] = {k: sorted(set(v)) for k, v in requirement["conditions"].items()}
    return data


def has_changes(procedure: Procedure, content: VersionContent) -> bool:
    current = VersionContent(**{key: getattr(procedure.current, key) for key in VersionContent.model_fields})
    return comparable(content) != comparable(current)


def publish_version(db: Session, procedure: Procedure, content: VersionContent,
                    author: str) -> ProcedureVersion:
    """Adds the next version. Content is already validated."""
    number = procedure.versions[-1].number + 1 if procedure.versions else 1
    version = ProcedureVersion(number=number, published_by=author, **content.model_dump())
    procedure.versions.append(version)
    db.flush()
    return version
