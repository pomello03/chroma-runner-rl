"""Test del modulo cromatico: fusione, ricette e palette."""

from __future__ import annotations

import unittest

from chroma_runner import colors


class TestColors(unittest.TestCase):
    """Verifiche sulla logica di fusione dei colori."""

    def test_fusion_is_order_independent(self) -> None:
        """La fusione deve dipendere dall'insieme, non dall'ordine (frozenset)."""
        self.assertEqual(colors.fuse("red", "yellow"), colors.fuse("yellow", "red"))
        self.assertEqual(colors.fuse("red", "yellow"), "orange")
        self.assertEqual(colors.fuse("blue", "yellow"), "green")
        self.assertEqual(colors.fuse("red", "blue"), "purple")

    def test_invalid_fusion_returns_none(self) -> None:
        """Combinazioni non previste (o colori uguali) restituiscono None."""
        self.assertIsNone(colors.fuse("red", "red"))
        self.assertIsNone(colors.fuse("orange", "green"))
        self.assertIsNone(colors.fuse("red", "orange"))

    def test_recipe_is_inverse_of_fuse(self) -> None:
        """``recipe`` deve restituire i primari che fondono nel secondario."""
        for secondary in colors.SECONDARIES:
            prims = colors.recipe(secondary)
            self.assertIsNotNone(prims)
            self.assertEqual(colors.fuse(prims[0], prims[1]), secondary)

    def test_recipe_of_primary_is_none(self) -> None:
        """Un colore primario non ha ricetta di fusione."""
        self.assertIsNone(colors.recipe("red"))

    def test_palette_entries_are_rgb_tuples(self) -> None:
        """Ogni colore noto deve mappare a una terna RGB valida."""
        for name in (*colors.PRIMARIES, *colors.SECONDARIES):
            r, g, b = colors.rgb(name)
            for component in (r, g, b):
                self.assertTrue(0 <= component <= 255)


if __name__ == "__main__":
    unittest.main()
