"""Deterministic Nutri-Score (2023 Updated Algorithm) calculator.

Reference:
Santé publique France — Updated Nutri-Score Algorithm (2023)
https://www.santepubliquefrance.fr/en/nutri-score

Note: Separated strictly from portion size. Always calculated on per-100g / per-100ml basis.
When required inputs are missing, no score is fabricated.
"""

from __future__ import annotations

from models.schemas import MeasurementBasis, NutritionLabel, NutritionScore, ScoreFactor

METHODOLOGY_NAME = "Nutri-Score (Updated Algorithm)"
METHODOLOGY_VERSION = "2023 (Santé publique France)"
METHODOLOGY_SOURCE_URL = "https://www.santepubliquefrance.fr/en/nutri-score"

# Published Nutri-Score 2023 thresholds for GENERAL FOODS (per 100g)
_FOOD_ENERGY_KJ = [335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350]
_FOOD_SUGARS_G = [3.4, 6.8, 10, 14, 17, 20, 24, 27, 31, 34, 37, 41, 44, 48, 51]
_FOOD_SAT_FAT_G = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
_FOOD_SALT_G = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0]
_FOOD_FIBRE_G = [3.0, 4.1, 5.2, 6.3, 7.4]
_FOOD_PROTEIN_G = [2.4, 4.8, 7.2, 9.6, 12.0, 14.0, 17.0]

# Published Nutri-Score 2023 thresholds for BEVERAGES (per 100ml)
_BEV_ENERGY_KJ = [30, 90, 150, 210, 240, 270, 300, 330, 360, 390]
_BEV_SUGARS_G = [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11]
_BEV_PROTEIN_G = [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0]


def _points_from_thresholds(value: float, thresholds: list[float]) -> int:
    pts = 0
    for t in thresholds:
        if value > t:
            pts += 1
        else:
            break
    return pts


def _is_beverage(label: NutritionLabel, basis: MeasurementBasis) -> bool:
    cat = (label.product_category or "").lower()
    if any(kw in cat for kw in ("beverage", "drink", "juice", "soda", "cola", "tea", "coffee", "milk drink", "smoothie")):
        return True
    if basis == "per_100ml":
        return True
    return False


def _grade_general_food(score: int) -> str:
    if score <= 0:
        return "A"
    if score <= 2:
        return "B"
    if score <= 10:
        return "C"
    if score <= 18:
        return "D"
    return "E"


def _grade_beverage(score: int) -> str:
    if score <= 2:
        return "B"
    if score <= 6:
        return "C"
    if score <= 9:
        return "D"
    return "E"


def _raw_to_display_0_100(raw_points: int, is_beverage: bool) -> int:
    if is_beverage:
        low, high = -15.0, 30.0
    else:
        low, high = -17.0, 55.0
    clamped = max(low, min(high, float(raw_points)))
    normalized = (high - clamped) / (high - low) * 100.0
    return int(round(normalized))


def calculate_nutrition_score(
    label: NutritionLabel,
    per_100: dict[str, float | None],
    *,
    basis_used: MeasurementBasis = "per_100g",
) -> NutritionScore:
    is_bev = _is_beverage(label, basis_used)
    category_used = "Beverages" if is_bev else "General solid foods"
    effective_basis: MeasurementBasis = "per_100ml" if is_bev else "per_100g"

    energy_kcal = per_100.get("energy")
    sugars_g = per_100.get("total_sugars")
    sat_fat_g = per_100.get("saturated_fat")
    sodium_mg = per_100.get("sodium")
    fibre_g = per_100.get("dietary_fibre")
    protein_g = per_100.get("protein")

    required_fields = {
        "energy (kcal)": energy_kcal,
        "total sugars (g)": sugars_g,
        "saturated fat (g)": sat_fat_g,
        "sodium (mg)": sodium_mg,
    }
    missing = [name for name, val in required_fields.items() if val is None]

    limitations = [
        "Calculated strictly on a per-100g / per-100ml basis; changing portion size does not change this rating.",
        "Fruits, vegetables, and legumes (FVL%) are not normally declared quantitatively on labels, so FVL positive points are conservatively assumed to be 0.",
        "The 0–100 number is an application-specific linear visualization of Nutri-Score raw points, not an official score.",
    ]
    if is_bev:
        limitations.append(
            "Non-nutritive sweetener presence is not always cleanly standardized on every label; beverage scores assume no separate sweetener penalty unless verified."
        )

    if missing:
        return NutritionScore(
            methodology_name=METHODOLOGY_NAME,
            methodology_version=METHODOLOGY_VERSION,
            methodology_source_url=METHODOLOGY_SOURCE_URL,
            product_category_used=category_used,
            basis_used=effective_basis,
            is_available=False,
            unavailable_reason=(
                "A nutrition rating cannot be calculated reliably because required per-100g/ml values are missing."
            ),
            summary="Insufficient per-100g/ml nutrition data to compute a Nutri-Score rating.",
            missing_inputs=missing,
            limitations=limitations,
        )

    energy_kj = energy_kcal * 4.184
    salt_g = (sodium_mg * 2.5) / 1000.0

    neg_factors: list[ScoreFactor] = []
    pos_factors: list[ScoreFactor] = []
    breakdown: list[str] = []

    if is_bev:
        e_pts = _points_from_thresholds(energy_kj, _BEV_ENERGY_KJ)
        s_pts = _points_from_thresholds(sugars_g, _BEV_SUGARS_G)
        sf_pts = _points_from_thresholds(sat_fat_g, _FOOD_SAT_FAT_G)
        na_pts = _points_from_thresholds(salt_g, _FOOD_SALT_G)
        p_pts = _points_from_thresholds(protein_g, _BEV_PROTEIN_G) if protein_g is not None else 0
        f_pts = _points_from_thresholds(fibre_g, _FOOD_FIBRE_G) if fibre_g is not None else 0
    else:
        e_pts = _points_from_thresholds(energy_kj, _FOOD_ENERGY_KJ)
        s_pts = _points_from_thresholds(sugars_g, _FOOD_SUGARS_G)
        sf_pts = _points_from_thresholds(sat_fat_g, _FOOD_SAT_FAT_G)
        na_pts = _points_from_thresholds(salt_g, _FOOD_SALT_G)
        f_pts = _points_from_thresholds(fibre_g, _FOOD_FIBRE_G) if fibre_g is not None else 0
        p_pts = _points_from_thresholds(protein_g, _FOOD_PROTEIN_G) if protein_g is not None else 0

    negative_total = e_pts + s_pts + sf_pts + na_pts

    neg_factors.extend([
        ScoreFactor(
            nutrient="Energy",
            impact="negative",
            points=e_pts,
            value_description=f"{energy_kcal:g} kcal ({round(energy_kj)} kJ) / 100",
            reason="Higher energy density increases the negative component of Nutri-Score.",
        ),
        ScoreFactor(
            nutrient="Total sugars",
            impact="negative",
            points=s_pts,
            value_description=f"{sugars_g:g} g / 100",
            reason="Higher sugar content increases negative points.",
        ),
        ScoreFactor(
            nutrient="Saturated fat",
            impact="negative",
            points=sf_pts,
            value_description=f"{sat_fat_g:g} g / 100",
            reason="Saturated fat above 1 g per 100 adds negative points.",
        ),
        ScoreFactor(
            nutrient="Salt (from sodium)",
            impact="negative",
            points=na_pts,
            value_description=f"{salt_g:.2f} g salt ({sodium_mg:g} mg sodium) / 100",
            reason="Converted via Salt (g) = Sodium (mg) × 2.5 ÷ 1000.",
        ),
    ])

    if fibre_g is not None:
        pos_factors.append(
            ScoreFactor(
                nutrient="Dietary fibre",
                impact="positive",
                points=f_pts,
                value_description=f"{fibre_g:g} g / 100",
                reason="Dietary fibre offsets negative points.",
            )
        )
    else:
        missing.append("dietary fibre (g) — assumed 0 pts")

    protein_applied = p_pts
    protein_note = "Protein offsets negative points."
    if not is_bev and negative_total >= 11:
        protein_applied = 0
        protein_note = (
            f"Protein ({protein_g:g} g) would earn {p_pts} pts, but under Nutri-Score 2023 rules "
            "protein points are not applied when negative points ≥ 11 (without ≥80% FVL)."
        )

    if protein_g is not None:
        pos_factors.append(
            ScoreFactor(
                nutrient="Protein",
                impact="positive",
                points=protein_applied,
                value_description=f"{protein_g:g} g / 100",
                reason=protein_note,
            )
        )
    else:
        missing.append("protein (g) — assumed 0 pts")

    positive_total = f_pts + protein_applied
    raw_points = negative_total - positive_total
    grade = _grade_beverage(raw_points) if is_bev else _grade_general_food(raw_points)
    display_score = _raw_to_display_0_100(raw_points, is_bev)

    breakdown.extend([
        f"Category rules applied: {category_used} ({effective_basis})",
        f"Negative points (N): Energy ({e_pts}) + Sugars ({s_pts}) + Sat. Fat ({sf_pts}) + Salt ({na_pts}) = {negative_total}",
        f"Positive points (P): Fibre ({f_pts}) + Protein applied ({protein_applied}) + FVL (0, not declared) = {positive_total}",
        f"Final Nutri-Score raw points = N − P = {negative_total} − {positive_total} = {raw_points} → Grade {grade}",
        f"Display visualization (0–100, app-specific linear scale): {display_score}/100",
    ])

    summary_map = {
        "A": "Strong nutritional profile relative to similar foods based on Nutri-Score 2023 thresholds.",
        "B": "Good nutritional balance relative to similar products, with manageable levels of nutrients to limit.",
        "C": "Moderate nutritional profile. Balance with nutrient-dense whole foods across the day.",
        "D": "Higher levels of energy, sugar, saturated fat, or sodium relative to beneficial nutrients.",
        "E": "Less favorable nutritional profile per 100 g/ml; best enjoyed mindfully alongside balanced meals.",
    }

    return NutritionScore(
        methodology_name=METHODOLOGY_NAME,
        methodology_version=METHODOLOGY_VERSION,
        methodology_source_url=METHODOLOGY_SOURCE_URL,
        product_category_used=category_used,
        basis_used=effective_basis,
        is_available=True,
        official_grade=grade,  # type: ignore[arg-type]
        raw_points=raw_points,
        display_score_0_100=display_score,
        summary=summary_map[grade],
        positive_factors=pos_factors,
        negative_factors=neg_factors,
        calculation_breakdown=breakdown,
        missing_inputs=missing,
        limitations=limitations,
    )
