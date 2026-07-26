"""Test del database utenti SQLite (seeding e autenticazione)."""

from __future__ import annotations

import unittest

from chroma_runner.database import DEFAULT_USERS, UserDatabase


class TestUserDatabase(unittest.TestCase):
    """Verifiche sul database utenti in memoria."""

    def setUp(self) -> None:
        """Crea un database SQLite in RAM con gli utenti predefiniti."""
        self.db = UserDatabase(":memory:")

    def tearDown(self) -> None:
        self.db.close()

    def test_default_users_seeded(self) -> None:
        """I due utenti predefiniti devono essere presenti dopo il seeding."""
        self.assertEqual(DEFAULT_USERS, (("papa", "massimo"), ("fra", "bonino")))
        self.assertEqual(sorted(self.db.usernames), ["fra", "papa"])

    def test_authenticate_valid_credentials(self) -> None:
        """Le credenziali predefinite corrette autenticano l'utente."""
        for username, password in DEFAULT_USERS:
            self.assertTrue(self.db.authenticate(username, password))

    def test_authenticate_wrong_password(self) -> None:
        """Una password errata viene rifiutata."""
        username = DEFAULT_USERS[0][0]
        self.assertFalse(self.db.authenticate(username, "password-sbagliata"))

    def test_authenticate_unknown_user(self) -> None:
        """Un utente inesistente viene rifiutato."""
        self.assertFalse(self.db.authenticate("sconosciuto", "qualsiasi"))

    def test_passwords_not_stored_in_clear(self) -> None:
        """Nel database non deve comparire la password in chiaro."""
        row = self.db._conn.execute(  # noqa: SLF001 (accesso interno per test)
            "SELECT hash FROM users WHERE username = ?", (DEFAULT_USERS[0][0],)
        ).fetchone()
        self.assertNotEqual(row["hash"], DEFAULT_USERS[0][1])


if __name__ == "__main__":
    unittest.main()
