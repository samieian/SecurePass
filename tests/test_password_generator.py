import string
import unittest
from password_generator import generate_password

class PasswordGeneratorTests(unittest.TestCase):
    def test_allowed_lengths(self):
        for length in range(10, 16):
            for _ in range(25):
                self.assertEqual(len(generate_password(length)), length)

    def test_all_enabled_groups_present(self):
        password = generate_password()
        self.assertTrue(any(c in string.ascii_lowercase for c in password))
        self.assertTrue(any(c in string.ascii_uppercase for c in password))
        self.assertTrue(any(c in string.digits for c in password))
        self.assertTrue(any(c in "!@#$%^&*()-_=+[]{}?" for c in password))

    def test_single_enabled_group(self):
        password = generate_password(12, lowercase=False, uppercase=False,
                                     digits=True, symbols=False)
        self.assertTrue(password.isdigit())

    def test_invalid_length(self):
        for length in (9, 16, -1):
            with self.assertRaises(ValueError):
                generate_password(length)
        with self.assertRaises(TypeError):
            generate_password(True)

    def test_no_groups(self):
        with self.assertRaises(ValueError):
            generate_password(lowercase=False, uppercase=False,
                              digits=False, symbols=False)

    def test_randomness_smoke(self):
        self.assertEqual(len({generate_password() for _ in range(100)}), 100)

if __name__ == "__main__":
    unittest.main()
