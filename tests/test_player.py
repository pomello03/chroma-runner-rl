"""Test dell'avatar: inventario (Swap/Fuse), macchina a stati e vite."""

from __future__ import annotations

import unittest

from chroma_runner import config
from chroma_runner.entities.player import Player, PlayerState


class TestPlayerInventory(unittest.TestCase):
    """Verifiche sulla meccanica cromatica Swap/Fuse."""

    def setUp(self) -> None:
        """Crea un avatar all'inizio partita (colore blu, inventario vuoto)."""
        self.p = Player()

    def test_starts_with_configured_color_and_empty_inventory(self) -> None:
        """L'avatar parte con il colore configurato e senza colori in serbo."""
        self.assertEqual(self.p.current_color, config.PLAYER_START_COLOR)
        self.assertEqual(self.p.inventory, [])

    def test_collect_respects_fixed_capacity(self) -> None:
        """L'inventario a capacita` fissa conserva solo l'ultima gemma."""
        self.p.collect_color("red")
        self.p.collect_color("yellow")
        self.assertEqual(len(self.p.inventory), config.INVENTORY_CAPACITY)
        self.assertEqual(self.p.inventory[-1], "yellow")

    def test_swap_exchanges_and_empties_inventory(self) -> None:
        """Swap porta in corrente il colore in serbo e svuota lo slot."""
        self.p.collect_color("red")
        self.assertTrue(self.p.swap())
        self.assertEqual(self.p.current_color, "red")
        self.assertEqual(self.p.inventory, [])

    def test_swap_without_inventory_fails(self) -> None:
        """Swap a inventario vuoto non ha effetto."""
        self.assertFalse(self.p.swap())
        self.assertEqual(self.p.current_color, config.PLAYER_START_COLOR)

    def test_fuse_combines_current_and_inventory(self) -> None:
        """Fuse combina corrente + serbo nel colore composto e svuota lo slot."""
        # current = blue, raccolgo yellow -> Fuse deve dare green.
        self.p.collect_color("yellow")
        self.assertTrue(self.p.fuse())
        self.assertEqual(self.p.current_color, "green")
        self.assertEqual(self.p.inventory, [])

    def test_fuse_invalid_combo_keeps_state(self) -> None:
        """Una fusione non valida non altera colore ne` inventario."""
        self.p.current_color = "orange"
        self.p.collect_color("green")
        self.assertFalse(self.p.fuse())
        self.assertEqual(self.p.current_color, "orange")
        self.assertEqual(self.p.inventory, ["green"])


class TestPlayerStateMachine(unittest.TestCase):
    """Verifiche sulla macchina a stati fisici e sulle vite."""

    def setUp(self) -> None:
        self.p = Player()

    def test_jump_and_return_to_run(self) -> None:
        """Il salto termina e riporta l'avatar in corsa dopo la durata."""
        self.p.jump()
        self.assertIs(self.p.state, PlayerState.JUMP)
        self.p.update(config.JUMP_DURATION + 0.01)
        self.assertIs(self.p.state, PlayerState.RUN)

    def test_cannot_jump_while_sliding(self) -> None:
        """Non si puo` saltare durante una scivolata (stato non di corsa)."""
        self.p.slide()
        self.p.jump()
        self.assertIs(self.p.state, PlayerState.SLIDE)

    def test_slide_reduces_height(self) -> None:
        """Durante la scivolata l'altezza (hitbox) si riduce."""
        self.assertEqual(self.p.height_factor(), 1.0)
        self.p.slide()
        self.assertLess(self.p.height_factor(), 1.0)

    def test_lane_bounds(self) -> None:
        """L'avatar non puo` uscire dalle corsie estreme."""
        for _ in range(5):
            self.p.move_left()
        self.assertEqual(self.p.lane, 0)
        for _ in range(5):
            self.p.move_right()
        self.assertEqual(self.p.lane, config.LANE_COUNT - 1)

    def test_hit_reduces_life_then_invulnerable(self) -> None:
        """Un colpo toglie una vita e rende temporaneamente invulnerabili."""
        lives = self.p.lives
        self.assertTrue(self.p.hit())
        self.assertEqual(self.p.lives, lives - 1)
        # Secondo colpo immediato ignorato (invulnerabilita`).
        self.assertFalse(self.p.hit())
        self.assertEqual(self.p.lives, lives - 1)

    def test_powerup_charge_triggers_shield(self) -> None:
        """Raggiunta la carica massima si attiva lo scudo."""
        self.p.add_powerup_charge(config.POWERUP_CHARGE_MAX)
        self.assertTrue(self.p.shield_active)
        self.assertFalse(self.p.hit())  # lo scudo assorbe il colpo


if __name__ == "__main__":
    unittest.main()
