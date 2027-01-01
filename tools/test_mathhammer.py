#!/usr/bin/env python3
"""Tests unitaires pour tools/mathhammer.py (stdlib unittest)."""

from __future__ import annotations

import unittest

from mathhammer import AttackProfile, d6_prob, exact_summary, monte_carlo, wound_target


class MathhammerTests(unittest.TestCase):
    def test_wound_table(self) -> None:
        self.assertEqual(wound_target(8, 4), 2)
        self.assertEqual(wound_target(5, 4), 3)
        self.assertEqual(wound_target(4, 4), 4)
        self.assertEqual(wound_target(3, 4), 5)
        self.assertEqual(wound_target(4, 8), 6)

    def test_d6_prob(self) -> None:
        self.assertAlmostEqual(d6_prob(2), 5 / 6)
        self.assertAlmostEqual(d6_prob(4), 3 / 6)
        self.assertAlmostEqual(d6_prob(6), 1 / 6)
        self.assertEqual(d6_prob(7), 0.0)

    def test_exact_vs_monte_carlo_basic(self) -> None:
        prof = AttackProfile(attacks=10, bs=3, strength=5, toughness=4, ap=-1, damage=2, save=3, invuln=5, target_wounds=2)
        ex = exact_summary(prof)
        mc = monte_carlo(prof, iterations=25000, seed=123)
        # 10 * (4/6) * (4/6) * (3/6) * 2 = 4.4444...
        self.assertAlmostEqual(ex["expected_damage"], 10 * (4 / 6) * (4 / 6) * (3 / 6) * 2, places=3)
        self.assertAlmostEqual(mc["mean_damage"], ex["expected_damage"], delta=0.15)
        self.assertAlmostEqual(mc["mean_kills"], ex["expected_kills_approx"], delta=0.10)

    def test_lethal_and_sustained_with_rerolls(self) -> None:
        prof = AttackProfile(
            attacks=12, bs=3, strength=4, toughness=8, ap=-2, damage=1, save=2, invuln=4,
            fnp=6, reroll_hits="1", lethal_hits=True, sustained_hits=1,
        )
        ex = exact_summary(prof)
        mc = monte_carlo(prof, iterations=25000, seed=7)
        self.assertAlmostEqual(mc["mean_damage"], ex["expected_damage"], delta=0.12)

    def test_ap_cannot_beat_invuln(self) -> None:
        prof = AttackProfile(attacks=6, bs=3, strength=10, toughness=4, ap=-5, damage=1, save=2, invuln=4)
        ex = exact_summary(prof)
        self.assertEqual(ex["best_save"], 4.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
