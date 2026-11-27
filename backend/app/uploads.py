"""Validated pre-upload of documents: size, extension and real file signature."""
import hashlib
import os
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
MAX_UPLOAD_MB = 5

SIGNATURES = {".pdf": b"%PDF-", ".png": b"\x89PNG\r\n\x1a\n",
              ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def save_upload(file: UploadFile) -> tuple[str, str, str]:
    """Returns (original name, stored name, sha256)."""
    name = Path(file.filename or "").name
    extension = Path(name).suffix.lower()
    original = Path(name).stem[:140] + extension  # shorten long names without losing the extension
    if extension not in SIGNATURES:
        raise HTTPException(415, "Formato no permitido. Suba un PDF, JPG o PNG")
    limit = MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"El archivo supera el máximo de {MAX_UPLOAD_MB} MB")
    if not data.startswith(SIGNATURES[extension]):
        raise HTTPException(415, "El contenido no corresponde al formato del archivo")
    # Random name: the client never controls the path on disk.
    stored = secrets.token_hex(16) + extension
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / stored).write_bytes(data)
    return original, stored, hashlib.sha256(data).hexdigest()


def delete_upload(stored: str | None) -> None:
    if stored:
        (UPLOAD_DIR / stored).unlink(missing_ok=True)
