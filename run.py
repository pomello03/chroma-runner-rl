#!/usr/bin/env python3
"""Avvio rapido di *Chroma Runner*.

Eseguire ``python3 run.py`` dalla cartella del progetto per lanciare il gioco.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Radice assoluta del progetto: il launcher funziona anche se viene chiamato
# da una directory diversa da quella del file ``run.py``.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from chroma_runner.main import main

if __name__ == "__main__":
    main()
