"""Database utenti su SQLite (modulo standard ``sqlite3``).

La gestione utenti richiesta e` di sola lettura dal punto di vista
dell'interfaccia (nessuna creazione da UI): due utenti predefiniti vengono
inseriti automaticamente ("seeding") alla prima esecuzione, se la tabella e`
vuota.  Le credenziali sono memorizzate in forma sicura (username in chiaro,
password come hash salato) tramite le primitive di :mod:`chroma_runner.auth`.

Si e` scelto SQLite perche` e` un vero database relazionale ma **incluso nella
libreria standard di Python**: soddisfa il requisito di persistere gli utenti
su database senza introdurre dipendenze esterne ne` un server, garantendo la
piena portabilita` su Linux.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from . import auth

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
DEFAULT_DB_PATH = _DATA_DIR / "chroma_runner.db"

# Utenti predefiniti (username, password in chiaro) inseriti al primo avvio.
# Le password compaiono qui solo come dato di bootstrap: nel database viene
# salvato unicamente il loro hash salato.
DEFAULT_USERS: tuple[tuple[str, str], ...] = (
    ("papa", "massimo"),
    ("fra", "bonino"),
)


class UserDatabase:
    """Accesso al database SQLite degli utenti.

    Alla costruzione crea (se assente) lo schema e inserisce gli utenti
    predefiniti quando la tabella e` vuota, cosi` da avere sempre credenziali
    valide disponibili senza permettere la creazione di nuovi utenti da UI.
    """

    def __init__(self, path: str | Path = DEFAULT_DB_PATH) -> None:
        '''
            Funzione: __init__
            Apre (o crea) il database e ne garantisce l'inizializzazione.
            Parametri formali:
                str | Path path -> Percorso del file SQLite; usare ``":memory:"`` per un database temporaneo
                                   in RAM (utile nei test).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).resolve().parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()
        self._seed_default_users()

    def _ensure_schema(self) -> None:
        '''
            Funzione: _ensure_schema
            Crea la tabella ``users`` se non esiste gia`.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username   TEXT PRIMARY KEY,
                salt       TEXT NOT NULL,
                hash       TEXT NOT NULL,
                iterations INTEGER NOT NULL
            )
            """
        )
        self._conn.commit()

    def _seed_default_users(self) -> None:
        '''
            Funzione: _seed_default_users
            Inserisce gli utenti predefiniti se la tabella e` vuota.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        rows = self._conn.execute("SELECT username FROM users").fetchall()
        existing = {row["username"] for row in rows}
        configured = {username for username, _ in DEFAULT_USERS}

        # Migrazione della vecchia consegna (ace/nova) e rimozione di account
        # non previsti dall'interfaccia: il gioco espone esattamente due utenti.
        if existing - configured:
            self._conn.execute("DELETE FROM users")

        for username, password in DEFAULT_USERS:
            row = self._conn.execute(
                "SELECT username FROM users WHERE username = ?", (username,)
            ).fetchone()
            if row is None:
                salt_hex, hash_hex, iterations = auth.make_credentials(password)
                self._conn.execute(
                    "INSERT INTO users (username, salt, hash, iterations) VALUES (?, ?, ?, ?)",
                    (username, salt_hex, hash_hex, iterations),
                )
        self._conn.commit()

    @property
    def usernames(self) -> list[str]:
        '''
            Funzione: usernames
            Elenco dei nomi utente presenti (per la schermata di login).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                list[str] -> Nomi utente ordinati alfabeticamente.
        '''
        rows = self._conn.execute("SELECT username FROM users ORDER BY username").fetchall()
        return [row["username"] for row in rows]

    def authenticate(self, username: str, password: str) -> bool:
        '''
            Funzione: authenticate
            Verifica le credenziali contro il database.
            Parametri formali:
                str username -> Nome utente digitato.
                str password -> Password in chiaro digitata.
            Valore di ritorno:
                bool -> ``True`` se l'utente esiste e la password e` corretta.
        '''
        row = self._conn.execute(
            "SELECT salt, hash, iterations FROM users WHERE username = ?", (username,)
        ).fetchone()
        if row is None:
            return False
        return auth.verify_password(password, row["salt"], row["hash"], int(row["iterations"]))

    def close(self) -> None:
        '''
            Funzione: close
            Chiude la connessione al database.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._conn.close()
