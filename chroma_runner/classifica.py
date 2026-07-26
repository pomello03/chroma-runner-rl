"""Gestione della classifica (record) persistente su file JSON.

La classe :class:`Classifica` incapsula tutte le operazioni di I/O sui record
storici, salvati in un file ``record.json`` locale tramite il modulo nativo
:mod:`json` (nessuna dipendenza esterna).  E` volutamente indipendente da
``pygame`` per poter essere verificata con test automatici senza aprire una
finestra.
"""

from __future__ import annotations

import json
from pathlib import Path

# Radice del progetto (cartella che contiene il package ``chroma_runner``).
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
DEFAULT_RECORD_PATH = _DATA_DIR / "record.json"

# Numero massimo di record conservati in classifica.
MAX_ENTRIES = 10


class Classifica:
    """Tabellone dei record basato sulla distanza/punteggio percorsi.

    Ogni voce e` un dizionario con le chiavi ``name``, ``score`` e
    ``distance``.  La classifica e` mantenuta ordinata per punteggio
    decrescente e limitata a :data:`MAX_ENTRIES` voci.
    """

    def __init__(self, path: str | Path = DEFAULT_RECORD_PATH) -> None:
        '''
            Funzione: __init__
            Inizializza la classifica caricando i record esistenti.
            Parametri formali:
                str | Path path -> Percorso del file JSON dei record; se non esiste, la classifica parte
                                   vuota.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.resolve().parent.mkdir(parents=True, exist_ok=True)
        self.entries: list[dict[str, object]] = []
        self.load()

    def load(self) -> None:
        '''
            Funzione: load
            Carica i record dal file JSON in modo tollerante agli errori. Un file mancante o corrotto non
            genera eccezioni: la classifica viene semplicemente inizializzata vuota, cosi` da non
            compromettere l'avvio del gioco.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                self.entries = [e for e in raw if isinstance(e, dict) and "score" in e]
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            self.entries = []
        self._sort_and_trim()

    def save(self) -> None:
        '''
            Funzione: save
            Scrive i record correnti sul file JSON in formato leggibile. Eventuali errori di scrittura
            (permessi, disco pieno) vengono ignorati per non interrompere il gioco.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        try:
            self.path.write_text(
                json.dumps(self.entries, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:  # pragma: no cover - dipende dall'ambiente
            pass

    def add_score(self, score: int, distance: int, name: str = "PAPA") -> int:
        '''
            Funzione: add_score
            Registra un nuovo risultato e restituisce la posizione ottenuta.
            Parametri formali:
                int score -> Punteggio totale della partita.
                int distance -> Distanza utile percorsa (unita` di gioco).
                str name -> Nome/sigla del giocatore.
            Valore di ritorno:
                int -> La posizione (1-based) del nuovo record in classifica dopo l'inserimento.
        '''
        entry: dict[str, object] = {"name": name, "score": int(score), "distance": int(distance)}
        self.entries.append(entry)
        self._sort_and_trim()
        self.save()
        return self.entries.index(entry) + 1 if entry in self.entries else MAX_ENTRIES + 1

    def best(self) -> int:
        '''
            Funzione: best
            Restituisce il punteggio record (0 se la classifica e` vuota).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                int -> Il punteggio piu` alto registrato.
        '''
        return int(self.entries[0]["score"]) if self.entries else 0

    def top(self, count: int = 5) -> list[dict[str, object]]:
        '''
            Funzione: top
            Restituisce le prime ``count`` voci della classifica.
            Parametri formali:
                int count -> Numero massimo di voci da restituire.
            Valore di ritorno:
                list[dict[str, object]] -> La lista (eventualmente piu` corta) dei migliori record.
        '''
        return self.entries[:count]

    def _sort_and_trim(self) -> None:
        '''
            Funzione: _sort_and_trim
            Riordina per punteggio decrescente e limita la lunghezza.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.entries.sort(key=lambda e: int(e.get("score", 0)), reverse=True)
        del self.entries[MAX_ENTRIES:]
