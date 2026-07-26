"""Test della progressione di difficolta` a livelli."""

from __future__ import annotations

import unittest

from chroma_runner import config, difficulty


class TestDifficulty(unittest.TestCase):
    """Verifiche sulle soglie di livello e sulla velocita` obiettivo."""

    def test_levels_by_distance(self) -> None:
        """I livelli si attivano alle soglie di distanza previste."""
        self.assertEqual(difficulty.level_for(0.0), 1)
        self.assertEqual(difficulty.level_for(config.LEVEL_2_DISTANCE - 1), 1)
        self.assertEqual(difficulty.level_for(config.LEVEL_2_DISTANCE), 2)
        self.assertEqual(difficulty.level_for(config.LEVEL_3_DISTANCE), 3)

    def test_target_speed_increases_with_level(self) -> None:
        """La velocita` obiettivo cresce passando di livello."""
        s1 = difficulty.target_speed(0.0)
        s2 = difficulty.target_speed(config.LEVEL_2_DISTANCE)
        s3 = difficulty.target_speed(config.LEVEL_3_DISTANCE)
        self.assertLess(s1, s2)
        self.assertLess(s2, s3)

    def test_target_speed_capped(self) -> None:
        """La velocita` non supera mai il tetto massimo."""
        self.assertLessEqual(difficulty.target_speed(100_000.0), config.MAX_SPEED)


if __name__ == "__main__":
    unittest.main()
