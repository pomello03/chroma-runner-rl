"""Test del contratto Gymnasium dell'ambiente Chroma Runner."""

from __future__ import annotations

import unittest

try:
    import numpy as np
    from chroma_runner.rl.environment import ChromaRunnerEnv
except ModuleNotFoundError as exc:  # Lo stack RL resta opzionale per la suite base.
    np = None  # type: ignore[assignment]
    ChromaRunnerEnv = None  # type: ignore[assignment]
    _RL_IMPORT_ERROR = exc
else:
    _RL_IMPORT_ERROR = None

from chroma_runner import config
from chroma_runner.entities import BoxObstacle, Gem


_RL_SKIP_REASON = (
    f"dipendenze RL opzionali assenti: {_RL_IMPORT_ERROR}"
    if _RL_IMPORT_ERROR is not None
    else ""
)


@unittest.skipUnless(ChromaRunnerEnv is not None, _RL_SKIP_REASON)
class TestChromaRunnerEnv(unittest.TestCase):
    """Verifiche iniziali dell'adapter RL."""

    def test_reset_returns_fixed_float_observation(self) -> None:
        """Il reset restituisce la shape e il dtype del contratto osservativo."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            observation, info = env.reset(seed=7)
            self.assertEqual(observation.shape, (166,))
            self.assertEqual(str(observation.dtype), "float32")
            self.assertTrue(env.observation_space.contains(observation))
            self.assertEqual(info["seed"], 7)
        finally:
            env.close()

    def test_same_seed_and_actions_replay_exactly(self) -> None:
        """Seed e trace di azioni uguali producono la stessa traiettoria."""
        first = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        second = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            first.reset(seed=17)
            second.reset(seed=17)
            actions = (0, 2, 0, 3, 0, 4, 5, 6, 1) * 12
            for action in actions:
                obs_a, reward_a, term_a, trunc_a, info_a = first.step(action)
                obs_b, reward_b, term_b, trunc_b, info_b = second.step(action)
                np.testing.assert_array_equal(obs_a, obs_b)
                self.assertEqual(reward_a, reward_b)
                self.assertEqual((term_a, trunc_a), (term_b, trunc_b))
                self.assertEqual(info_a, info_b)
                if term_a or trunc_a:
                    break
        finally:
            first.close()
            second.close()

    def test_reset_same_env_reseeds_the_episode(self) -> None:
        """Un reset con lo stesso seed ripristina esattamente la traiettoria."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            first_observation, _ = env.reset(seed=19)
            first_step = env.step(3)
            second_observation, _ = env.reset(seed=19)
            second_step = env.step(3)
            np.testing.assert_array_equal(first_observation, second_observation)
            np.testing.assert_array_equal(first_step[0], second_step[0])
            self.assertEqual(first_step[1:], second_step[1:])
        finally:
            env.close()

    def test_step_applies_action_before_one_fixed_frame(self) -> None:
        """Un'azione modifica Player prima di un update di 1/60 di secondo."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            env.reset(seed=3)
            _, _, terminated, truncated, info = env.step(3)  # jump
            self.assertFalse(terminated)
            self.assertFalse(truncated)
            self.assertEqual(env.player.state.name, "JUMP")
            self.assertAlmostEqual(info["distance_delta"], config.BASE_SPEED / config.FPS)
            self.assertGreater(env.player.state_progress, 0.0)
        finally:
            env.close()

    def test_rendering_does_not_change_dynamics(self) -> None:
        """La modalità RGB è solo una vista della stessa simulazione headless."""
        headless = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        rendered = ChromaRunnerEnv(render_mode="rgb_array", episode_distance_limit=420.0)
        try:
            headless.reset(seed=23)
            rendered.reset(seed=23)
            for action in (0, 3, 0, 2, 4, 6, 1) * 4:
                headless_result = headless.step(action)
                rendered_result = rendered.step(action)
                rendered.render()
                np.testing.assert_array_equal(headless_result[0], rendered_result[0])
                self.assertEqual(headless_result[1:], rendered_result[1:])
                if headless_result[2] or headless_result[3]:
                    break
        finally:
            headless.close()
            rendered.close()

    def test_step_after_episode_end_requires_reset(self) -> None:
        """L'API non consente di proseguire un episodio terminato."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=0.2)
        try:
            env.reset(seed=29)
            env.step(0)
            with self.assertRaises(RuntimeError):
                env.step(0)
        finally:
            env.close()

    def test_invalid_action_is_rejected(self) -> None:
        """Azioni fuori dallo spazio discreto sollevano ValueError."""
        env = ChromaRunnerEnv(render_mode=None)
        try:
            env.reset(seed=1)
            with self.assertRaises(ValueError):
                env.step(7)
        finally:
            env.close()

    def test_distance_limit_truncates_without_terminal_failure(self) -> None:
        """Il limite di distanza produce truncation e non game over."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=0.2)
        try:
            env.reset(seed=2)
            _, reward, terminated, truncated, info = env.step(0)
            self.assertFalse(terminated)
            self.assertTrue(truncated)
            self.assertTrue(info["success_distance_limit"])
            self.assertEqual(info["termination_reason"], "distance_limit")
            self.assertGreater(reward, 0.0)
        finally:
            env.close()

    def test_life_exhaustion_terminates_and_reports_collision(self) -> None:
        """Un box non evitato può terminare l'episodio e viene telemetrato."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            env.reset(seed=4)
            env.player.lives = 1
            env.track.obstacles.append(BoxObstacle(env.player.lane, 0.1, "low"))
            _, _, terminated, truncated, info = env.step(0)
            self.assertTrue(terminated)
            self.assertFalse(truncated)
            self.assertEqual(info["termination_reason"], "lives_exhausted")
            self.assertGreaterEqual(info["box_collisions"], 1)
            self.assertGreaterEqual(info["actual_life_hits"], 1)
        finally:
            env.close()

    def test_collision_events_feed_reward_and_info(self) -> None:
        """Gemme raccolte e bonus vengono esposti senza duplicare la logica."""
        env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=420.0)
        try:
            env.reset(seed=5)
            env.track.gems.append(Gem(env.player.lane, 0.1, "red"))
            _, reward, terminated, truncated, info = env.step(0)
            self.assertFalse(terminated)
            self.assertFalse(truncated)
            self.assertGreaterEqual(info["gems_collected"], 1)
            self.assertGreaterEqual(reward, config.GEM_SCORE / config.MAX_SPEED)
        finally:
            env.close()

    def test_rgb_render_has_expected_shape(self) -> None:
        """Il rendering RGB è opzionale e restituisce un frame HWC."""
        env = ChromaRunnerEnv(render_mode="rgb_array", episode_distance_limit=420.0)
        try:
            env.reset(seed=6)
            frame = env.render()
            self.assertIsNotNone(frame)
            self.assertEqual(frame.shape, (config.HEIGHT, config.WIDTH, 3))
            self.assertEqual(str(frame.dtype), "uint8")
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()
