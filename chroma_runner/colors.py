"""Modello cromatico e modulo di fusione dei colori.

Questo modulo implementa il cuore "strategico" di *Chroma Runner*: la
gestione dei colori primari, la loro combinazione (Fuse) e la palette RGB.

Scelte di progetto sulle strutture dati (richieste dalla traccia):

* :data:`FUSION` e` un ``dict`` la cui chiave e` un ``frozenset`` di stringhe.
  Usare un ``frozenset`` rende la combinazione **indipendente dall'ordine**
  di acquisizione dei colori (``{"red", "yellow"}`` equivale a
  ``{"yellow", "red"}``) e garantisce tempi di ricerca costanti O(1) grazie
  all'hashing, oltre all'immutabilita` logica della regola.
* :data:`PALETTE` mappa ogni nome-colore alla relativa terna RGB definita come
  ``tuple`` immutabile.
"""

from __future__ import annotations

from typing import Final

# --------------------------------------------------------------------------- #
# Nomi dei colori
# --------------------------------------------------------------------------- #
# Colori primari sottrattivi (modello RYB): sono gli unici che compaiono come
# gemme raccoglibili sulle corsie.
PRIMARIES: Final[tuple[str, ...]] = ("red", "yellow", "blue")

# Colori secondari: ottenibili solo tramite fusione di due primari.
SECONDARIES: Final[tuple[str, ...]] = ("orange", "green", "purple")

# --------------------------------------------------------------------------- #
# Palette RGB (tuple immutabili)
# --------------------------------------------------------------------------- #
PALETTE: Final[dict[str, tuple[int, int, int]]] = {
    "red": (233, 69, 96),
    "yellow": (255, 209, 102),
    "blue": (64, 160, 255),
    "orange": (255, 140, 66),
    "green": (94, 214, 122),
    "purple": (178, 102, 255),
    "white": (238, 238, 238),
    "neutral": (150, 158, 178),   # colore "spento" quando lo slot e` vuoto
}

# --------------------------------------------------------------------------- #
# Regole di fusione: dict indicizzato da frozenset
# --------------------------------------------------------------------------- #
FUSION: Final[dict[frozenset[str], str]] = {
    frozenset({"red", "yellow"}): "orange",
    frozenset({"blue", "yellow"}): "green",
    frozenset({"red", "blue"}): "purple",
}


def rgb(name: str) -> tuple[int, int, int]:
    '''
        Funzione: rgb
        Restituisce la terna RGB associata a un nome-colore.
        Parametri formali:
            str name -> Nome del colore (es. ``"red"``, ``"orange"``); se sconosciuto viene restituito
                        il colore neutro.
        Valore di ritorno:
            tuple[int, int, int] -> Una ``tuple`` ``(r, g, b)`` con componenti in [0, 255].
    '''
    return PALETTE.get(name, PALETTE["neutral"])


def fuse(color_a: str, color_b: str) -> str | None:
    '''
        Funzione: fuse
        Fonde due colori primari secondo le regole di :data:`FUSION`. La ricerca avviene tramite
        ``frozenset``, quindi l'esito non dipende dall'ordine degli argomenti.
        Parametri formali:
            str color_a -> Primo colore da combinare.
            str color_b -> Secondo colore da combinare.
        Valore di ritorno:
            str | None -> Il nome del colore secondario risultante, oppure ``None`` se la combinazione
                          non e` prevista (colori uguali o coppia non valida).
    '''
    return FUSION.get(frozenset({color_a, color_b}))


def is_primary(color: str) -> bool:
    '''
        Funzione: is_primary
        Indica se ``color`` e` un colore primario raccoglibile.
        Parametri formali:
            str color -> Nome del colore da verificare.
        Valore di ritorno:
            bool -> ``True`` se il colore appartiene a :data:`PRIMARIES`.
    '''
    return color in PRIMARIES


def recipe(secondary: str) -> tuple[str, str] | None:
    '''
        Funzione: recipe
        Restituisce la coppia di primari che fonde nel colore secondario dato. E` l'inverso di
        :func:`fuse` e viene usato dallo :class:`~chroma_runner. world.spawner.Spawner` per pre-generare
        le gemme necessarie a superare un gate composto (verifica di risolvibilita`).
        Parametri formali:
            str secondary -> Nome del colore secondario (es. ``"green"``).
        Valore di ritorno:
            tuple[str, str] | None -> Una ``tuple`` di due colori primari, oppure ``None`` se il colore
                                      non e` un secondario ottenibile per fusione.
    '''
    return next(
        (tuple(combo) for combo, result in FUSION.items() if result == secondary),  # type: ignore[return-value]
        None,
    )
