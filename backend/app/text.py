import re
import unicodedata


def normalize(text: str) -> str:
    """Lowercase letters only: no accents, numbers or punctuation. "Cédula 2" -> "cedula"."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z]+", " ", plain).split())


def clean_text(value: str, min_letters: int = 0) -> str:
    """Free text typed by a person: no markup or control characters, and not just symbols."""
    value = " ".join(unicodedata.normalize("NFC", value).split())
    if any(c in "<>{}" or not c.isprintable() for c in value):
        raise ValueError("No use los signos < > { }")
    if min_letters and sum(c.isalpha() for c in value) < min_letters:
        raise ValueError(f"Escriba con palabras: '{value[:30]}' no se entiende")
    return value


def person_name(value: str) -> str:
    value = clean_text(value)
    if len(value) > 60 or sum(c.isalpha() for c in value) < 2 or not all(c.isalpha() or c in " '’.-" for c in value):
        raise ValueError("Escriba el nombre solo con letras")
    return value
