"""Ambiente reinforcement learning basato sulla dinamica reale del gioco.

L'ambiente non reimplementa fisica, spawn o collisioni: orchestra direttamente
:class:`~chroma_runner.entities.player.Player` e
:class:`~chroma_runner.world.track.Track`. Gymnasium e` una dipendenza
opzionale del gioco; in sua assenza resta disponibile un piccolo contratto
compatibile per eseguire i test headless senza installare il training stack.
"""

from __future__ import annotations

import random
from typing import Any

import numpy as np

from .. import config, difficulty
from ..entities import BoxObstacle, Gem, Player, PowerUp
from ..world.track import Track

try:  # pragma: no cover - dipende dall'installazione opzionale RL
    import gymnasium as gym
    from gymnasium import spaces

    _EnvBase = gym.Env
except ModuleNotFoundError:  # pragma: no cover - coperto dai test fallback
    gym = None

    class _FallbackEnv:
        """Sottoinsieme minimo usato solo quando Gymnasium non e` installato."""

        metadata: dict[str, Any] = {}

        def close(self) -> None:
            """Chiude un ambiente senza risorse esterne."""

    class _FallbackDiscrete:
        def __init__(self, n: int) -> None:
            self.n = int(n)

        def contains(self, value: object) -> bool:
            if not isinstance(value, (int, np.integer)):
                return False
            try:
                integer = int(value)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                return False
            return 0 <= integer < self.n

    class _FallbackBox:
        def __init__(self, low: float, high: float, shape: tuple[int, ...], dtype: Any) -> None:
            self.low = np.full(shape, low, dtype=dtype)
            self.high = np.full(shape, high, dtype=dtype)
            self.shape = shape
            self.dtype = np.dtype(dtype)

        def contains(self, value: object) -> bool:
            array = np.asarray(value)
            return (
                array.shape == self.shape
                and np.issubdtype(array.dtype, np.floating)
                and bool(np.all(array >= self.low))
                and bool(np.all(array <= self.high))
            )

    class _FallbackSpaces:
        Discrete = _FallbackDiscrete
        Box = _FallbackBox

    spaces = _FallbackSpaces()
    _EnvBase = _FallbackEnv


_COLORS = ("red", "yellow", "blue", "orange", "green", "purple")
_PRIMARY_COLORS = ("red", "yellow", "blue")
_INVENTORY_COLORS = ("empty", "red", "yellow", "blue")
_ENTITY_TYPE_COUNT = 4
_OBSERVATION_SIZE = 166


class ChromaRunnerEnv(_EnvBase):
    """Ambiente discreto per controllare una partita di Chroma Runner."""

    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": config.FPS}

    def __init__(
        self,
        *,
        render_mode: str | None = None,
        episode_distance_limit: float = config.RL_DEFAULT_DISTANCE_LIMIT,
    ) -> None:
        if render_mode not in (None, "human", "rgb_array"):
            raise ValueError("render_mode deve essere None, 'human' oppure 'rgb_array'")
        if episode_distance_limit <= 0.0:
            raise ValueError("episode_distance_limit deve essere positivo")

        self.render_mode = render_mode
        self.episode_distance_limit = float(episode_distance_limit)
        self.action_space = spaces.Discrete(7)
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(_OBSERVATION_SIZE,),
            dtype=np.float32,
        )

        self.track: Track | None = None
        self.player: Player | None = None
        self.episode_seed: int | None = None
        self._steps = 0
        self._done = False
        self._surface: Any | None = None
        self._hud: Any | None = None
        self._owns_pygame = False

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Avvia un episodio deterministico quando viene fornito ``seed``."""
        del options
        if gym is not None:
            super().reset(seed=seed)
        if seed is not None and int(seed) < 0:
            raise ValueError("seed deve essere un intero non negativo")

        if seed is None:
            if gym is not None:
                episode_seed = int(self.np_random.integers(0, 2**63 - 1))
            else:
                episode_seed = random.SystemRandom().randrange(0, 2**63 - 1)
        else:
            episode_seed = int(seed)

        self.episode_seed = episode_seed
        self.track = Track(
            random.Random(episode_seed),
            render=self.render_mode is not None,
        )
        self.player = Player()
        self._steps = 0
        self._done = False

        return self._observation(), self._info()

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        """Applica un'azione e simula esattamente un frame di gioco."""
        if self.track is None or self.player is None:
            raise RuntimeError("reset() deve essere chiamato prima di step()")
        if self._done:
            raise RuntimeError("l'episodio e` concluso: chiamare reset()")
        if not self.action_space.contains(action):
            raise ValueError(f"azione non valida: {action!r}")

        action_index = int(action)
        self._apply_action(action_index)
        self.player.update(config.RL_STEP_DT)
        self.track.update(config.RL_STEP_DT, self.player)
        events = self.track.last_events
        self._steps += 1

        terminated = self.player.lives <= 0
        safety_steps = int(
            np.ceil(self.episode_distance_limit / config.BASE_SPEED * config.FPS)
        ) + config.RL_SAFETY_MARGIN_STEPS
        reached_limit = self.track.distance >= self.episode_distance_limit
        reached_safety = self._steps >= safety_steps
        truncated = not terminated and (reached_limit or reached_safety)
        self._done = terminated or truncated

        reward = (
            events.distance_delta
            + config.GEM_SCORE * events.gems_collected
            + config.GATE_SCORE * events.gates_cleared
        ) / config.MAX_SPEED
        reward -= config.RL_HIT_PENALTY * events.actual_life_hits
        if terminated:
            reward -= config.RL_TERMINAL_PENALTY

        reason = None
        if terminated:
            reason = "lives_exhausted"
        elif reached_limit:
            reason = "distance_limit"
        elif reached_safety:
            reason = "step_safety"

        info = self._info()
        info.update(
            {
                "action": action_index,
                "distance_delta": events.distance_delta,
                "actual_life_hits": events.actual_life_hits,
                "box_collisions": events.box_collisions,
                "boxes_cleared": events.boxes_cleared,
                "gems_collected": events.gems_collected,
                "gates_cleared": events.gates_cleared,
                "gate_failures": events.gate_failures,
                "powerups_collected": events.powerups_collected,
                "terminated": terminated,
                "truncated": truncated,
                "termination_reason": reason,
                "success_distance_limit": truncated and reached_limit,
            }
        )
        return self._observation(), float(reward), terminated, truncated, info

    def render(self) -> np.ndarray | None:
        """Disegna una schermata opzionale senza alterare la simulazione."""
        if self.render_mode is None:
            return None
        if self.track is None or self.player is None:
            raise RuntimeError("reset() deve essere chiamato prima di render()")
        self._ensure_renderer()
        self.track.draw(self._surface, self.player)
        self._hud.draw(self._surface, self.player, self.track, 0)

        import pygame

        if self.render_mode == "human":
            pygame.event.pump()
            pygame.display.flip()
            return None
        frame = pygame.surfarray.array3d(self._surface)
        return np.transpose(frame, (1, 0, 2)).copy()

    def close(self) -> None:
        """Rilascia le risorse Pygame create dall'ambiente."""
        if self._surface is None:
            return
        import pygame

        if self.render_mode == "human":
            pygame.display.quit()
        if self._owns_pygame:
            pygame.quit()
        self._surface = None
        self._hud = None
        self._owns_pygame = False

    def _apply_action(self, action: int) -> None:
        assert self.player is not None
        if action == 1:
            self.player.move_left()
        elif action == 2:
            self.player.move_right()
        elif action == 3:
            self.player.jump()
        elif action == 4:
            self.player.slide()
        elif action == 5:
            self.player.swap()
        elif action == 6:
            self.player.fuse()

    def _observation(self) -> np.ndarray:
        if self.track is None or self.player is None:
            raise RuntimeError("stato dell'ambiente non inizializzato")

        player = self.player
        track = self.track
        values: list[float] = []
        values.extend(self._one_hot(player.lane, range(config.LANE_COUNT)))
        values.extend(self._one_hot(player.state.value - 1, range(3)))
        values.append(player.state_progress)
        values.extend(self._one_hot_name(player.current_color, _COLORS))
        held = player.inventory[-1] if player.inventory else "empty"
        values.extend(self._one_hot_name(held, _INVENTORY_COLORS))
        values.extend(
            (
                min(1.0, max(0.0, player.lives / config.START_LIVES)),
                min(1.0, player.invulnerability_remaining / config.INVULNERABILITY_TIME),
                min(1.0, player.shield_remaining / config.SHIELD_DURATION),
                min(1.0, max(0.0, player.powerup_charge / config.POWERUP_CHARGE_MAX)),
            )
        )

        values.extend(
            (
                min(1.0, max(0.0, track.distance / config.RL_DISTANCE_SATURATION)),
                min(1.0, max(0.0, track.speed / config.MAX_SPEED)),
            )
        )
        values.extend(self._one_hot(difficulty.level_for(track.distance) - 1, range(3)))

        lane_entities = [*track.gems, *track.obstacles, *track.powerups]
        entity_order = {"gem": 0, "box-low": 1, "box-high": 2, "powerup": 3}
        for lane in range(config.LANE_COUNT):
            candidates = [
                entity
                for entity in lane_entities
                if entity.alive and entity.z > config.COLLISION_Z and entity.lane == lane
            ]
            candidates.sort(key=lambda entity: (entity.z, self._entity_kind(entity)))
            selected = candidates[: config.RL_ENTITY_SLOTS_PER_LANE]
            for entity in selected:
                kind = self._entity_kind(entity)
                values.extend((1.0, min(1.0, max(0.0, entity.z / config.MAX_DEPTH))))
                values.extend(self._one_hot(entity_order[kind], range(_ENTITY_TYPE_COUNT)))
                color = entity.color if isinstance(entity, Gem) else ""
                values.extend(self._one_hot_name(color, _PRIMARY_COLORS))
            for _ in range(config.RL_ENTITY_SLOTS_PER_LANE - len(selected)):
                values.extend((0.0, 1.0))
                values.extend((0.0,) * _ENTITY_TYPE_COUNT)
                values.extend((0.0,) * len(_PRIMARY_COLORS))

        gates = [
            gate
            for gate in track.gates
            if gate.alive and gate.z > config.COLLISION_Z
        ]
        gates.sort(key=lambda gate: gate.z)
        selected_gates = gates[: config.RL_GATE_SLOTS]
        for gate in selected_gates:
            values.extend((1.0, min(1.0, max(0.0, gate.z / config.MAX_DEPTH))))
            values.extend(self._one_hot_name(gate.color, _COLORS))
        for _ in range(config.RL_GATE_SLOTS - len(selected_gates)):
            values.extend((0.0, 1.0))
            values.extend((0.0,) * len(_COLORS))

        observation = np.asarray(values, dtype=np.float32)
        if observation.shape != self.observation_space.shape:
            raise RuntimeError(f"schema osservazione incoerente: {observation.shape}")
        return observation

    def _info(self) -> dict[str, Any]:
        if self.track is None or self.player is None:
            return {"seed": self.episode_seed}
        return {
            "seed": self.episode_seed,
            "step": self._steps,
            "distance": self.track.distance,
            "score": self.track.score,
            "speed": self.track.speed,
            "level": difficulty.level_for(self.track.distance),
            "lives": self.player.lives,
        }

    @staticmethod
    def _entity_kind(entity: object) -> str:
        if isinstance(entity, Gem):
            return "gem"
        if isinstance(entity, BoxObstacle):
            return "box-low" if entity.kind == "low" else "box-high"
        if isinstance(entity, PowerUp):
            return "powerup"
        raise TypeError(f"entita` non codificabile: {type(entity).__name__}")

    @staticmethod
    def _one_hot(value: int, choices: Any) -> list[float]:
        return [1.0 if value == choice else 0.0 for choice in choices]

    @staticmethod
    def _one_hot_name(value: str, choices: tuple[str, ...]) -> list[float]:
        return [1.0 if value == choice else 0.0 for choice in choices]

    def _ensure_renderer(self) -> None:
        if self._surface is not None:
            return
        import pygame

        if not pygame.get_init():
            pygame.init()
            self._owns_pygame = True
        if self.render_mode == "human":
            self._surface = pygame.display.set_mode(config.WINDOW_SIZE)
        else:
            self._surface = pygame.Surface(config.WINDOW_SIZE)
        from ..ui.hud import HUD

        self._hud = HUD()
