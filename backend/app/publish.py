from sqlalchemy.orm import Session

from .content import VersionContent
from .models import Procedure, ProcedureVersion


def publish_version(db: Session, procedure: Procedure, content: VersionContent,
                    author: str) -> ProcedureVersion:
    """Adds the next version. Content is already validated."""
    number = procedure.versions[-1].number + 1 if procedure.versions else 1
    version = ProcedureVersion(number=number, published_by=author, **content.model_dump())
    procedure.versions.append(version)
    db.flush()
    return version
