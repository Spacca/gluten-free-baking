#!/usr/bin/env python3
"""Yeast and proofing-time calculator calibrated for Damhert GF room-temp doughs (15-32 C).

Anchor: 1.0% Instant Dry Yeast (IDY) = 2.8 hours at 22.0 C and 80% hydration.
Standard library only; usable both as a CLI tool and via importable functions.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

ANCHOR_HOURS = 2.8
ANCHOR_TEMP_C = 22.0
TEMP_DOUBLING_C = 8.5
ANCHOR_HYDRATION_PCT = 80.0
HYDRATION_SLOPE = 0.004
HYDRATION_MIN = 0.75
HYDRATION_MAX = 1.25
YEAST_EXPONENT = 0.85

YEAST_MULTIPLIERS = {
    "idy": 1.0,
    "ady": 1.25,
    "fresh": 3.0,
}


def _split_dough(total_weight_g: float, hydration_pct: float) -> tuple[float, float]:
    if total_weight_g <= 0:
        raise ValueError("total_weight_g must be greater than 0.")
    if hydration_pct < 0:
        raise ValueError("hydration_pct must be 0 or greater.")
    flour_g = total_weight_g / (1.0 + hydration_pct / 100.0)
    water_g = total_weight_g - flour_g
    return flour_g, water_g


def _calibration_factors(hydration_pct: float, temp_c: float) -> tuple[float, float]:
    f_temp = 2.0 ** ((temp_c - ANCHOR_TEMP_C) / TEMP_DOUBLING_C)
    f_hydr = max(
        HYDRATION_MIN,
        min(HYDRATION_MAX, 1.0 + HYDRATION_SLOPE * (hydration_pct - ANCHOR_HYDRATION_PCT)),
    )
    return f_temp, f_hydr


def _collect_warnings(temp_c: float, idy_pct: float, hours: float) -> list[str]:
    warnings: list[str] = []
    if temp_c < 15.0:
        warnings.append(
            f"Temperature ({temp_c:.1f} C) is below 15 C: cold fermentation kinetics are "
            "outside the room-temp calibration (15-32 C) and estimates may be inaccurate."
        )
    if temp_c > 35.0:
        warnings.append(
            f"Temperature ({temp_c:.1f} C) exceeds 35 C: high risk of yeast heat stress "
            "and gluten-free dough collapse."
        )
    if idy_pct > 2.5:
        warnings.append(
            f"IDY percentage ({idy_pct:.2f}%) exceeds 2.5%: high risk of rapid GF "
            "over-proofing and crumb collapse."
        )
    if idy_pct < 0.05:
        warnings.append(
            f"IDY percentage ({idy_pct:.3f}%) is below 0.05%: tiny yeast dose may be "
            "difficult to weigh accurately without a 0.01 g precision scale."
        )
    if hours > 18.0 and temp_c >= 18.0:
        warnings.append(
            f"Proofing time ({hours:.2f} h) exceeds 18 h at room temperature ({temp_c:.1f} C): "
            "risk of over-fermentation, souring, or structural weakening in GF dough."
        )
    return warnings


def calculate_yeast(
    total_weight_g: float,
    hydration_pct: float,
    hours: float,
    temp_c: float,
) -> dict[str, Any]:
    """Calculate yeast weights (IDY, ADY, fresh) and flour/water split for a target proofing time."""
    if hours <= 0:
        raise ValueError("hours must be greater than 0.")

    flour_g, water_g = _split_dough(total_weight_g, hydration_pct)
    f_temp, f_hydr = _calibration_factors(hydration_pct, temp_c)

    idy_pct = (ANCHOR_HOURS / (hours * f_temp * f_hydr)) ** (1.0 / YEAST_EXPONENT)
    idy_g = flour_g * (idy_pct / 100.0)
    ady_g = idy_g * YEAST_MULTIPLIERS["ady"]
    fresh_g = idy_g * YEAST_MULTIPLIERS["fresh"]

    warnings = _collect_warnings(temp_c=temp_c, idy_pct=idy_pct, hours=hours)

    return {
        "mode": "yeast",
        "total_weight_g": total_weight_g,
        "hydration_pct": hydration_pct,
        "temp_c": temp_c,
        "hours": hours,
        "flour_g": flour_g,
        "water_g": water_g,
        "f_temp": f_temp,
        "f_hydr": f_hydr,
        "idy_pct": idy_pct,
        "idy_g": idy_g,
        "ady_g": ady_g,
        "fresh_g": fresh_g,
        "warnings": warnings,
    }


def calculate_proofing_time(
    total_weight_g: float,
    hydration_pct: float,
    yeast_g: float,
    temp_c: float,
    yeast_type: str = "idy",
) -> dict[str, Any]:
    """Calculate estimated proofing time (hours) from a given yeast weight and type."""
    if yeast_g <= 0:
        raise ValueError("yeast_g must be greater than 0.")

    normalized_type = yeast_type.strip().lower()
    if normalized_type not in YEAST_MULTIPLIERS:
        valid = ", ".join(YEAST_MULTIPLIERS)
        raise ValueError(f"Unsupported yeast_type '{yeast_type}'. Choose from: {valid}.")

    flour_g, water_g = _split_dough(total_weight_g, hydration_pct)
    f_temp, f_hydr = _calibration_factors(hydration_pct, temp_c)

    idy_g = yeast_g / YEAST_MULTIPLIERS[normalized_type]
    ady_g = idy_g * YEAST_MULTIPLIERS["ady"]
    fresh_g = idy_g * YEAST_MULTIPLIERS["fresh"]
    idy_pct = (idy_g / flour_g) * 100.0

    hours = ANCHOR_HOURS / ((idy_pct ** YEAST_EXPONENT) * f_temp * f_hydr)
    warnings = _collect_warnings(temp_c=temp_c, idy_pct=idy_pct, hours=hours)

    return {
        "mode": "proofing_time",
        "total_weight_g": total_weight_g,
        "hydration_pct": hydration_pct,
        "temp_c": temp_c,
        "input_yeast_g": yeast_g,
        "input_yeast_type": normalized_type,
        "hours": hours,
        "flour_g": flour_g,
        "water_g": water_g,
        "f_temp": f_temp,
        "f_hydr": f_hydr,
        "idy_pct": idy_pct,
        "idy_g": idy_g,
        "ady_g": ady_g,
        "fresh_g": fresh_g,
        "warnings": warnings,
    }


def _format_output(result: dict[str, Any]) -> str:
    lines = [
        "Damhert GF Yeast & Proofing Calculator (15-32 C baseline)",
        f"  Total dough weight : {result['total_weight_g']:.1f} g ({result['hydration_pct']:.1f}% hydration)",
        f"  Flour / Water split: {result['flour_g']:.1f} g flour / {result['water_g']:.1f} g water",
        f"  Temperature        : {result['temp_c']:.1f} C (f_temp={result['f_temp']:.3f}, f_hydr={result['f_hydr']:.3f})",
        f"  Proofing time      : {result['hours']:.2f} h",
        f"  IDY % (of flour)   : {result['idy_pct']:.3f}%",
        f"  Instant Dry (1.0x) : {result['idy_g']:.2f} g",
        f"  Active Dry (1.25x) : {result['ady_g']:.2f} g",
        f"  Fresh Yeast (3.0x) : {result['fresh_g']:.2f} g",
    ]
    if result["warnings"]:
        lines.append("")
        for warning in result["warnings"]:
            lines.append(f"WARNING: {warning}")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Calculate yeast weights or proofing time for Damhert GF room-temp doughs "
            "(calibrated for 15-32 C; anchor: 1.0% IDY = 2.8 h at 22 C, 80% hydration)."
        )
    )
    parser.add_argument(
        "--total-weight",
        type=float,
        required=True,
        help="Total dough weight in grams (flour + water).",
    )
    parser.add_argument(
        "--hydration",
        type=float,
        required=True,
        help="Hydration percentage (baker's %%, e.g. 80 for 80%%).",
    )
    parser.add_argument(
        "--temp",
        type=float,
        required=True,
        help="Proofing temperature in degrees Celsius.",
    )

    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--hours",
        type=float,
        help="Target proofing time in hours (calculates required yeast).",
    )
    mode_group.add_argument(
        "--yeast-g",
        type=float,
        help="Yeast weight in grams (calculates estimated proofing time).",
    )

    parser.add_argument(
        "--yeast-type",
        choices=("idy", "ady", "fresh"),
        default="idy",
        help="Yeast type for --yeast-g: idy (1.0x), ady (1.25x), or fresh (3.0x). Default: idy.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output result as formatted JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.hours is not None:
            result = calculate_yeast(
                total_weight_g=args.total_weight,
                hydration_pct=args.hydration,
                hours=args.hours,
                temp_c=args.temp,
            )
        else:
            result = calculate_proofing_time(
                total_weight_g=args.total_weight,
                hydration_pct=args.hydration,
                yeast_g=args.yeast_g,
                temp_c=args.temp,
                yeast_type=args.yeast_type,
            )
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_output(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
