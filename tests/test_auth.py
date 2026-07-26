"""Test delle primitive di autenticazione (hash salato)."""

from __future__ import annotations

import unittest

from chroma_runner import auth


class TestAuth(unittest.TestCase):
    """Verifiche su derivazione e verifica delle password."""

    def test_hash_is_deterministic(self) -> None:
        """Stessa password + stesso salt producono lo stesso hash."""
        salt = b"0123456789abcdef"
        h1 = auth.hash_password("segreto", salt, 1000)
        h2 = auth.hash_password("segreto", salt, 1000)
        self.assertEqual(h1, h2)

    def test_different_salt_changes_hash(self) -> None:
        """Salt diversi producono hash diversi per la stessa password."""
        h1 = auth.hash_password("segreto", b"salt-uno----0001", 1000)
        h2 = auth.hash_password("segreto", b"salt-due----0002", 1000)
        self.assertNotEqual(h1, h2)

    def test_make_credentials_roundtrip(self) -> None:
        """Le credenziali generate verificano la password corretta."""
        salt_hex, hash_hex, iters = auth.make_credentials("massimo")
        self.assertTrue(auth.verify_password("massimo", salt_hex, hash_hex, iters))

    def test_wrong_password_rejected(self) -> None:
        """Una password errata non deve superare la verifica."""
        salt_hex, hash_hex, iters = auth.make_credentials("massimo")
        self.assertFalse(auth.verify_password("sbagliata", salt_hex, hash_hex, iters))


if __name__ == "__main__":
    unittest.main()
