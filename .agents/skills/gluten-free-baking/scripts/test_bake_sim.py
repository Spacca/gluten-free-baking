#!/usr/bin/env python3
"""Independent textbook & literature benchmark verification for bake_sim.py.

Validates first-principles physics bounds strictly against classic food-science
controls and known failure modes -- NEVER fitted to personal approved recipes.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import bake_sim


class IndependentBenchmarkTests(unittest.TestCase):
    def test_1_textbook_wheat_genoise_passes(self) -> None:
        """Classic culinary wheat Genoise (4 eggs, 120 g sucrose, 120 g cake flour)."""
        res = bake_sim.simulate_recipe({
            "name": "Textbook Wheat Genoise Control",
            "archetype": "foam_cake",
            "ingredients": {
                "wheat_flour_cake": 120,
                "egg_whole": 200,
                "sucrose": 120,
            },
            "process": {
                "method": "whole_egg_foam",
                "mix_temp_c": 42,
                "oven_temp_c": 175,
                "oven_mode": "static",
                "pan_sides_greased": True,
                "cool_inverted": False,
            },
        })
        self.assertEqual(res["verdict"], "PASS", bake_sim.format_report(res))

    def test_2_gf_erythritol_pure_starch_sponge_v1_fails_collapse(self) -> None:
        """Negative control: pure-starch + potato starch + erythritol sponge with greased pan."""
        res = bake_sim.simulate_recipe({
            "name": "Pure-Starch Erythritol Sponge (v1 collapse case)",
            "archetype": "foam_cake",
            "ingredients": {
                "damhert_white": 80,
                "potato_starch": 40,
                "egg_whole": 220,
                "erythritol": 85,
                "milk_whole": 35,
                "oil_neutral": 25,
                "baking_powder": 4,
                "lemon_juice": 4,
                "vanilla_extract": 5,
                "citrus_zest": 2,
            },
            "process": {
                "method": "whole_egg_foam",
                "mix_temp_c": 42,
                "oven_temp_c": 165,
                "oven_mode": "static",
                "pan_sides_greased": True,
                "cool_inverted": False,
            },
        })
        self.assertEqual(res["verdict"], "FAIL", bake_sim.format_report(res))
        codes = {f["code"] for f in res["findings"]}
        for expected in (
            "FOAM_DRY_SOLIDS_LOW",
            "FOAM_ZERO_SCAFFOLD_PROTEIN",
            "FOAM_STARCH_GEL_CONTRACTION",
            "FOAM_OVERHYDRATED",
            "FOAM_OVERLEAVENED",
            "FOAM_PAN_GREASED",
            "FOAM_NOT_INVERTED",
            "FOAM_GUAR_CLUMP_RISK",
        ):
            self.assertIn(expected, codes, f"Missing expected alert {expected}; got {codes}")

    def test_3_gf_erythritol_chiffon_v2_passes_structural_physics(self) -> None:
        """Reinforced GF erythritol chiffon: Damhert + white rice flour + WPI, bare walls, inverted."""
        res = bake_sim.simulate_recipe({
            "name": "Reinforced GF Erythritol Chiffon Candidate (v2)",
            "archetype": "foam_cake",
            "ingredients": {
                "damhert_white": 85,
                "rice_flour_white": 45,
                "whey_protein_isolate": 15,
                "egg_white": 145,
                "egg_yolk": 75,
                "erythritol": 78,
                "milk_whole": 25,
                "oil_neutral": 15,
                "baking_powder": 2,
                "lemon_juice": 4,
                "vanilla_extract": 5,
                "citrus_zest": 2,
            },
            "process": {
                "method": "separated_chiffon",
                "mix_temp_c": 30,
                "oven_temp_c": 165,
                "oven_mode": "static",
                "pan_sides_greased": False,
                "cool_inverted": True,
            },
        })
        self.assertNotEqual(res["verdict"], "FAIL", bake_sim.format_report(res))
        # Structural collapse codes must all be cleared
        criticals = [f for f in res["findings"] if f["severity"] == "CRITICAL"]
        self.assertEqual(criticals, [], bake_sim.format_report(res))

    def test_4_bread_baseline_passes_and_bad_bread_fails(self) -> None:
        """Damhert manufacturer bread baseline passes; low-hydration + stacked xanthan + overproof fails."""
        good = bake_sim.simulate_recipe({
            "name": "Damhert Standard Pan Bread Baseline",
            "archetype": "bread",
            "ingredients": {
                "damhert_white": 500,
                "water": 425,
                "olive_oil": 15,
                "yeast_idy": 5.0,
            },
            "process": {
                "style": "pan_loaf",
                "proofing_temp_c": 22,
                "proofing_hours": 2.8,
                "oven_temp_c": 200,
            },
        })
        self.assertEqual(good["verdict"], "PASS", bake_sim.format_report(good))

        bad = bake_sim.simulate_recipe({
            "name": "Stiff Over-Gummed Overproofed Bread",
            "archetype": "bread",
            "ingredients": {
                "damhert_white": 500,
                "water": 280,
                "xanthan_gum": 8,
                "yeast_idy": 10.0,
            },
            "process": {
                "style": "pan_loaf",
                "proofing_temp_c": 24,
                "proofing_hours": 5.0,
                "oven_temp_c": 200,
            },
        })
        self.assertEqual(bad["verdict"], "FAIL", bake_sim.format_report(bad))
        codes = {f["code"] for f in bad["findings"]}
        self.assertIn("BREAD_UNDERHYDRATED", codes)
        self.assertIn("BREAD_GUM_OVERDOSE", codes)
        self.assertIn("BREAD_OVERPROOF_RISK", codes)

    def test_5_pizza_psyllium_threshold_literature_control(self) -> None:
        """Balanced GF thin pizza passes; >=5% psyllium fails per Gupta et al. 2014."""
        good = bake_sim.simulate_recipe({
            "name": "Balanced GF Thin Pizza",
            "archetype": "pizza_flatbread",
            "ingredients": {
                "damhert_white": 250,
                "rice_flour_white": 50,
                "psyllium_powder": 6,
                "water": 240,
                "olive_oil": 12,
                "salt": 1.0,
                "yeast_idy": 1.5,
            },
            "process": {
                "style": "pizza_thin",
                "proofing_temp_c": 22,
                "proofing_hours": 5.0,
                "oven_temp_c": 270,
            },
        })
        self.assertEqual(good["verdict"], "PASS", bake_sim.format_report(good))

        bad = bake_sim.simulate_recipe({
            "name": "Over-Psyllium Gummy Pizza (Gupta et al. 2014 failure)",
            "archetype": "pizza_flatbread",
            "ingredients": {
                "damhert_white": 300,
                "psyllium_powder": 18,  # 6% -> >=5% gummy threshold
                "water": 210,
                "olive_oil": 10,
                "yeast_idy": 2.0,
            },
            "process": {
                "style": "pizza_thin",
                "oven_temp_c": 480,
            },
        })
        self.assertEqual(bad["verdict"], "FAIL", bake_sim.format_report(bad))
        codes = {f["code"] for f in bad["findings"]}
        self.assertIn("PIZZA_PSYLLIUM_GUMMY", codes)
        self.assertIn("PIZZA_DAMHERT_CHAR", codes)

    def test_6_cookie_spread_and_zero_extra_gum_rule(self) -> None:
        """Diluted sweet GF biscuit passes; extra xanthan + added salt + high moisture fails."""
        good = bake_sim.simulate_recipe({
            "name": "Balanced GF Sweet Biscuit",
            "archetype": "cookie_cracker",
            "ingredients": {
                "damhert_white": 140,
                "almond_flour": 60,
                "butter_unsalted": 90,
                "sucrose": 70,
                "egg_yolk": 36,
            },
            "process": {
                "style": "cookie_crisp",
                "oven_temp_c": 170,
                "oven_mode": "static",
            },
        })
        self.assertEqual(good["verdict"], "PASS", bake_sim.format_report(good))

        bad = bake_sim.simulate_recipe({
            "name": "Gum-Stacked Salty Wet Cookie",
            "archetype": "cookie_cracker",
            "ingredients": {
                "damhert_white": 200,
                "xanthan_gum": 2,
                "butter_unsalted": 40,
                "milk_whole": 90,
                "sucrose": 60,
                "salt": 2,
            },
            "process": {
                "style": "cookie_crisp",
                "oven_temp_c": 190,
                "oven_mode": "convection",
            },
        })
        self.assertEqual(bad["verdict"], "FAIL", bake_sim.format_report(bad))
        codes = {f["code"] for f in bad["findings"]}
        self.assertIn("COOKIE_EXTRA_GUM", codes)
        self.assertIn("COOKIE_EXCESS_WATER", codes)
        self.assertIn("COOKIE_LOW_FAT", codes)
        self.assertIn("SWEET_SALT_HIGH", codes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
