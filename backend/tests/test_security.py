import os
import unittest

os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas")  # do not touch the real key file

from app.rate_limit import check_login_allowed, failed_login_limiter  # noqa: E402
from app.security import hash_password, sign, verify_password  # noqa: E402


class FakeRequest:
    class client:
        host = "10.0.0.9"


class Security(unittest.TestCase):
    def test_signature_changes_if_data_changes(self):
        self.assertEqual(sign("V-12345678|pasaporte"), sign("V-12345678|pasaporte"))
        self.assertNotEqual(sign("V-12345678|pasaporte"), sign("V-12345679|pasaporte"))

    def test_passwords_are_salted_and_verified(self):
        stored = hash_password("Admin2026!")
        self.assertNotIn("Admin", stored)
        self.assertTrue(verify_password("Admin2026!", stored))
        self.assertFalse(verify_password("otra", stored))

    def test_citizen_login_does_not_clear_official_failures(self):
        official = check_login_allowed(FakeRequest(), "official")
        citizen = check_login_allowed(FakeRequest(), "citizen")
        self.assertNotEqual(official, citizen)
        for _ in range(failed_login_limiter.limit):
            failed_login_limiter.add(official)
        failed_login_limiter.reset(citizen)  # what a successful citizen sign-in does
        with self.assertRaises(Exception) as locked:
            check_login_allowed(FakeRequest(), "official")
        self.assertEqual(locked.exception.status_code, 429)
        failed_login_limiter.reset(official)


if __name__ == "__main__":
    unittest.main()
