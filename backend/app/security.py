"""HMAC signature for receipts."""
import hashlib
import hmac
import os
import secrets
from pathlib import Path


def _secret_key() -> str:
    """Generated once and kept next to the database if SECRET_KEY is not provided."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = Path(os.getenv("SECRET_KEY_FILE", "./data/secret.key"))
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text().strip()


SECRET_KEY = _secret_key()


def sign(payload: str) -> str:
    return hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
