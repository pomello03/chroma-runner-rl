"""Gestione della difficolta` a livelli.

La scena e` unica e infinita, ma la difficolta` cresce per gradini in base
alla distanza percorsa.  Questo modulo centralizza la logica che, data la
distanza, restituisce il livello corrente (1, 2 o 3), la velocita` obiettivo e
il nome descrittivo del livello.  E` privo di dipendenze da ``pygame`` per
poter essere testato in isolamento.
"""

from __future__ import annotations

from . import config

# Nomi mostrati nella HUD per ciascun livello.
LEVEL_NAMES: tuple[str, str, str] = ("CRUISE", "OVERDRIVE", "CHROMA STORM")


def level_for(distance: float) -> int:
    '''
        Funzione: level_for
        Restituisce il livello di difficolta` (1, 2 o 3) per la distanza data.
        Parametri formali:
            float distance -> Distanza assoluta percorsa dal giocatore.
        Valore di ritorno:
            int -> L'indice di livello: ``1`` fino a :data:`~chroma_runner.config. LEVEL_2_DISTANCE`,
                   ``2`` fino a :data:`~chroma_runner.config. LEVEL_3_DISTANCE`, ``3`` oltre.
    '''
    if distance >= config.LEVEL_3_DISTANCE:
        return 3
    if distance >= config.LEVEL_2_DISTANCE:
        return 2
    return 1


def level_name(distance: float) -> str:
    '''
        Funzione: level_name
        Restituisce il nome descrittivo del livello corrente.
        Parametri formali:
            float distance -> Distanza assoluta percorsa.
        Valore di ritorno:
            str -> Il nome del livello (vedi :data:`LEVEL_NAMES`).
    '''
    return LEVEL_NAMES[level_for(distance) - 1]


def target_speed(distance: float) -> float:
    '''
        Funzione: target_speed
        Velocita` obiettivo del flusso di gioco alla distanza data. Nei primi due livelli la velocita`
        obiettivo e` costante; nel terzo cresce lentamente con la distanza fino al tetto
        :data:`~chroma_runner.config. MAX_SPEED`, per mantenere alta la sfida nel gioco infinito.
        Parametri formali:
            float distance -> Distanza assoluta percorsa.
        Valore di ritorno:
            float -> La velocita` obiettivo in unita` di profondita` al secondo.
    '''
    level = level_for(distance)
    base = config.LEVEL_SPEEDS[level - 1]
    if level == 3:
        creep = (distance - config.LEVEL_3_DISTANCE) / 600.0
        return min(config.MAX_SPEED, base + creep)
    return base
