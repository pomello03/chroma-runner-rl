"""Test della classifica persistente (record.json)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chroma_runner.classifica import MAX_ENTRIES, Classifica


class TestClassifica(unittest.TestCase):
    """Verifiche sull'ordinamento e la persistenza dei record."""

    def setUp(self) -> None:
        """Usa un file temporaneo isolato per ogni test."""
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "record.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_add_and_best(self) -> None:
        """Il miglior punteggio e` quello piu` alto inserito."""
        c = Classifica(self.path)
        c.add_score(100, 50, "papa")
        c.add_score(300, 90, "fra")
        c.add_score(200, 70, "papa")
        self.assertEqual(c.best(), 300)
        self.assertEqual([e["score"] for e in c.top(3)], [300, 200, 100])

    def test_rank_returned(self) -> None:
        """add_score restituisce la posizione ottenuta."""
        c = Classifica(self.path)
        self.assertEqual(c.add_score(500, 100, "papa"), 1)
        self.assertEqual(c.add_score(100, 20, "fra"), 2)
        self.assertEqual(c.add_score(300, 60, "papa"), 2)

    def test_persistence_roundtrip(self) -> None:
        """I record vengono riletti correttamente da un nuovo oggetto."""
        c = Classifica(self.path)
        c.add_score(250, 80, "papa")
        reloaded = Classifica(self.path)
        self.assertEqual(reloaded.best(), 250)

    def test_trim_to_max_entries(self) -> None:
        """La classifica conserva al massimo MAX_ENTRIES voci."""
        c = Classifica(self.path)
        for i in range(MAX_ENTRIES + 5):
            c.add_score(i * 10, i, f"p{i}")
        self.assertLessEqual(len(c.entries), MAX_ENTRIES)
        self.assertEqual(c.best(), (MAX_ENTRIES + 4) * 10)

    def test_corrupt_file_is_tolerated(self) -> None:
        """Un file JSON corrotto non deve sollevare eccezioni."""
        self.path.write_text("{ not json", encoding="utf-8")
        c = Classifica(self.path)
        self.assertEqual(c.entries, [])

    def test_saved_file_is_valid_json(self) -> None:
        """Il file salvato deve essere JSON valido e rileggibile."""
        c = Classifica(self.path)
        c.add_score(123, 45, "papa")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data[0]["score"], 123)


if __name__ == "__main__":
    unittest.main()
