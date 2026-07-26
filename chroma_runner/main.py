"""Punto di ingresso dell'applicazione *Chroma Runner*.

Espone la funzione :func:`main`, invocata sia dallo script ``run.py`` sia
dall'esecuzione come modulo (``python -m chroma_runner``).
"""

from __future__ import annotations

from .game import Game


def main() -> None:
    '''
        Funzione: main
        Crea l'istanza di gioco e avvia il game loop.
        Parametri formali:
            Nessuno.
        Valore di ritorno:
            None -> La funzione non restituisce alcun valore.
    '''
    Game().run()


if __name__ == "__main__":
    main()
