import unittest

from pydantic import ValidationError

from app.content import Requirement
from app.schemas import Document
from app.text import clean_text, person_name


class Validation(unittest.TestCase):
    def test_documents(self):
        ok = Document(document_type="RIF", document_prefix="J", document_number="J-31234567-8")
        self.assertEqual(ok.document_id, "J-31234567-8")
        for number in ("abc12345", "12", "12345678x"):
            with self.subTest(number), self.assertRaises(ValidationError):
                Document(document_type="CEDULA", document_prefix="V", document_number=number)

    def test_names(self):
        self.assertEqual(person_name("  José   Núñez "), "José Núñez")
        for name in ("123", "%%%", "   "):
            with self.subTest(name), self.assertRaises(ValueError):
                person_name(name)

    def test_institution_texts(self):
        self.assertEqual(Requirement(name="Cédula vigente").name, "Cédula vigente")
        for name in ("!!!", "...", "<b>Cédula</b>"):
            with self.subTest(name), self.assertRaises(ValidationError):
                Requirement(name=name)
        with self.assertRaises(ValueError):
            clean_text("texto <script>")


if __name__ == "__main__":
    unittest.main()
