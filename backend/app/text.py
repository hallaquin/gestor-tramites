import re
import unicodedata


def normalize(text: str) -> str:
    """Lowercase letters only: no accents, numbers or punctuation. "Cédula 2" -> "cedula"."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z]+", " ", plain).split())
