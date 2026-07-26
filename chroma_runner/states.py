"""Stati applicativi del gioco.

La classe :class:`Game` funziona come una macchina a stati finiti: in ogni
istante si trova in uno degli stati definiti da :class:`GameState` e il
comportamento di aggiornamento/disegno cambia di conseguenza (Menu, gioco
attivo, pausa, schermata di fine partita).
"""

from __future__ import annotations

from enum import Enum, auto


class GameState(Enum):
    """Enumerazione degli stati applicativi principali."""

    LOGIN = auto()       #: schermata di autenticazione utente
    MENU = auto()        #: schermata iniziale
    SCORES = auto()      #: tabellone dei record (high score)
    PLAYING = auto()     #: partita in corso
    PAUSED = auto()      #: partita in pausa
    GAME_OVER = auto()   #: schermata di fine partita
