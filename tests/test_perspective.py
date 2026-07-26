"""Test del motore prospettico (formula S = d / (d + z))."""

from __future__ import annotations

import unittest

from chroma_runner import config
from chroma_runner.perspective import Projection


class TestProjection(unittest.TestCase):
    """Verifiche sulla proiezione pseudo-3D."""

    def setUp(self) -> None:
        """Crea una proiezione con i parametri di default."""
        self.proj = Projection()

    def test_scale_formula(self) -> None:
        """A z = 0 la scala e` 1; segue esattamente d / (d + z)."""
        self.assertAlmostEqual(self.proj.scale_at(0.0), 1.0)
        d = config.FOCAL_D
        self.assertAlmostEqual(self.proj.scale_at(d), 0.5)      # d/(d+d)=1/2
        self.assertAlmostEqual(self.proj.scale_at(3 * d), 0.25)  # d/(4d)=1/4

    def test_scale_is_monotonic_decreasing(self) -> None:
        """Piu` un oggetto e` lontano, minore e` la sua scala."""
        prev = self.proj.scale_at(0.0)
        for z in range(1, 60):
            cur = self.proj.scale_at(float(z))
            self.assertLess(cur, prev)
            prev = cur

    def test_ground_and_horizon(self) -> None:
        """A z = 0 il punto e` sul piano vicino; a grande z verso l'orizzonte."""
        near = self.proj.project(0.0, 0.0)
        self.assertAlmostEqual(near.y, config.GROUND_Y)
        far = self.proj.project(0.0, 10_000.0)
        self.assertLess(abs(far.y - config.HORIZON_Y), 2.0)

    def test_lanes_converge_to_vanishing_point(self) -> None:
        """Le corsie laterali convergono verso il punto di fuga con la distanza."""
        offset = config.LANE_OFFSETS[0]
        near = abs(self.proj.project(offset, 0.0).x - config.VANISH_X)
        far = abs(self.proj.project(offset, 50.0).x - config.VANISH_X)
        self.assertLess(far, near)


if __name__ == "__main__":
    unittest.main()
