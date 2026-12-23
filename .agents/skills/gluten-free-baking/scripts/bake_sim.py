#!/usr/bin/env python3
"""First-principles pre-bake physics simulator & formulation validator.

Evaluates baking formulas strictly from mass balance, starch/protein/sweetener
thermodynamics, hydrocolloid rheology, and category-isolated boundary physics --
never calibrated to personal recipe lists.

Supported isolated archetypes:
  - foam_cake       : Sponge / Pan di Spagna / Genoise / Chiffon / Angel Food
  - emulsion_cake   : Yogurt Plumcake / Butter Cake / Oil Cake / Muffin / Quick Bread
  - bread           : Pan Loaf / Free-form Yeasted Bread / Focaccia
  - pizza_flatbread : Thin Pizza / Soft Pizza / Unleavened Rollable Flatbread
  - cookie_cracker  : Biscuits / Drop Cookies / Shortbread / Crackers
  - pastry_griddle  : Shortcrust / Choux / Pancakes / Waffles / Crepes

Standard library only; integrates yeast_calc.py for yeasted archetypes.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Allow running both as a standalone script and as an imported module.
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from ingredients_db import Ingredient, resolve_ingredient
import yeast_calc

ARCHETYPES = (
    "foam_cake",
    "emulsion_cake",
    "bread",
    "pizza_flatbread",
    "cookie_cracker",
    "pastry_griddle",
)

DEFAULT_BAKE_LOSS_PCT = {
    "foam_cake": 14.0,
    "emulsion_cake": 12.0,
    "bread": 15.0,
    "pizza_flatbread": 20.0,
    "cookie_cracker": 10.0,
    "pastry_griddle": 14.0,
}


@dataclass
class Finding:
    severity: str  # CRITICAL, WARN, INFO
    code: str
    title: str
    detail: str
    confidence: str  # HIGH (physical law/mass balance), MEDIUM (literature range), EMPIRICAL (oven/kitchen sensitive)


def _normalize_ingredients(raw_ingredients: dict[str, float] | list[dict[str, Any]]) -> list[tuple[Ingredient, float]]:
    items: list[tuple[Ingredient, float]] = []
    if isinstance(raw_ingredients, dict):
        for k, g in raw_ingredients.items():
            grams = float(g)
            if grams < 0:
                raise ValueError(f"Negative weight for ingredient '{k}': {grams}")
            if grams == 0:
                continue
            items.append((resolve_ingredient(k), grams))
    elif isinstance(raw_ingredients, list):
        for entry in raw_ingredients:
            grams = float(entry["grams"])
            if grams < 0:
                raise ValueError(f"Negative weight for ingredient '{entry['id']}': {grams}")
            if grams == 0:
                continue
            items.append((resolve_ingredient(entry["id"]), grams))
    else:
        raise ValueError("ingredients must be a dict {key: grams} or list of {'id', 'grams'}.")

    if not items:
        raise ValueError("Formula must contain at least one ingredient with grams > 0.")
    return items


def compute_metrics(
    items: list[tuple[Ingredient, float]],
    archetype: str,
    process: dict[str, Any],
) -> dict[str, Any]:
    """Compute exact first-principles mass balance & physicochemical indices."""
    total_g = sum(g for _, g in items)
    dry_base_g = sum(g for ing, g in items if ing.is_dry_base)
    if dry_base_g <= 0:
        raise ValueError("Formula has 0 g of dry structural base (flours/starches/proteins).")

    damhert_g = sum(g for ing, g in items if ing.key in ("damhert_white", "damhert_brown"))
    gluten_flour_g = sum(g for ing, g in items if ing.is_gluten_containing)
    is_gluten_free = gluten_flour_g == 0.0

    # Mass components: distinguish free liquid water (baker's hydration & solvent)
    # from equilibrium bound moisture inside dry flours/starches (~9-14%).
    water_g = sum(g * ing.water_pct / 100.0 for ing, g in items if not ing.is_dry_base and ing.kind != "hydrocolloid")
    total_moisture_g = sum(g * ing.water_pct / 100.0 for ing, g in items)
    liquid_added_water_g = sum(
        g * ing.water_pct / 100.0
        for ing, g in items
        if ing.kind in ("liquid", "dairy", "acid")
    )
    starch_g = sum(g * ing.starch_pct / 100.0 for ing, g in items)
    total_protein_g = sum(g * ing.protein_pct / 100.0 for ing, g in items)
    dry_base_protein_g = sum(g * ing.protein_pct / 100.0 for ing, g in items if ing.is_dry_base)
    egg_g = sum(g for ing, g in items if ing.kind == "egg")
    egg_white_g = sum(g for ing, g in items if ing.key == "egg_white") + 0.65 * sum(
        g for ing, g in items if ing.key == "egg_whole"
    )
    egg_protein_g = sum(g * ing.protein_pct / 100.0 for ing, g in items if ing.kind == "egg")
    network_protein_eq_g = sum(
        (g * ing.protein_pct / 100.0) * ing.protein_network_factor for ing, g in items
    )

    fat_g = sum(g * ing.fat_pct / 100.0 for ing, g in items)
    solid_fat_g = sum(g * (ing.fat_pct / 100.0) * ing.solid_fat_frac for ing, g in items)
    liquid_oil_g = sum(g for ing, g in items if ing.kind == "fat" and ing.solid_fat_frac < 0.2)
    fiber_g = sum(g * ing.fiber_pct / 100.0 for ing, g in items)

    # Salt (NaCl equivalent; excluding baking powder sodium unless tracked separately)
    nacl_g = sum(
        g * ing.salt_pct / 100.0
        for ing, g in items
        if ing.kind != "leavener"
    )
    leavener_sodium_eq_g = sum(
        g * ing.salt_pct / 100.0
        for ing, g in items
        if ing.kind == "leavener"
    )
    added_salt_g = sum(g for ing, g in items if ing.key == "salt")

    # Sweeteners & Maillard reducing sugars
    sweetener_g = sum(g for ing, g in items if ing.kind == "sweetener")
    sucrose_eq_glass_g = sum(g * ing.glass_support_factor for ing, g in items if ing.kind == "sweetener")
    erythritol_g = sum(g for ing, g in items if ing.key == "erythritol")
    reducing_sugar_g = sum(g * ing.reducing_sugar_pct / 100.0 for ing, g in items)

    # Hydrocolloids (built-in Damhert guar + added pantry gums/psyllium)
    builtin_hydrocolloid_g = sum(
        g * ing.hydrocolloid_pct / 100.0 for ing, g in items if ing.kind == "flour_mix"
    )
    added_hydrocolloid_g = sum(
        g * ing.hydrocolloid_pct / 100.0 for ing, g in items if ing.kind == "hydrocolloid"
    )
    added_psyllium_g = sum(g for ing, g in items if ing.key == "psyllium_powder")
    added_hpmc_g = sum(g for ing, g in items if ing.key == "hpmc")
    added_xanthan_g = sum(g for ing, g in items if ing.key == "xanthan_gum")
    added_guar_g = sum(g for ing, g in items if ing.key == "guar_gum")
    total_hydrocolloid_g = builtin_hydrocolloid_g + added_hydrocolloid_g

    # Chemical & biological leaveners
    bp_g = sum(g for ing, g in items if ing.key == "baking_powder")
    soda_g = sum(g for ing, g in items if ing.key == "baking_soda")
    chem_leavener_eq_g = bp_g + 3.0 * soda_g
    yeast_idy_eq_g = (
        sum(g for ing, g in items if ing.key == "yeast_idy")
        + sum(g for ing, g in items if ing.key == "yeast_ady") / 1.25
        + sum(g for ing, g in items if ing.key == "yeast_fresh") / 3.0
    )

    # Weighted starch pasting temperature & peak viscosity (swelling/contraction driver)
    starch_pv_num = 0.0
    starch_pv_den = 0.0
    starch_tp_num = 0.0
    starch_tp_den = 0.0
    for ing, g in items:
        s_mass = g * ing.starch_pct / 100.0
        if s_mass > 0 and ing.peak_viscosity_cp is not None:
            starch_pv_num += s_mass * ing.peak_viscosity_cp
            starch_pv_den += s_mass
        if s_mass > 0 and ing.pasting_temp_c is not None:
            starch_tp_num += s_mass * ing.pasting_temp_c
            starch_tp_den += s_mass
    weighted_peak_viscosity_cp = (starch_pv_num / starch_pv_den) if starch_pv_den > 0 else 0.0
    weighted_pasting_temp_c = (starch_tp_num / starch_tp_den) if starch_tp_den > 0 else 0.0

    # Cold Water Absorption Capacity (WAC) demand vs available free water
    wac_demand_g = sum(g * ing.wac_g_per_g for ing, g in items)
    # Effective hydration: raw water minus extra WAC absorbed above a neutral baseline (0.80 g/g)
    extra_wac_g = wac_demand_g - (0.80 * dry_base_g)
    effective_free_water_g = water_g - extra_wac_g
    effective_hydration_pct = (effective_free_water_g / dry_base_g) * 100.0

    # Sweetener thermodynamics (raw at mix_temp_c and post-bake at 20 C)
    mix_temp_c = float(process.get("mix_temp_c", 22.0))
    bake_loss_pct = float(process.get("bake_moisture_loss_pct", DEFAULT_BAKE_LOSS_PCT[archetype]))
    water_lost_g = total_g * (bake_loss_pct / 100.0)
    post_bake_water_g = max(1.0, water_g - water_lost_g)

    # Erythritol solubility linear interpolation between 20 C (37) and 45 C (68) and 95 C (190)
    if mix_temp_c <= 20.0:
        ery_sol_mix = 37.0
    elif mix_temp_c <= 45.0:
        ery_sol_mix = 37.0 + (68.0 - 37.0) * ((mix_temp_c - 20.0) / 25.0)
    else:
        ery_sol_mix = 68.0 + (190.0 - 68.0) * min(1.0, (mix_temp_c - 45.0) / 50.0)

    ery_conc_raw = (erythritol_g / water_g * 100.0) if water_g > 0 else 0.0
    ery_conc_post_bake = (erythritol_g / post_bake_water_g * 100.0) if post_bake_water_g > 0 else 0.0
    ery_sat_ratio_mix = ery_conc_raw / ery_sol_mix if erythritol_g > 0 else 0.0
    ery_sat_ratio_post_20c = ery_conc_post_bake / 37.0 if erythritol_g > 0 else 0.0

    glass_index = (sucrose_eq_glass_g / sweetener_g) if sweetener_g > 0 else 0.0

    return {
        "total_g": round(total_g, 2),
        "dry_base_g": round(dry_base_g, 2),
        "dry_base_pct_of_total": round(dry_base_g / total_g * 100.0, 2),
        "damhert_g": round(damhert_g, 2),
        "damhert_share_of_dry_pct": round(damhert_g / dry_base_g * 100.0, 2),
        "is_gluten_free": is_gluten_free,
        "water_g": round(water_g, 2),
        "total_moisture_g": round(total_moisture_g, 2),
        "liquid_added_water_g": round(liquid_added_water_g, 2),
        "water_pct_of_total": round(water_g / total_g * 100.0, 2),
        "hydration_on_dry_pct": round(water_g / dry_base_g * 100.0, 2),
        "liquid_hydration_on_dry_pct": round(liquid_added_water_g / dry_base_g * 100.0, 2),
        "wac_demand_g": round(wac_demand_g, 2),
        "effective_hydration_pct": round(effective_hydration_pct, 2),
        "starch_g": round(starch_g, 2),
        "starch_pct_of_dry": round(starch_g / dry_base_g * 100.0, 2),
        "water_to_starch": round(water_g / starch_g, 3) if starch_g > 0 else 0.0,
        "weighted_pasting_temp_c": round(weighted_pasting_temp_c, 2),
        "weighted_peak_viscosity_cp": round(weighted_peak_viscosity_cp, 1),
        "total_protein_g": round(total_protein_g, 2),
        "dry_base_protein_g": round(dry_base_protein_g, 2),
        "dry_base_protein_pct": round(dry_base_protein_g / dry_base_g * 100.0, 2),
        "egg_g": round(egg_g, 2),
        "egg_pct_of_total": round(egg_g / total_g * 100.0, 2),
        "egg_white_g": round(egg_white_g, 2),
        "egg_protein_g": round(egg_protein_g, 2),
        "network_protein_eq_g": round(network_protein_eq_g, 2),
        "network_protein_to_water": round(network_protein_eq_g / water_g, 4) if water_g > 0 else 0.0,
        "fat_g": round(fat_g, 2),
        "fat_pct_of_total": round(fat_g / total_g * 100.0, 2),
        "fat_pct_of_dry": round(fat_g / dry_base_g * 100.0, 2),
        "solid_fat_frac_of_fat": round(solid_fat_g / fat_g, 3) if fat_g > 0 else 0.0,
        "liquid_oil_pct_of_total": round(liquid_oil_g / total_g * 100.0, 2),
        "fiber_pct_of_dry": round(fiber_g / dry_base_g * 100.0, 2),
        "nacl_g": round(nacl_g, 2),
        "added_salt_g": round(added_salt_g, 2),
        "nacl_pct_of_total": round(nacl_g / total_g * 100.0, 3),
        "nacl_pct_of_dry": round(nacl_g / dry_base_g * 100.0, 3),
        "leavener_sodium_eq_g": round(leavener_sodium_eq_g, 2),
        "sweetener_g": round(sweetener_g, 2),
        "sweetener_pct_of_total": round(sweetener_g / total_g * 100.0, 2),
        "glass_index": round(glass_index, 3),
        "erythritol_g": round(erythritol_g, 2),
        "erythritol_pct_of_total": round(erythritol_g / total_g * 100.0, 2),
        "ery_conc_raw_g_per_100g_w": round(ery_conc_raw, 1),
        "ery_conc_post_bake_g_per_100g_w": round(ery_conc_post_bake, 1),
        "ery_sat_ratio_mix": round(ery_sat_ratio_mix, 2),
        "ery_sat_ratio_post_20c": round(ery_sat_ratio_post_20c, 2),
        "reducing_sugar_pct_of_total": round(reducing_sugar_g / total_g * 100.0, 2),
        "builtin_hydrocolloid_pct_of_dry": round(builtin_hydrocolloid_g / dry_base_g * 100.0, 2),
        "added_hydrocolloid_pct_of_dry": round(added_hydrocolloid_g / dry_base_g * 100.0, 2),
        "total_hydrocolloid_pct_of_dry": round(total_hydrocolloid_g / dry_base_g * 100.0, 2),
        "added_psyllium_pct_of_dry": round(added_psyllium_g / dry_base_g * 100.0, 2),
        "added_hpmc_pct_of_dry": round(added_hpmc_g / dry_base_g * 100.0, 2),
        "added_xanthan_pct_of_dry": round(added_xanthan_g / dry_base_g * 100.0, 2),
        "added_guar_pct_of_dry": round(added_guar_g / dry_base_g * 100.0, 2),
        "chem_leavener_pct_of_dry": round(chem_leavener_eq_g / dry_base_g * 100.0, 2),
        "bp_pct_of_dry": round(bp_g / dry_base_g * 100.0, 2),
        "yeast_idy_eq_g": round(yeast_idy_eq_g, 3),
        "yeast_idy_pct_of_dry": round(yeast_idy_eq_g / dry_base_g * 100.0, 3),
        "bake_loss_pct_assumed": bake_loss_pct,
        "mix_temp_c": mix_temp_c,
    }


def _check_erythritol(m: dict[str, Any], findings: list[Finding], process: dict[str, Any]) -> float:
    risk = 0.0
    if m["erythritol_g"] <= 0:
        return risk
    if m["ery_sat_ratio_mix"] > 1.0:
        risk += 20.0
        findings.append(
            Finding(
                "CRITICAL",
                "ERY_UNDISSOLVED_MIX",
                "Erythritol exceeds solubility at mixing temperature",
                f"Concentration is {m['ery_conc_raw_g_per_100g_w']:.1f} g/100 g water at {m['mix_temp_c']:.0f} C "
                f"(saturation ratio {m['ery_sat_ratio_mix']:.2f}x). Undissolved crystals cut foam and leave gritty spots. "
                "Powder finely and warm liquid/eggs to 40-45 C or split into egg whites + warm yolk phase.",
                "HIGH",
            )
        )
    if m["erythritol_pct_of_total"] > 18.0:
        risk += 10.0
        findings.append(
            Finding(
                "WARN",
                "ERY_COOLING_EXCESS",
                "High erythritol share risks strong cooling sensation & grittiness",
                f"Erythritol is {m['erythritol_pct_of_total']:.1f}% of batter (>18% threshold). "
                "Consider capping <=16-17% and topping up sweetness with liquid stevia/allulose.",
                "MEDIUM",
            )
        )
    if m["ery_sat_ratio_post_20c"] > 1.35:
        risk += 8.0
        findings.append(
            Finding(
                "WARN",
                "ERY_POSTBAKE_RECRYST",
                "Post-bake erythritol supersaturation on cooling",
                f"Assuming {m['bake_loss_pct_assumed']:.0f}% bake moisture loss, room-temp concentration rises to "
                f"{m['ery_conc_post_bake_g_per_100g_w']:.1f} g/100 g water ({m['ery_sat_ratio_post_20c']:.2f}x of 20 C limit). "
                "Expect mild surface/crumb crystallization over 24-48 h; store airtight at room temp (never refrigerated).",
                "MEDIUM",
            )
        )
    elif m["ery_sat_ratio_post_20c"] > 1.05:
        findings.append(
            Finding(
                "INFO",
                "ERY_POSTBAKE_MILD",
                "Mild post-bake erythritol supersaturation",
                f"Post-bake concentration ~{m['ery_conc_post_bake_g_per_100g_w']:.1f} g/100 g water "
                f"({m['ery_sat_ratio_post_20c']:.2f}x of 20 C saturation). Wrap airtight once cool to limit recrystallization.",
                "EMPIRICAL",
            )
        )
    return risk


def _check_damhert_maillard_and_salt(
    m: dict[str, Any],
    findings: list[Finding],
    process: dict[str, Any],
    is_sweet: bool,
    high_heat_ok: bool = False,
) -> float:
    risk = 0.0
    if is_sweet:
        if m["added_salt_g"] > 0 and m["damhert_g"] > 0:
            risk += 10.0
            findings.append(
                Finding(
                    "WARN",
                    "SWEET_ADDED_SALT_DAMHERT",
                    "Added salt stacked on pre-salted Damhert mix in a sweet bake",
                    f"Damhert already supplies 1.6-1.8% salt; total NaCl is {m['nacl_pct_of_total']:.2f}% of batter. Omit added salt.",
                    "HIGH",
                )
            )
        if m["nacl_pct_of_total"] > 0.65:
            risk += 20.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "SWEET_SALT_HIGH",
                    "Excessive salt floor for a sweet baked good",
                    f"Total NaCl is {m['nacl_pct_of_total']:.2f}% of batter (target ~0.25-0.55% for sweet bakes). "
                    "Dilute Damhert 20-40% with unsalted flour/starch/nut meal.",
                    "HIGH",
                )
            )
    else:
        if m["nacl_pct_of_dry"] < 1.35:
            risk += 10.0
            findings.append(
                Finding(
                    "WARN",
                    "SAVORY_SALT_LOW",
                    "Low savory salt level after heavy dilution",
                    f"Total NaCl is {m['nacl_pct_of_dry']:.2f}% of dry base (savory target 1.6-2.1%). Add salt to compensate for unsalted flours.",
                    "HIGH",
                )
            )
        elif m["nacl_pct_of_dry"] > 2.4:
            risk += 10.0
            findings.append(
                Finding(
                    "WARN",
                    "SAVORY_SALT_HIGH",
                    "High savory salt level",
                    f"Total NaCl is {m['nacl_pct_of_dry']:.2f}% of dry base (>2.4% can slow yeast and taste overly salty).",
                    "HIGH",
                )
            )

    oven_temp = float(process.get("oven_temp_c", 0.0))
    oven_mode = str(process.get("oven_mode", "static")).lower()
    if m["damhert_g"] > 0 and not high_heat_ok:
        if oven_mode == "convection":
            risk += 8.0
            findings.append(
                Finding(
                    "WARN",
                    "DAMHERT_CONVECTION",
                    "Convection heat on starch-heavy Damhert bake",
                    "Damhert's dextrose + skimmed milk powder brown rapidly and pure wheat starch dries fast; prefer static top/bottom heat.",
                    "MEDIUM",
                )
            )
        if oven_temp > 175.0:
            risk += 8.0
            findings.append(
                Finding(
                    "WARN",
                    "DAMHERT_OVEN_HOT",
                    f"Oven temp ({oven_temp:.0f} C) high for Damhert sweet bake",
                    "Dextrose + skimmed milk powder accelerate Maillard crust darkening before interior sets; target 160-175 C static and foil-tent mid-bake.",
                    "MEDIUM",
                )
            )
    return risk


def _eval_foam_cake(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Foam Cakes (Sponge / Genoise / Chiffon)."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    method = str(process.get("method", "whole_egg_foam")).lower()
    pan_greased = bool(process.get("pan_sides_greased", False))
    cool_inverted = bool(process.get("cool_inverted", True))

    # 1. Structural skeleton check (when lacking gluten AND/OR lacking sucrose glass)
    low_glass = m["glass_index"] < 0.50
    needs_reinforced_scaffold = m["is_gluten_free"] and low_glass

    # Dry solids floor
    min_dry_pct = 27.0 if needs_reinforced_scaffold else (25.0 if m["is_gluten_free"] else 23.0)
    if m["dry_base_pct_of_total"] < min_dry_pct - 1.5:
        risk += 28.0
        findings.append(
            Finding(
                "CRITICAL",
                "FOAM_DRY_SOLIDS_LOW",
                "Dry structural solids too low (souffle collapse zone)",
                f"Dry base is only {m['dry_base_pct_of_total']:.1f}% of batter (need >={min_dry_pct:.0f}% for "
                f"{'GF + low-glass-sweetener' if needs_reinforced_scaffold else 'this'} sponge). "
                "Cell walls are too dilute to resist cooling steam-condensation vacuum.",
                "HIGH",
            )
        )
    elif m["dry_base_pct_of_total"] < min_dry_pct:
        risk += 12.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_DRY_SOLIDS_BORDERLINE",
                "Dry structural solids near lower stability margin",
                f"Dry base is {m['dry_base_pct_of_total']:.1f}% of batter (recommended >={min_dry_pct:.0f}%).",
                "MEDIUM",
            )
        )

    # Non-egg / flour structural protein check
    if needs_reinforced_scaffold:
        if m["dry_base_protein_pct"] < 5.0:
            risk += 26.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "FOAM_ZERO_SCAFFOLD_PROTEIN",
                    "Critically low dry-base protein without gluten or sucrose glass",
                    f"Dry-base protein is only {m['dry_base_protein_pct']:.1f}% (and glass support={m['glass_index']:.2f}). "
                    "Without gluten or amorphous sucrose glass, egg foam + pure starch collapses on cooling. "
                    "Raise dry-base protein to >=8-12% (e.g., rice flour + 8-12% whey protein isolate or egg white powder).",
                    "HIGH",
                )
            )
        elif m["dry_base_protein_pct"] < 8.5:
            risk += 10.0
            findings.append(
                Finding(
                    "WARN",
                    "FOAM_PROTEIN_MODERATE",
                    "Moderate dry-base protein for sugar-free GF sponge",
                    f"Dry-base protein is {m['dry_base_protein_pct']:.1f}%. Adding heat-setting protein (WPI/albumin) toward 10-13% increases safety margin.",
                    "MEDIUM",
                )
            )

    # Network protein to water ratio (universal foam wall setting)
    if m["network_protein_to_water"] < 0.14:
        risk += 18.0
        findings.append(
            Finding(
                "CRITICAL",
                "FOAM_NET_PROT_WATER_LOW",
                "Weak coagulable protein-to-water ratio",
                f"Network protein eq / water is {m['network_protein_to_water']:.3f} (<0.14). "
                "Excess free water softens coagulated cell walls during cooling.",
                "HIGH",
            )
        )
    elif m["network_protein_to_water"] < 0.17 and needs_reinforced_scaffold:
        risk += 8.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_NET_PROT_WATER_TIGHT",
                "Tight protein-to-water ratio for sugar-free GF sponge",
                f"Network protein eq / water is {m['network_protein_to_water']:.3f} (target >=0.18 when sucrose glass is absent).",
                "MEDIUM",
            )
        )

    # 2. High-swelling closed-cell starch contraction (e.g. potato starch 12,143 cP)
    if m["weighted_peak_viscosity_cp"] > 7200.0 and m["is_gluten_free"]:
        risk += 24.0
        findings.append(
            Finding(
                "CRITICAL",
                "FOAM_STARCH_GEL_CONTRACTION",
                "High-swelling starch gel contraction risk",
                f"Weighted starch peak viscosity is {m['weighted_peak_viscosity_cp']:.0f} cP (>7,200 cP, e.g., high potato/tapioca starch). "
                "High-swelling pure starch forms elastic closed-cell gel walls that inflate with steam and contract sharply in all 3 dimensions on cooling. "
                "Replace potato starch with lower-swelling rice flour (~3,082 cP) or cornstarch (~4,988 cP).",
                "HIGH",
            )
        )
    elif m["weighted_peak_viscosity_cp"] > 5600.0 and needs_reinforced_scaffold:
        risk += 10.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_STARCH_SWELL_HIGH",
                "Elevated starch swelling viscosity in low-glass GF foam",
                f"Weighted starch peak viscosity is {m['weighted_peak_viscosity_cp']:.0f} cP. Diluting wheat/potato starch with fine rice flour reduces cooling contraction.",
                "MEDIUM",
            )
        )

    # 3. Hydration & over-expansion check
    max_hydr = 148.0 if needs_reinforced_scaffold else 160.0
    if m["hydration_on_dry_pct"] > max_hydr:
        risk += 18.0
        findings.append(
            Finding(
                "CRITICAL",
                "FOAM_OVERHYDRATED",
                "Excessive water-to-dry ratio (steam-balloon risk)",
                f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base (>{max_hydr:.0f}%). "
                "High steam volume inflates the cake in the oven and creates strong condensing vacuum during cooldown.",
                "HIGH",
            )
        )
    elif m["hydration_on_dry_pct"] > max_hydr - 12.0:
        risk += 6.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_HYDRATION_UPPER",
                "Hydration near upper limit for sponge stability",
                f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base; ensure full baking to 95-97 C internal to vent excess steam.",
                "MEDIUM",
            )
        )

    # Over-leavening on top of full egg foam
    if m["chem_leavener_pct_of_dry"] > 2.2:
        sev = "CRITICAL" if m["is_gluten_free"] else "WARN"
        risk += 18.0 if sev == "CRITICAL" else 8.0
        findings.append(
            Finding(
                sev,
                "FOAM_OVERLEAVENED",
                "Excessive chemical leavening stacked on whipped egg foam",
                f"Chemical leavener is {m['chem_leavener_pct_of_dry']:.2f}% of dry base (>2.2%). "
                "In a foam cake, excessive CO2 over-stretches thin egg-starch walls before setting, causing post-oven collapse. Cap <=1.5%.",
                "HIGH",
            )
        )

    # Excess liquid oil destabilizing foam walls
    if m["liquid_oil_pct_of_total"] > 4.5 and method == "whole_egg_foam":
        risk += 8.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_OIL_HIGH",
                "Liquid oil weakens whole-egg foam walls",
                f"Added liquid oil is {m['liquid_oil_pct_of_total']:.1f}% of batter (>4.5%). Keep oil <=3-4% in sponges or use separated-egg chiffon method.",
                "MEDIUM",
            )
        )

    # 4. Pan boundary & cooling physics
    if needs_reinforced_scaffold or (m["is_gluten_free"] and m["dry_base_protein_pct"] < 10.0):
        if pan_greased:
            risk += 20.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "FOAM_PAN_GREASED",
                    "Greased pan sides cause horizontal shrinkage",
                    "Without gluten + sucrose glass, a sponge MUST cling to bare, ungreased metal pan walls (parchment on bottom only). "
                    "Greased sides allow cooling vacuum to pull the cake violently inward horizontally.",
                    "HIGH",
                )
            )
        if not cool_inverted:
            risk += 16.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "FOAM_NOT_INVERTED",
                    "Right-side-up / warm unmolding causes vertical collapse",
                    "Invert the pan immediately after baking and cool 100% upside down in the pan so gravity stretches rather than compresses the setting starch-protein walls.",
                    "HIGH",
                )
            )

    # 5. Guar-gum clumping risk in whole-egg foam
    if m["damhert_g"] > 0 and method == "whole_egg_foam":
        risk += 6.0
        findings.append(
            Finding(
                "WARN",
                "FOAM_GUAR_CLUMP_RISK",
                "Guar-gum 'fish-eye' clumping risk when folding dry Damhert into foam",
                "Damhert's built-in guar gum hydrates instantly on contact with warm egg foam and seals around dry starch pockets. "
                "Prefer separated-egg chiffon method (whisk all dry powders thoroughly into yolk+liquid paste before folding meringue) or sift in 5-6 tiny additions.",
                "MEDIUM",
            )
        )

    risk += _check_erythritol(m, findings, process)
    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=True)

    premortem.extend([
        "Pulling the cake early based on crust color or a moist-starch 'clean' skewer before internal temp hits 95-97 C (residual steam causes cooling collapse).",
        "Under-whipped or over-whipped egg whites (stiff dry peaks tear during folding; weak foam loses volume).",
    ])
    if m["erythritol_g"] > 0:
        premortem.append(
            "Erythritol has zero amorphous glass structure and low 20 C solubility; oven-to-oven variance can still affect final springiness and cold mouthfeel (recommend a 1-egg tall ramekin test first)."
        )
    if m["damhert_g"] > 0:
        premortem.append(
            "Damhert dextrose/skimmed milk powder (+ WPI if used) accelerates top browning around min 20-25; foil-tent loosely rather than pulling early."
        )

    return findings, min(100.0, risk), premortem


def _eval_emulsion_cake(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Emulsion / Batter Cakes (Plumcake, Muffin, Butter/Oil Cake)."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    # Hydration balance (medium-high emulsified batter)
    if m["hydration_on_dry_pct"] < 95.0:
        risk += 14.0
        findings.append(
            Finding(
                "WARN",
                "EMULSION_DRY_BATTER",
                "Low batter hydration risks dry, crumbly GF cake",
                f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base (<95%). Emulsified GF cakes typically need 105-160% total water (including eggs/dairy).",
                "MEDIUM",
            )
        )
    elif m["hydration_on_dry_pct"] > 185.0:
        risk += 22.0
        findings.append(
            Finding(
                "CRITICAL",
                "EMULSION_OVERHYDRATED",
                "Excessively wet batter risks gummy bottom & center sink",
                f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base (>185%). Reduce liquid or increase flour/nut-meal solids.",
                "HIGH",
            )
        )

    # Fat coating for tenderness & anti-retrogradation
    if m["fat_pct_of_dry"] < 20.0:
        risk += 12.0
        findings.append(
            Finding(
                "WARN",
                "EMULSION_LOW_FAT",
                "Low fat content accelerates GF starch staling",
                f"Total fat is {m['fat_pct_of_dry']:.1f}% of dry base (<20%). Target 25-55% fat on dry base for tender multi-day crumb.",
                "MEDIUM",
            )
        )
    elif m["fat_pct_of_dry"] > 65.0:
        risk += 14.0
        findings.append(
            Finding(
                "WARN",
                "EMULSION_HIGH_FAT",
                "High fat weakens starch-egg matrix",
                f"Total fat is {m['fat_pct_of_dry']:.1f}% of dry base (>65%); risk of greasy dense band or mid-bake collapse.",
                "MEDIUM",
            )
        )

    # Chemical leavening window
    if m["chem_leavener_pct_of_dry"] > 4.8:
        risk += 20.0
        findings.append(
            Finding(
                "CRITICAL",
                "EMULSION_OVERLEAVENED",
                "Excess chemical leavening causes dome burst & center sink",
                f"Leavener equivalent is {m['chem_leavener_pct_of_dry']:.2f}% of dry base (>4.8%). Keep baking powder <=3.5% (or <=4.2% incl. balanced soda).",
                "HIGH",
            )
        )
    elif m["chem_leavener_pct_of_dry"] < 1.5 and m["egg_pct_of_total"] < 30.0:
        risk += 12.0
        findings.append(
            Finding(
                "WARN",
                "EMULSION_UNDERLEAVENED",
                "Low chemical leavening for an emulsion cake",
                f"Leavener equivalent is {m['chem_leavener_pct_of_dry']:.2f}% of dry base; crumb may bake dense.",
                "MEDIUM",
            )
        )

    # Built-in guar stacking check
    if m["damhert_g"] > 0 and m["added_hydrocolloid_pct_of_dry"] > 0.3:
        risk += 20.0
        findings.append(
            Finding(
                "CRITICAL",
                "CAKE_GUM_STACKING",
                "Extra hydrocolloids stacked on Damhert's built-in guar gum",
                f"Added hydrocolloids ({m['added_hydrocolloid_pct_of_dry']:.2f}%) + Damhert guar yield {m['total_hydrocolloid_pct_of_dry']:.2f}% total gum -> gummy/rubbery crumb.",
                "HIGH",
            )
        )
    if m["damhert_share_of_dry_pct"] > 90.0:
        risk += 8.0
        findings.append(
            Finding(
                "WARN",
                "CAKE_UNDILUTED_DAMHERT",
                "Undiluted Damhert White/Brown in sweet cake",
                f"Damhert is {m['damhert_share_of_dry_pct']:.0f}% of dry base. Diluting 15-35% with almond/rice flour or cocoa improves tenderness and softens salt/guar.",
                "MEDIUM",
            )
        )

    risk += _check_erythritol(m, findings, process)
    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=True)

    premortem.extend([
        "Skipping a 10-15 min hydration rest in the pan can cause starch settling and a gummy bottom layer.",
        "Opening the oven before minute 25-30 or pulling before 94-96 C internal temp can sink the center.",
    ])
    return findings, min(100.0, risk), premortem


def _eval_bread(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Yeasted GF Bread & Focaccia."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    style = str(process.get("style", "pan_loaf")).lower()  # pan_loaf or free_form

    # WAC-adjusted effective hydration
    if m["is_gluten_free"]:
        low_eff = 70.0 if style == "free_form" else 76.0
        high_eff = 95.0 if style == "free_form" else 108.0
        if m["effective_hydration_pct"] < low_eff:
            risk += 22.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "BREAD_UNDERHYDRATED",
                    "WAC-adjusted hydration too low for GF bread expansion",
                    f"Raw hydration is {m['hydration_on_dry_pct']:.1f}%, but after flour/fiber/gum WAC demand "
                    f"effective hydration is only {m['effective_hydration_pct']:.1f}% (target {low_eff:.0f}-{high_eff:.0f}%). "
                    "Stiff GF dough restricts gas expansion and bakes dense/crumbly.",
                    "HIGH",
                )
            )
        elif m["effective_hydration_pct"] > high_eff:
            risk += 20.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "BREAD_OVERHYDRATED",
                    "Excessive effective hydration risks cavern collapse & gummy core",
                    f"Effective hydration is {m['effective_hydration_pct']:.1f}% (>{high_eff:.0f}%). Add structural fiber/psyllium/HPMC or reduce water.",
                    "HIGH",
                )
            )

    # Hydrocolloid ceiling & synergy
    if m["damhert_g"] > 0 and (m["added_xanthan_pct_of_dry"] > 0.5 or m["added_guar_pct_of_dry"] > 0.3):
        risk += 22.0
        findings.append(
            Finding(
                "CRITICAL",
                "BREAD_GUM_OVERDOSE",
                "Excess xanthan/guar stacked on Damhert's built-in guar",
                f"Added xanthan ({m['added_xanthan_pct_of_dry']:.2f}%) + guar ({m['added_guar_pct_of_dry']:.2f}%) "
                "synergize strongly with Damhert's guar, causing overly rigid/gummy crumb. Prefer HPMC (0.5-1.5%) or psyllium (1.5-2.5%) when shaping is needed.",
                "HIGH",
            )
        )
    if m["added_psyllium_pct_of_dry"] > 3.5:
        risk += 16.0
        findings.append(
            Finding(
                "WARN",
                "BREAD_PSYLLIUM_HIGH",
                "High psyllium dose risks gummy, overly moist interior",
                f"Psyllium is {m['added_psyllium_pct_of_dry']:.2f}% of dry base (recommended 1.5-2.5% on Damhert).",
                "MEDIUM",
            )
        )
    if style == "free_form" and m["is_gluten_free"] and (m["added_psyllium_pct_of_dry"] + m["added_hpmc_pct_of_dry"]) < 1.0:
        risk += 14.0
        findings.append(
            Finding(
                "WARN",
                "BREAD_FREEFORM_NO_BINDER",
                "Free-form GF loaf lacks shaping binder (psyllium/HPMC)",
                "Damhert's built-in guar is tuned for pan loaves; free-form boules/batards usually need 1.5-2.5% psyllium or 0.5-1.5% HPMC to hold shape.",
                "MEDIUM",
            )
        )

    # Anti-staling support (pure-starch Damhert retrogrades rapidly without fat or protein)
    if m["damhert_g"] > 0 and m["fat_pct_of_dry"] < 2.0 and m["total_protein_g"] / m["dry_base_g"] * 100.0 < 3.5:
        risk += 6.0
        findings.append(
            Finding(
                "INFO",
                "BREAD_FAST_STALING",
                "Lean pure-starch bread will stale rapidly within 24 h",
                "Consider 3-5% oil/olive oil and/or 5-10% non-gluten protein (egg, dairy, legume, or WPI) to retard amylopectin retrogradation.",
                "MEDIUM",
            )
        )

    # Yeast / Proofing integration via yeast_calc.py
    if m["yeast_idy_eq_g"] > 0:
        proof_temp = float(process.get("proofing_temp_c", 22.0))
        target_hours = process.get("proofing_hours")
        try:
            y_res = yeast_calc.calculate_proofing_time(
                total_weight_g=m["dry_base_g"] + m["water_g"],
                hydration_pct=m["hydration_on_dry_pct"],
                yeast_g=m["yeast_idy_eq_g"],
                temp_c=proof_temp,
                yeast_type="idy",
            )
            for w in y_res["warnings"]:
                risk += 14.0
                findings.append(
                    Finding("WARN", "BREAD_YEAST_CALC", "Fermentation / proofing warning", w, "HIGH")
                )
            if target_hours is not None:
                ratio = float(target_hours) / y_res["hours"]
                if ratio > 1.35:
                    risk += 18.0
                    findings.append(
                        Finding(
                            "CRITICAL",
                            "BREAD_OVERPROOF_RISK",
                            "Planned proofing time exceeds yeast model (GF collapse risk)",
                            f"Planned {float(target_hours):.1f} h at {proof_temp:.0f} C vs estimated {y_res['hours']:.1f} h "
                            f"for {m['yeast_idy_pct_of_dry']:.2f}% IDY. Over-proofing collapses GF gas cells.",
                            "HIGH",
                        )
                    )
                elif ratio < 0.65:
                    risk += 10.0
                    findings.append(
                        Finding(
                            "WARN",
                            "BREAD_UNDERPROOF_RISK",
                            "Planned proofing time shorter than yeast model",
                            f"Planned {float(target_hours):.1f} h vs estimated {y_res['hours']:.1f} h; loaf may under-rise and crack.",
                            "MEDIUM",
                        )
                    )
        except ValueError as exc:
            findings.append(Finding("INFO", "BREAD_YEAST_SKIP", "Yeast calc skipped", str(exc), "HIGH"))

    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=False, high_heat_ok=True)

    premortem.extend([
        "Slicing before complete cooling (pure wheat starch finishes retrograding/setting during cooldown; warm slicing turns crumb gummy).",
        "Pulling before internal temperature reaches 96-98 C causes central collapse.",
    ])
    return findings, min(100.0, risk), premortem


def _eval_pizza_flatbread(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Pizza, Focaccia & Rollable Flatbreads."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    style = str(process.get("style", "pizza_thin")).lower()  # pizza_thin, pizza_soft, flatbread_unleavened
    oven_temp = float(process.get("oven_temp_c", 280.0))

    # WAC-adjusted extensibility hydration window
    if style == "flatbread_unleavened":
        low_eff, high_eff = 48.0, 68.0
    elif style == "pizza_soft":
        low_eff, high_eff = 66.0, 86.0
    else:  # pizza_thin (e.g. Tonda Romana / crispy stone pizza)
        low_eff, high_eff = 55.0, 74.0

    if m["effective_hydration_pct"] < low_eff:
        risk += 20.0
        findings.append(
            Finding(
                "CRITICAL",
                "PIZZA_UNDERHYDRATED",
                "Dough too stiff/dry for rolling or stretching without edge cracking",
                f"Raw hydration {m['hydration_on_dry_pct']:.1f}%, WAC-adjusted effective hydration {m['effective_hydration_pct']:.1f}% "
                f"(target {low_eff:.0f}-{high_eff:.0f}% for {style}).",
                "HIGH",
            )
        )
    elif m["effective_hydration_pct"] > high_eff:
        risk += 18.0
        findings.append(
            Finding(
                "WARN",
                "PIZZA_OVERHYDRATED",
                "Effective hydration above hand-stretchable/rollable window",
                f"Effective hydration {m['effective_hydration_pct']:.1f}% (>{high_eff:.0f}% for {style}); dough will behave like pourable batter and stick to peel.",
                "HIGH",
            )
        )

    # Psyllium gumminess threshold (Gupta et al. 2014 in local literature archive)
    if m["added_psyllium_pct_of_dry"] >= 5.0:
        risk += 28.0
        findings.append(
            Finding(
                "CRITICAL",
                "PIZZA_PSYLLIUM_GUMMY",
                "Psyllium exceeds literature gumminess/hardness threshold (>=5%)",
                f"Psyllium is {m['added_psyllium_pct_of_dry']:.2f}% of dry base. Literature (Gupta et al. 2014) shows >=5% psyllium severely degrades sheeting, spread, and produces gummy/hard pizza bases. Keep within 1.5-3.5%.",
                "HIGH",
            )
        )
    elif m["added_psyllium_pct_of_dry"] > 3.8:
        risk += 12.0
        findings.append(
            Finding(
                "WARN",
                "PIZZA_PSYLLIUM_UPPER",
                "Psyllium near upper threshold for pizza",
                f"Psyllium is {m['added_psyllium_pct_of_dry']:.2f}% of dry base (optimal Damhert pizza window: 1.5-3.5%).",
                "MEDIUM",
            )
        )

    # Oil plasticization check
    if m["fat_pct_of_dry"] < 2.0:
        risk += 8.0
        findings.append(
            Finding(
                "WARN",
                "PIZZA_LOW_OIL",
                "Low lipid plasticization for GF pizza/flatbread",
                f"Fat is {m['fat_pct_of_dry']:.1f}% of dry base; 3-6% olive oil greatly improves sheeting, non-stick handling, and tender crispness.",
                "MEDIUM",
            )
        )

    # High-heat Damhert Maillard / charring warning
    if m["damhert_g"] > 0 and oven_temp >= 300.0:
        sev = "WARN" if oven_temp < 420.0 else "CRITICAL"
        risk += 10.0 if sev == "WARN" else 18.0
        findings.append(
            Finding(
                sev,
                "PIZZA_DAMHERT_CHAR",
                f"High charring speed at {oven_temp:.0f} C due to Damhert dextrose & milk powder",
                "Damhert White/Brown contains dextrose and skimmed milk powder, which char much faster than plain wheat flour at >=300-500 C. "
                "Lower dome heat slightly, rotate early, or dilute with unsweetened GF starch/flour.",
                "HIGH",
            )
        )

    # Yeast check if yeasted
    if m["yeast_idy_eq_g"] > 0:
        proof_temp = float(process.get("proofing_temp_c", 22.0))
        target_hours = process.get("proofing_hours")
        try:
            y_res = yeast_calc.calculate_proofing_time(
                total_weight_g=m["dry_base_g"] + m["water_g"],
                hydration_pct=m["hydration_on_dry_pct"],
                yeast_g=m["yeast_idy_eq_g"],
                temp_c=proof_temp,
                yeast_type="idy",
            )
            for w in y_res["warnings"]:
                risk += 12.0
                findings.append(Finding("WARN", "PIZZA_YEAST_CALC", "Fermentation warning", w, "HIGH"))
            if target_hours is not None and float(target_hours) / y_res["hours"] > 1.4:
                risk += 16.0
                findings.append(
                    Finding(
                        "WARN",
                        "PIZZA_OVERPROOF",
                        "Pizza dough proofing time exceeds yeast estimate",
                        f"Planned {float(target_hours):.1f} h vs estimated {y_res['hours']:.1f} h at {proof_temp:.0f} C; GF rim may collapse instead of blistering.",
                        "MEDIUM",
                    )
                )
        except ValueError:
            pass

    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=False, high_heat_ok=True)

    premortem.extend([
        "Insufficient hydration rest (10-15 min) before shaping leaves psyllium under-gelled and dough sticky.",
        "Wet toppings on an under-preheated stone cause a soggy center before the starch crust sets.",
    ])
    return findings, min(100.0, risk), premortem


def _eval_cookie_cracker(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Cookies, Biscuits, Frolla & Crackers."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    style = str(process.get("style", "cookie_crisp")).lower()  # cookie_crisp, cracker
    is_sweet = style != "cracker"

    # Strict ZERO extra hydrocolloid ceiling on top of Damhert
    if m["damhert_g"] > 0 and m["added_hydrocolloid_pct_of_dry"] > 0.1:
        risk += 30.0
        findings.append(
            Finding(
                "CRITICAL",
                "COOKIE_EXTRA_GUM",
                "Supplemental hydrocolloids ruin spread & snap on Damhert",
                f"Added {m['added_hydrocolloid_pct_of_dry']:.2f}% gum on top of Damhert's built-in guar. "
                "Even >0.1-0.2% excess gum severely restricts cookie spread and creates tough/rubbery bite.",
                "HIGH",
            )
        )

    # Hydration ceiling (must stay low-moisture for crispness & low aw)
    max_water_dry = 38.0 if is_sweet else 62.0
    if m["hydration_on_dry_pct"] > max_water_dry:
        risk += 24.0
        findings.append(
            Finding(
                "CRITICAL",
                "COOKIE_EXCESS_WATER",
                "Moisture too high for crisp cookie/cracker snap",
                f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base (>{max_water_dry:.0f}%). "
                "High water causes cakey/bready chew and loses crisp snap.",
                "HIGH",
            )
        )

    # Fat coating & spread control
    min_fat = 28.0 if is_sweet else 14.0
    if m["fat_pct_of_dry"] < min_fat:
        risk += 18.0
        findings.append(
            Finding(
                "CRITICAL",
                "COOKIE_LOW_FAT",
                "Insufficient fat to coat wheat starch granules",
                f"Fat is {m['fat_pct_of_dry']:.1f}% of dry base (<{min_fat:.0f}%). Pure wheat starch bakes rock-hard and glassy without adequate lipid coating (target 30-50% for cookies).",
                "HIGH",
            )
        )
    elif m["fat_pct_of_dry"] > 62.0:
        risk += 14.0
        findings.append(
            Finding(
                "WARN",
                "COOKIE_EXCESS_FAT",
                "Very high fat risks excessive spread & greasy slump",
                f"Fat is {m['fat_pct_of_dry']:.1f}% of dry base (>62%); chill dough thoroughly before baking.",
                "MEDIUM",
            )
        )

    # Damhert dilution for sweet biscuits
    if is_sweet and m["damhert_share_of_dry_pct"] > 85.0:
        risk += 12.0
        findings.append(
            Finding(
                "WARN",
                "COOKIE_UNDILUTED_DAMHERT",
                "High Damhert share concentrates salt & guar in sweet cookies",
                f"Damhert is {m['damhert_share_of_dry_pct']:.0f}% of dry base. Dilute 20-40% with fine rice, almond, oat, or chestnut flour for cleaner sweetness and crisp snap.",
                "MEDIUM",
            )
        )

    risk += _check_erythritol(m, findings, process)
    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=is_sweet)

    premortem.extend([
        "Skipping dough chilling (30-60 min) causes uneven spread and fragile edges.",
        "Over-baking Damhert cookies to dark brown scorches dextrose/milk powder; pull when edges barely turn golden and let crisp on the hot tray for 5 min.",
    ])
    return findings, min(100.0, risk), premortem


def _eval_pastry_griddle(m: dict[str, Any], process: dict[str, Any]) -> tuple[list[Finding], float, list[str]]:
    """Isolated first-principles physics for Shortcrust, Choux & Griddle Goods."""
    findings: list[Finding] = []
    premortem: list[str] = []
    risk = 0.0

    style = str(process.get("style", "griddle_pancake")).lower()  # shortcrust, choux, griddle_pancake, griddle_waffle
    is_sweet = bool(process.get("is_sweet", style != "choux"))

    if style == "shortcrust":
        if m["fat_pct_of_dry"] < 42.0:
            risk += 18.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "SHORTCRUST_LOW_FAT",
                    "Insufficient cold fat for tender flaky shortcrust",
                    f"Fat is {m['fat_pct_of_dry']:.1f}% of dry base (target 45-60% cold butter).",
                    "HIGH",
                )
            )
        if m["solid_fat_frac_of_fat"] < 0.65:
            risk += 12.0
            findings.append(
                Finding(
                    "WARN",
                    "SHORTCRUST_SOFT_FAT",
                    "Low solid-fat fraction reduces shortcrust plasticity",
                    f"Solid fat fraction is {m['solid_fat_frac_of_fat']:.2f}; cold solid butter gives cleaner sheeting and flake.",
                    "MEDIUM",
                )
            )
        if m["damhert_g"] > 0 and m["added_hydrocolloid_pct_of_dry"] > 0.1:
            risk += 24.0
            findings.append(
                Finding(
                    "CRITICAL",
                    "SHORTCRUST_EXTRA_GUM",
                    "Extra gum makes shortcrust tough and gummy",
                    "Omit all extra gums on Damhert shortcrust.",
                    "HIGH",
                )
            )
        if m["hydration_on_dry_pct"] > 38.0:
            risk += 18.0
            findings.append(
                Finding(
                    "WARN",
                    "SHORTCRUST_WET",
                    "High hydration toughens shortcrust and causes shrinkage",
                    f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base; use minimal ice-cold water/yolk just to cohere.",
                    "HIGH",
                )
            )
    elif style == "choux":
        if not (130.0 <= m["hydration_on_dry_pct"] <= 230.0):
            risk += 16.0
            findings.append(
                Finding(
                    "WARN",
                    "CHOUX_HYDRATION",
                    "Choux total hydration (panade + eggs) outside typical puff window",
                    f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base (typical choux 145-210%). Adjust egg incorporation to glossy V-ribbon.",
                    "MEDIUM",
                )
            )
    else:  # griddle_pancake / griddle_waffle / crepe
        if m["hydration_on_dry_pct"] < 110.0:
            risk += 16.0
            findings.append(
                Finding(
                    "WARN",
                    "GRIDDLE_THICK",
                    "Batter may thicken excessively after 10-15 min guar rest",
                    f"Total water is {m['hydration_on_dry_pct']:.1f}% of dry base; plan to thin with 10-20% liquid after rest if needed.",
                    "MEDIUM",
                )
            )
        if m["damhert_g"] > 0 and m["added_hydrocolloid_pct_of_dry"] > 0.1:
            risk += 16.0
            findings.append(
                Finding(
                    "WARN",
                    "GRIDDLE_EXTRA_GUM",
                    "Extra gums make pancakes/waffles pasty",
                    "Damhert's built-in guar is already sufficient for griddle batters.",
                    "HIGH",
                )
            )

    risk += _check_erythritol(m, findings, process)
    risk += _check_damhert_maillard_and_salt(m, findings, process, is_sweet=is_sweet, high_heat_ok=(style != "shortcrust"))

    premortem.append("Calibrate heat carefully: Damhert dextrose and milk powder brown faster on hot pans/ovens than wheat flour.")
    return findings, min(100.0, risk), premortem


def _evaluate_once(
    spec: dict[str, Any],
) -> tuple[dict[str, Any], list[Finding], float, list[str]]:
    archetype = str(spec["archetype"]).strip().lower()
    if archetype not in ARCHETYPES:
        raise ValueError(f"Unsupported archetype '{archetype}'. Choose from: {', '.join(ARCHETYPES)}.")

    items = _normalize_ingredients(spec["ingredients"])
    process = dict(spec.get("process") or {})
    metrics = compute_metrics(items, archetype, process)

    if archetype == "foam_cake":
        findings, risk, premortem = _eval_foam_cake(metrics, process)
    elif archetype == "emulsion_cake":
        findings, risk, premortem = _eval_emulsion_cake(metrics, process)
    elif archetype == "bread":
        findings, risk, premortem = _eval_bread(metrics, process)
    elif archetype == "pizza_flatbread":
        findings, risk, premortem = _eval_pizza_flatbread(metrics, process)
    elif archetype == "cookie_cracker":
        findings, risk, premortem = _eval_cookie_cracker(metrics, process)
    else:
        findings, risk, premortem = _eval_pastry_griddle(metrics, process)

    return metrics, findings, risk, premortem


def _verdict_from(findings: list[Finding], risk: float) -> str:
    if any(f.severity == "CRITICAL" for f in findings) or risk >= 40.0:
        return "FAIL"
    if any(f.severity == "WARN" for f in findings) or risk >= 15.0:
        return "WARN"
    return "PASS"


def simulate_recipe(spec: dict[str, Any]) -> dict[str, Any]:
    """Run first-principles simulation + real-world sensitivity sweep."""
    metrics, findings, risk, premortem = _evaluate_once(spec)
    verdict = _verdict_from(findings, risk)

    # Sensitivity sweep: perturb liquid/egg hydration ±10%, bake moisture loss ±20%, oven temp +10 C
    scenarios: list[dict[str, Any]] = []
    base_process = dict(spec.get("process") or {})
    archetype = str(spec["archetype"]).strip().lower()
    base_loss = float(base_process.get("bake_moisture_loss_pct", DEFAULT_BAKE_LOSS_PCT[archetype]))

    perturbation_defs = [
        ("wet_eggs_plus_10pct", "Eggs/liquids +10% heavier"),
        ("dry_eggs_minus_10pct", "Eggs/liquids -10% lighter"),
        ("high_bake_loss", "Higher bake moisture loss (+25% rel.)"),
        ("hot_oven_plus_10c", "Oven running +10 C hotter"),
    ]
    worst_perturbed_verdict = verdict
    rank = {"PASS": 0, "WARN": 1, "FAIL": 2}

    for key, label in perturbation_defs:
        p_spec = copy.deepcopy(spec)
        p_proc = dict(p_spec.get("process") or {})
        raw_ing = p_spec["ingredients"]

        if key in ("wet_eggs_plus_10pct", "dry_eggs_minus_10pct"):
            factor = 1.10 if key == "wet_eggs_plus_10pct" else 0.90
            if isinstance(raw_ing, dict):
                for ik, iv in list(raw_ing.items()):
                    ing = resolve_ingredient(ik)
                    if ing.kind in ("egg", "liquid", "dairy"):
                        raw_ing[ik] = round(float(iv) * factor, 2)
            else:
                for entry in raw_ing:
                    ing = resolve_ingredient(entry["id"])
                    if ing.kind in ("egg", "liquid", "dairy"):
                        entry["grams"] = round(float(entry["grams"]) * factor, 2)
        elif key == "high_bake_loss":
            p_proc["bake_moisture_loss_pct"] = round(base_loss * 1.25, 1)
        elif key == "hot_oven_plus_10c":
            if "oven_temp_c" in p_proc:
                p_proc["oven_temp_c"] = float(p_proc["oven_temp_c"]) + 10.0

        p_spec["process"] = p_proc
        _, p_findings, p_risk, _ = _evaluate_once(p_spec)
        p_verdict = _verdict_from(p_findings, p_risk)
        if rank[p_verdict] > rank[worst_perturbed_verdict]:
            worst_perturbed_verdict = p_verdict
        scenarios.append({
            "scenario": label,
            "verdict": p_verdict,
            "risk_score": round(p_risk, 1),
        })

    if verdict == "FAIL":
        safety_margin = "NONE (fails baseline)"
    elif worst_perturbed_verdict == "FAIL":
        safety_margin = "CLIFF-EDGE (flips to FAIL under normal kitchen noise)"
    elif worst_perturbed_verdict == "WARN" and verdict == "PASS":
        safety_margin = "MODERATE (triggers WARN under kitchen noise)"
    else:
        safety_margin = "WIDE (holds verdict across perturbations)"

    return {
        "name": spec.get("name", "Unnamed Formula"),
        "archetype": archetype,
        "verdict": verdict,
        "risk_score": round(risk, 1),
        "safety_margin": safety_margin,
        "metrics": metrics,
        "findings": [asdict(f) for f in findings],
        "sensitivity": scenarios,
        "premortem": premortem,
    }


def format_report(result: dict[str, Any]) -> str:
    m = result["metrics"]
    lines = [
        f"=== First-Principles Pre-Bake Simulation: {result['name']} ===",
        f"Archetype     : {result['archetype']}",
        f"Verdict       : {result['verdict']}  (Risk Score: {result['risk_score']:.1f}/100)",
        f"Safety Margin : {result['safety_margin']}",
        "",
        "Key Physical Metrics:",
        f"  Total weight         : {m['total_g']:.1f} g  |  Dry base: {m['dry_base_g']:.1f} g ({m['dry_base_pct_of_total']:.1f}% of total)",
        f"  Gluten-free          : {'Yes' if m['is_gluten_free'] else 'No (wheat reference)'}  |  Damhert share: {m['damhert_share_of_dry_pct']:.1f}% of dry base",
        f"  Water / Hydration    : {m['water_g']:.1f} g ({m['hydration_on_dry_pct']:.1f}% raw on dry | {m['effective_hydration_pct']:.1f}% WAC-effective)",
        f"  Protein              : Dry-base {m['dry_base_protein_pct']:.1f}% ({m['dry_base_protein_g']:.1f} g) | Network-prot/water: {m['network_protein_to_water']:.3f}",
        f"  Starch rheology      : {m['starch_pct_of_dry']:.1f}% of dry | Pasting ~{m['weighted_pasting_temp_c']:.1f} C | Peak visc {m['weighted_peak_viscosity_cp']:.0f} cP",
        f"  Fat / Oil            : {m['fat_pct_of_dry']:.1f}% of dry ({m['fat_pct_of_total']:.1f}% of total; solid frac {m['solid_fat_frac_of_fat']:.2f})",
        f"  Salt (NaCl)          : {m['nacl_g']:.2f} g ({m['nacl_pct_of_total']:.2f}% total | {m['nacl_pct_of_dry']:.2f}% of dry)",
        f"  Hydrocolloids        : {m['total_hydrocolloid_pct_of_dry']:.2f}% total on dry (built-in {m['builtin_hydrocolloid_pct_of_dry']:.2f}% + added {m['added_hydrocolloid_pct_of_dry']:.2f}%)",
        f"  Leavening            : Chem {m['chem_leavener_pct_of_dry']:.2f}% on dry | Yeast IDY-eq {m['yeast_idy_pct_of_dry']:.2f}% on dry",
    ]
    if m["sweetener_g"] > 0:
        lines.append(
            f"  Sweetener / Glass    : {m['sweetener_pct_of_total']:.1f}% of total | Glass support={m['glass_index']:.2f}"
            + (
                f" | Erythritol raw {m['ery_conc_raw_g_per_100g_w']:.1f} -> post-bake {m['ery_conc_post_bake_g_per_100g_w']:.1f} g/100g H2O"
                if m["erythritol_g"] > 0
                else ""
            )
        )

    lines.append("")
    if result["findings"]:
        lines.append("Physics Findings:")
        for f in result["findings"]:
            lines.append(f"  [{f['severity']}] ({f['confidence']}) {f['title']}")
            lines.append(f"      {f['detail']}")
    else:
        lines.append("Physics Findings: None (all first-principles bounds satisfied).")

    lines.append("")
    lines.append("Sensitivity Sweep:")
    for s in result["sensitivity"]:
        lines.append(f"  - {s['scenario']:<38}: {s['verdict']} (risk {s['risk_score']:.1f})")

    if result["premortem"]:
        lines.append("")
        lines.append("Pre-Mortem (What Could Still Fail in the Kitchen):")
        for pm in result["premortem"]:
            lines.append(f"  * {pm}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="First-principles pre-bake physics simulator (independent of personal recipe lists)."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=str, help="Path to JSON recipe spec file (or '-' for stdin).")
    src.add_argument("--spec-json", type=str, help="Inline JSON string for the recipe spec.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of text report.")
    args = parser.parse_args(argv)

    try:
        if args.spec_json:
            spec = json.loads(args.spec_json)
        elif args.input == "-":
            spec = json.load(sys.stdin)
        else:
            with open(args.input, "r", encoding="utf-8") as fh:
                spec = json.load(fh)

        result = simulate_recipe(spec)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
