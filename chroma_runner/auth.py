"""Primitive di autenticazione: hashing salato delle password.

Questo modulo contiene esclusivamente la logica crittografica (nessuno
storage): deriva e verifica gli hash delle password con **PBKDF2-HMAC-SHA256**,
usando solo la libreria standard (``hashlib``, ``hmac``, ``secrets``).  Lo
storage vero e proprio degli utenti e` gestito dal database SQLite in
:mod:`chroma_runner.database`.

Schema logico di un utente:

* ``username``: salvato in chiaro;
* ``salt``: la "chiave" esadecimale, univoca per utente;
* ``hash``: hash esadecimale della password derivato con salt e iterazioni.

Al login la password digitata viene ri-derivata con la stessa chiave e lo
stesso numero di iterazioni; l'autenticazione riesce se i due hash coincidono.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

# Numero di iterazioni PBKDF2 di default (compromesso sicurezza / velocita`).
DEFAULT_ITERATIONS = 200_000


def hash_password(password: str, salt: bytes, iterations: int = DEFAULT_ITERATIONS) -> str:
    '''
        Funzione: hash_password
        Deriva l'hash esadecimale di una password con PBKDF2-HMAC-SHA256.
        Parametri formali:
            str password -> Password in chiaro da derivare.
            bytes salt -> Chiave (salt) in byte.
            int iterations -> Numero di iterazioni PBKDF2.
        Valore di ritorno:
            str -> L'hash risultante come stringa esadecimale.
    '''
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return derived.hex()


def make_credentials(password: str, iterations: int = DEFAULT_ITERATIONS) -> tuple[str, str, int]:
    '''
        Funzione: make_credentials
        Genera salt casuale e hash per una password (usato in fase di seeding).
        Parametri formali:
            str password -> Password in chiaro.
            int iterations -> Numero di iterazioni PBKDF2.
        Valore di ritorno:
            tuple[str, str, int] -> La tripla ``(salt_hex, hash_hex, iterations)`` da memorizzare.
    '''
    salt = secrets.token_bytes(16)
    return salt.hex(), hash_password(password, salt, iterations), iterations


def verify_password(password: str, salt_hex: str, hash_hex: str, iterations: int) -> bool:
    '''
        Funzione: verify_password
        Verifica una password contro salt e hash memorizzati.
        Parametri formali:
            str password -> Password in chiaro digitata al login.
            str salt_hex -> Salt memorizzato (esadecimale).
            str hash_hex -> Hash memorizzato (esadecimale).
            int iterations -> Numero di iterazioni PBKDF2 memorizzato.
        Valore di ritorno:
            bool -> ``True`` se la password ri-derivata produce lo stesso hash.
    '''
    candidate = hash_password(password, bytes.fromhex(salt_hex), iterations)
    # Confronto a tempo costante per non esporre informazioni di timing.
    return hmac.compare_digest(candidate, hash_hex)
