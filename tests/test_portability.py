"""Test dei percorsi portabili e del launcher indipendente dalla CWD."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import chroma_runner
from chroma_runner.classifica import DEFAULT_RECORD_PATH
from chroma_runner.database import DEFAULT_DB_PATH


PROJECT_ROOT = Path(chroma_runner.__file__).resolve().parent.parent


class TestPortability(unittest.TestCase):
    """Verifiche sui percorsi calcolati a runtime e sull'avvio portabile."""

    def test_runtime_paths_are_absolute_and_inside_data(self) -> None:
        '''
            Funzione: test_runtime_paths_are_absolute_and_inside_data
            Verifica che i file persistenti siano risolti nella cartella data del progetto.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        expected_data = PROJECT_ROOT / "data"
        self.assertTrue(DEFAULT_DB_PATH.is_absolute())
        self.assertTrue(DEFAULT_RECORD_PATH.is_absolute())
        self.assertEqual(DEFAULT_DB_PATH.parent, expected_data)
        self.assertEqual(DEFAULT_RECORD_PATH.parent, expected_data)

    def test_launcher_can_be_imported_from_another_directory(self) -> None:
        '''
            Funzione: test_launcher_can_be_imported_from_another_directory
            Importa run.py da una directory estranea e controlla la radice risolta.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        launcher = PROJECT_ROOT / "run.py"
        code = (
            "import importlib.util; "
            f"p={str(launcher)!r}; "
            "s=importlib.util.spec_from_file_location('portable_launcher', p); "
            "m=importlib.util.module_from_spec(s); "
            "s.loader.exec_module(m); "
            "print(m.PROJECT_ROOT)"
        )
        with tempfile.TemporaryDirectory() as other_directory:
            result = subprocess.run(
                [sys.executable, "-c", code],
                cwd=other_directory,
                check=True,
                capture_output=True,
                text=True,
                env={**os.environ, "PYGAME_HIDE_SUPPORT_PROMPT": "1"},
            )
        self.assertEqual(Path(result.stdout.strip()), PROJECT_ROOT)


if __name__ == "__main__":
    unittest.main()
