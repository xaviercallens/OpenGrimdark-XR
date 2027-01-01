#!/usr/bin/env python3
"""Tests unitaires CPU pour tools/rl_agent.py (PettingZoo 2-4J, action_mask 4Hammer, BomberHybridAgent)."""

from __future__ import annotations

import math
import unittest

from rl_agent import (
    ACTION_NAMES,
    FEATURE_NAMES,
    BomberHybridAgent,
    ForgeRougeAECEnv,
    LinearPolicyRL,
    train_self_play,
)


class RLAgentTests(unittest.TestCase):
    def test_multiplayer_2_3_4_and_coop_2v2(self) -> None:
        for n, expected_units in ((2, 14), (3, 19), (4, 23)):
            env = ForgeRougeAECEnv(num_players=n, seed=10 + n)
            self.assertEqual(len(env.agents), n)
            self.assertEqual(len(env.units), expected_units)
            obs = env.observe(env.current_agent())
            self.assertEqual(len(obs["features"]), len(FEATURE_NAMES))
            self.assertEqual(len(obs["action_mask"]), len(ACTION_NAMES))

        # 2v2 Co-op: Azur & Viride share team 0, Carapace & Acier share team 1
        coop = ForgeRougeAECEnv(num_players=4, seed=7, team_mode="2v2")
        self.assertEqual(coop.teams["Azur"], coop.teams["Viride"])
        self.assertNotEqual(coop.teams["Azur"], coop.teams["Carapace"])
        self.assertEqual(coop.teams["Carapace"], coop.teams["Acier"])
        az_enemies = {u["faction"] for u in coop.enemies_of("Azur")}
        self.assertEqual(az_enemies, {"Carapace", "Acier"})

    def test_action_mask_blocks_illegal_melee(self) -> None:
        env = ForgeRougeAECEnv(num_players=2, seed=42)
        # Move az-1 far away from all Viride units
        u = next(x for x in env.units if x["id"] == "az-1")
        u["x"], u["z"] = 1.0, 1.0
        mask = env.action_mask("Azur", u)
        self.assertEqual(mask[3], 0, "MELEE_BEST must be masked when no enemy <= 2.5\"")
        self.assertEqual(mask[4], 1, "GUARD_OVERWATCH must always be legal")

    def test_self_play_training_and_hybrid_winrate(self) -> None:
        policy, stats = train_self_play(episodes=90, seed=123)
        for row in policy.weights:
            for v in row:
                self.assertTrue(math.isfinite(v))
        self.assertGreaterEqual(
            stats["hybrid_win_rate_vs_random"],
            0.70,
            f"Expected BomberHybridAgent >= 70% win rate vs random, got {stats}",
        )

    def test_adaptive_weight_update(self) -> None:
        agent = BomberHybridAgent(LinearPolicyRL.create_bootstrapped(), mode="adaptive")
        for _ in range(5):
            agent.record_outcome(2.0, rl_favored=True)
            agent.record_outcome(0.1, rl_favored=False)
        self.assertGreater(agent.weights["rl"], agent.weights["mcts"])
        self.assertAlmostEqual(agent.weights["rl"] + agent.weights["mcts"], 1.0, places=3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
