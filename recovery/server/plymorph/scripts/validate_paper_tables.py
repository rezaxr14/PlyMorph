"""Recompute displayed arithmetic for Kaya & Sonmez (2025), Tables 2, 4, 5, 6.

This validates arithmetic/transcription only. It does not reproduce their FE/PFA.
Run: python scripts/validate_paper_tables.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "paper_validation" / "table_arithmetic.json"
BASE_FPF_KN = 11.33
BASE_ULT_KN = 21.44
PLATE_NET_AREA_MM2 = 200.0 * 50.0 - math.pi * 10.0**2
BASE_MASS_UNITS = 12.0 * PLATE_NET_AREA_MM2


def pct_error(predicted: float, experiment: float) -> float:
    return 100.0 * (predicted / experiment - 1.0)


def pct_gain(value: float, baseline: float) -> float:
    return 100.0 * (value / baseline - 1.0)


def rectangle_mass_pct(width: float, length: float, added_plies: int) -> float:
    """Centered reinforcement rectangle, with the Ø20 mm hole removed."""
    return 100.0 * (width * length - math.pi * 10.0**2) * added_plies / BASE_MASS_UNITS


def side_pair_mass_pct(width: float, length: float, added_plies_per_patch: int) -> float:
    """Two side strips tangent to the hole; no hole-area subtraction."""
    return 100.0 * 2.0 * width * length * added_plies_per_patch / BASE_MASS_UNITS


def objective(mass_pct: float, fpf_kn: float, ult_kn: float) -> float:
    return (
        0.30 * (1.0 + mass_pct / 100.0)
        + 0.25 * BASE_FPF_KN / fpf_kn
        + 0.45 * BASE_ULT_KN / ult_kn
    )


def main() -> None:
    # Source paper Table 2, p. 9: experimental/predicted ultimate stress (MPa).
    table2_cases = [
        {"layup": "OHT1", "material": "AS4/8552", "test_mpa": 328, "pred_mpa": 325, "paper_error_pct": -1},
        {"layup": "OHT1", "material": "IM7/8552", "test_mpa": 407, "pred_mpa": 396, "paper_error_pct": -3},
        {"layup": "OHT2", "material": "AS4/8552", "test_mpa": 270, "pred_mpa": 264, "paper_error_pct": -2},
        {"layup": "OHT2", "material": "IM7/8552", "test_mpa": 301, "pred_mpa": 307, "paper_error_pct": 2},
        {"layup": "OHT3", "material": "AS4/8552", "test_mpa": 473, "pred_mpa": 433, "paper_error_pct": -8},
        {"layup": "OHT3", "material": "IM7/8552", "test_mpa": 597, "pred_mpa": 542, "paper_error_pct": -9},
    ]
    for row in table2_cases:
        row["recomputed_error_pct"] = pct_error(row["pred_mpa"], row["test_mpa"])
        row["error_rounds_to_paper_pct"] = round(row["recomputed_error_pct"]) == row["paper_error_pct"]

    # Source paper Table 4, p. 10: Schlapfer-Kress FPF and ultimate loads.
    table4_cases = [
        {"specimen": "thin", "test_fpf_kn": 10.01, "pred_fpf_kn": 11.33,
         "paper_fpf_error_pct": 13, "test_ult_kn": 22.79, "pred_ult_kn": 21.44,
         "paper_ult_error_pct": -6},
        {"specimen": "thick", "test_fpf_kn": 23.70, "pred_fpf_kn": 22.65,
         "paper_fpf_error_pct": -4, "test_ult_kn": 42.78, "pred_ult_kn": 43.02,
         "paper_ult_error_pct": 1},
    ]
    for row in table4_cases:
        row["recomputed_fpf_error_pct"] = pct_error(row["pred_fpf_kn"], row["test_fpf_kn"])
        row["recomputed_ult_error_pct"] = pct_error(row["pred_ult_kn"], row["test_ult_kn"])
        row["fpf_rounds_to_paper_pct"] = round(row["recomputed_fpf_error_pct"]) == row["paper_fpf_error_pct"]
        row["ult_rounds_to_paper_pct"] = round(row["recomputed_ult_error_pct"]) == row["paper_ult_error_pct"]

    # Source paper Table 5, pp. 16-17 (handoff Appendix A5).
    table5 = [
        {"design": "single thin", "w1_mm": 48.00, "l1_mm": 47.94, "added_plies": 4,
         "mass_pct_paper": 6.8, "fpf_kn": 17.53, "ult_kn": 34.50},
        {"design": "single thick", "w1_mm": 47.99, "l1_mm": 47.80, "added_plies": 8,
         "mass_pct_paper": 13.6, "fpf_kn": 22.37, "ult_kn": 49.19},
        {"design": "double sides", "w1_mm": 13.99, "l1_mm": 83.95, "added_plies": 8,
         "mass_pct_paper": 16.2, "fpf_kn": 26.16, "ult_kn": 54.45},
        {"design": "two overlapping", "w1_mm": 47.98, "l1_mm": 50.44, "added_plies": 4,
         "w2_mm": 42.93, "l2_mm": 36.59, "added_plies_2": 4,
         "mass_pct_paper": 11.6, "fpf_kn": 22.13, "ult_kn": 49.16},
    ]
    for row in table5:
        if row["design"] == "double sides":
            mass = side_pair_mass_pct(row["w1_mm"], row["l1_mm"], row["added_plies"])
        elif row["design"] == "two overlapping":
            mass = rectangle_mass_pct(row["w1_mm"], row["l1_mm"], row["added_plies"])
            mass += rectangle_mass_pct(row["w2_mm"], row["l2_mm"], row["added_plies_2"])
        else:
            mass = rectangle_mass_pct(row["w1_mm"], row["l1_mm"], row["added_plies"])
        row["mass_pct_recomputed_from_rounded_dimensions"] = mass
        row["mass_delta_pp_vs_paper"] = mass - row["mass_pct_paper"]
        row["fpf_gain_pct"] = pct_gain(row["fpf_kn"], BASE_FPF_KN)
        row["ult_gain_pct"] = pct_gain(row["ult_kn"], BASE_ULT_KN)
        row["ult_gain_ratio"] = row["ult_kn"] / BASE_ULT_KN
        row["objective_from_paper_mass"] = objective(row["mass_pct_paper"], row["fpf_kn"], row["ult_kn"])

    # Source paper Table 6, p. 18 (handoff Appendix A6).
    table6 = [
        {"design": "single thick", "kind": "single", "w1_mm": 47.99, "l1_mm": 47.51,
         "fpf_matrix_kn": 22.07, "fpf_fiber_kn": 48.89, "ult_kn": 48.89,
         "mass_pct_paper": 13.5, "paper_fpf_gain_pct": 94.6, "paper_ult_gain_pct": 128.0},
        {"design": "double sides", "kind": "double", "w1_mm": 13.96, "l1_mm": 76.25,
         "fpf_matrix_kn": 24.87, "fpf_fiber_kn": 52.91, "ult_kn": 53.02,
         "mass_pct_paper": 14.7, "paper_fpf_gain_pct": 119.3, "paper_ult_gain_pct": 147.3},
        {"design": "two overlapping", "kind": "overlap", "w1_mm": 47.87, "l1_mm": 47.96,
         "w2_mm": 42.72, "l2_mm": 36.16, "fpf_matrix_kn": 21.83,
         "fpf_fiber_kn": 48.13, "ult_kn": 48.15, "mass_pct_paper": 10.8,
         "paper_fpf_gain_pct": 92.5, "paper_ult_gain_pct": 124.6},
    ]
    for row in table6:
        if row["kind"] == "double":
            mass = side_pair_mass_pct(row["w1_mm"], row["l1_mm"], 8)
        elif row["kind"] == "overlap":
            mass = rectangle_mass_pct(row["w1_mm"], row["l1_mm"], 4)
            mass += rectangle_mass_pct(row["w2_mm"], row["l2_mm"], 4)
        else:
            mass = rectangle_mass_pct(row["w1_mm"], row["l1_mm"], 8)
        row["mass_pct_recomputed_from_rounded_dimensions"] = mass
        row["mass_delta_pp_vs_paper"] = mass - row["mass_pct_paper"]
        row["fpf_matrix_gain_pct_from_displayed_load"] = pct_gain(row["fpf_matrix_kn"], BASE_FPF_KN)
        row["ult_gain_pct_from_displayed_load"] = pct_gain(row["ult_kn"], BASE_ULT_KN)
        row["fpf_gain_delta_pp_vs_paper"] = row["fpf_matrix_gain_pct_from_displayed_load"] - row["paper_fpf_gain_pct"]
        row["ult_gain_delta_pp_vs_paper"] = row["ult_gain_pct_from_displayed_load"] - row["paper_ult_gain_pct"]

    results = {
        "source": "Kaya & Sonmez (2025), Structural and Multidisciplinary Optimization 68:128, DOI 10.1007/s00158-025-04041-8",
        "method": "Arithmetic recomputation from values rounded as printed in the source tables; no FE/PFA was run by this script.",
        "table2_paper_page": 9,
        "table2": {
            "cases": table2_cases,
            "mae_absolute_pct_using_displayed_values": sum(abs(r["recomputed_error_pct"]) for r in table2_cases) / len(table2_cases),
            "max_absolute_pct_using_displayed_values": max(abs(r["recomputed_error_pct"]) for r in table2_cases),
        },
        "table4_paper_page": 10,
        "table4": table4_cases,
        "table5_paper_pages": [16, 17],
        "table5": table5,
        "table6_paper_page": 18,
        "table6": table6,
        "mass_formula": "100 * added ply-area / (12 * (200*50 - pi*10^2)); centered rectangles subtract one hole area per independently stacked patch; double side strips are tangent to the hole and do not subtract hole area.",
        "objective_formula": "0.30*(1 + mass_pct/100) + 0.25*(11.33/FPF_kN) + 0.45*(21.44/Ult_kN)",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"Table 2 MAE={results['table2']['mae_absolute_pct_using_displayed_values']:.3f}% max={results['table2']['max_absolute_pct_using_displayed_values']:.3f}%")
    for row in table5:
        print(f"A5 {row['design']}: mass={row['mass_pct_recomputed_from_rounded_dimensions']:.3f}% (paper {row['mass_pct_paper']:.1f}%), f={row['objective_from_paper_mass']:.6f}, Gult={row['ult_gain_ratio']:.6f}")
    for row in table6:
        print(f"A6 {row['design']}: mass={row['mass_pct_recomputed_from_rounded_dimensions']:.3f}% (paper {row['mass_pct_paper']:.1f}%), displayed-load gain deltas FPF={row['fpf_gain_delta_pp_vs_paper']:+.3f} pp, Ult={row['ult_gain_delta_pp_vs_paper']:+.3f} pp")


if __name__ == "__main__":
    main()
