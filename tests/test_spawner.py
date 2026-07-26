"""Test dello Spawner: risolvibilita` spaziale e logica delle sequenze.

Questi test verificano le due garanzie fondamentali del generatore
procedurale:

* **Risolvibilita` spaziale**: ogni ondata di ostacoli lascia libera almeno
  una corsia.
* **Risolvibilita` logica**: prima di ogni gate compaiono le gemme necessarie
  a comporre il colore richiesto.

Poiche` ogni "segmento" viene emesso in modo atomico entro una singola
chiamata a :meth:`Spawner.update`, una sola chiamata a una data distanza
produce un insieme di entita` le cui profondita` ``z`` sono direttamente
confrontabili (condividono la stessa distanza di riferimento).
"""

from __future__ import annotations

import random
import unittest

from chroma_runner import colors, config
from chroma_runner.entities import BoxObstacle, Gate, Gem, PowerUp
from chroma_runner.world import spawner as spawner_mod
from chroma_runner.world.spawner import Spawner

# Finestra di profondita` entro cui cercare le gemme "ricetta" prima di un gate.
_RECIPE_WINDOW = 2 * spawner_mod._GEM_STEP + spawner_mod._GATE_LEAD + 0.5


def _generate(seed: int, distance: float) -> tuple[list[Gem], list[BoxObstacle], list[Gate]]:
    """Genera un intero burst di entita` a una data distanza.

    Args:
        seed: Seme del generatore pseudo-casuale.
        distance: Distanza di riferimento (determina il livello e i colori).

    Returns:
        Le liste ``(gems, obstacles, gates)`` generate.
    """
    gems: list[Gem] = []
    obstacles: list[BoxObstacle] = []
    gates: list[Gate] = []
    powerups: list[PowerUp] = []
    sp = Spawner(random.Random(seed))
    sp.update(distance, gems, obstacles, gates, powerups)
    return gems, obstacles, gates


class TestSpawnerSolvability(unittest.TestCase):
    """Verifiche sulle garanzie di risolvibilita`."""

    def test_obstacle_waves_leave_a_free_lane(self) -> None:
        """Nessuna ondata di box occupa tutte e tre le corsie."""
        for seed in range(40):
            _, obstacles, _ = _generate(seed, 2000.0)
            waves: dict[float, set[int]] = {}
            for box in obstacles:
                waves.setdefault(round(box.z, 3), set()).add(box.lane)
            for lanes in waves.values():
                self.assertLess(
                    len(lanes), config.LANE_COUNT,
                    msg="Un'ondata blocca tutte le corsie (non risolvibile)",
                )

    def test_every_gate_has_its_recipe_gems(self) -> None:
        """Prima di ogni gate compaiono le gemme che ne compongono il colore."""
        for seed in range(40):
            for distance in (0.0, 1500.0, 3000.0):
                gems, _, gates = _generate(seed, distance)
                for gate in gates:
                    recipe_colors = {
                        g.color for g in gems
                        if g.z < gate.z and (gate.z - g.z) <= _RECIPE_WINDOW
                    }
                    if colors.is_primary(gate.color):
                        self.assertIn(
                            gate.color, recipe_colors,
                            msg=f"Gate primario {gate.color} senza gemma corrispondente",
                        )
                    else:
                        needed = set(colors.recipe(gate.color))
                        self.assertTrue(
                            needed <= recipe_colors,
                            msg=f"Gate composto {gate.color} senza gemme ricetta {needed}",
                        )

    def test_no_secondary_gates_before_level_3(self) -> None:
        """Fino al livello 3 tutti i gate sono di colore primario."""
        for seed in range(40):
            _, _, gates = _generate(seed, 0.0)
            for gate in gates:
                # Solo i gate entro l'orizzonte visibile (z>0) sono "in gioco".
                if gate.z > 0:
                    self.assertIn(gate.color, colors.PRIMARIES)


if __name__ == "__main__":
    unittest.main()
