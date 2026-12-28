"""Simple, deterministic Nutri-Score (2023) calculator.

Scores a product per 100g / 100ml using whichever nutrients are present on the label.
Reference: https://www.santepubliquefrance.fr/en/nutri-score
"""

from __future__ import annotations

from models.schemas import MeasurementBasis, NutritionLabel, NutritionScore, ScoreFactor

METHODOLOGY_NAME = "Nutri-Score (Updated Algorithm)"
METHODOLOGY_VERSION = "2023 (Santé publique France)"
METHODOLOGY_SOURCE_URL = "https://www.santepubliquefrance.fr/en/nutri-score"

# Published Nutri-Score 2023 threshold tables (points = how many thresholds are exceeded)
_FOOD_ENERGY_KJ = [335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350]
_FOOD_SUGARS_G = [3.4, 6.8, 10, 14, 17, 20, 24, 27, 31, 34, 37, 41, 44, 48, 51]
_FOOD_SAT_FAT_G = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
_FOOD_SALT_G = [0.2 * i for i in range(1, 21)]  # 0.2g steps up to 4.0g
_FOOD_FIBRE_G = [3.0, 4.1, 5.2, 6.3, 7.4]
_FOOD_PROTEIN_G = [2.4, 4.8, 7.2, 9.6, 12.0, 14.0, 17.0]

_BEV_ENERGY_KJ = [30, 90, 150, 210, 240, 270, 300, 330, 360, 390]
_BEV_SUGARS_G = [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11]
_BEV_PROTEIN_G = [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0]

_BEV_KEYWORDS = ("beverage", "drink", "juice", "soda", "cola", "tea", "coffee", "milk drink", "smoothie")
_GRADE_SUMMARIES = {
    "A": "Strong nutritional profile relative to similar foods.",
    "B": "Good nutritional balance relative to similar products.",
    "C": "Moderate nutritional profile. Balance with whole foods across the day.",
    "D": "Higher in energy, sugar, saturated fat, or sodium relative to beneficial nutrients.",
    "E": "Less favorable profile per 100 g/ml; best enjoyed occasionally.",
}


def _count_points(value: float, thresholds: list[float]) -> int:
    """Count how many threshold steps `value` strictly exceeds."""
    return sum(1 for t in thresholds if value > t)


def _points_to_grade(score: int, is_bev: bool) -> str:
    """Map raw Nutri-Score points (N - P) to letter grade A–E."""
    cutoffs = [(2, "B"), (6, "C"), (9, "D")] if is_bev else [(0, "A"), (2, "B"), (10, "C"), (18, "D")]
    for limit, grade in cutoffs:
        if score <= limit:
            return grade
    return "E"


def _to_0_100(raw_points: int, is_bev: bool) -> int:
    """Linear mapping of raw Nutri-Score points to a 0–100 display number."""
    low, high = (-15.0, 30.0) if is_bev else (-17.0, 55.0)
    clamped = max(low, min(high, float(raw_points)))
    return int(round((high - clamped) / (high - low) * 100.0))


def calculate_nutrition_score(
    label: NutritionLabel,
    per_100: dict[str, float | None],
    *,
    basis_used: MeasurementBasis = "per_100g",
) -> NutritionScore:
    """Compute Nutri-Score 2023 using only the nutrients present on the label."""
    category_text = (label.product_category or "").lower()
    is_bev = basis_used == "per_100ml" or any(kw in category_text for kw in _BEV_KEYWORDS)
    category_used = "Beverages" if is_bev else "General solid foods"
    effective_basis: MeasurementBasis = "per_100ml" if is_bev else "per_100g"

    # Read available per-100 values (use added sugars if total sugars isn't listed)
    energy_kcal = per_100.get("energy")
    sugars_g = per_100.get("total_sugars")
    if sugars_g is None:
        sugars_g = per_100.get("added_sugars")
        sugar_name = "Added sugars"
    else:
        sugar_name = "Total sugars"
    sat_fat_g = per_100.get("saturated_fat")
    sodium_mg = per_100.get("sodium")
    fibre_g = per_100.get("dietary_fibre")
    protein_g = per_100.get("protein")

    # Track which nutrients are present vs missing (no field is required to get a score)
    field_status = [
        ("energy", energy_kcal),
        ("sugars", sugars_g),
        ("saturated fat", sat_fat_g),
        ("sodium/salt", sodium_mg),
        ("dietary fibre", fibre_g),
        ("protein", protein_g),
    ]
    present = [name for name, val in field_status if val is not None]
    missing = [f"{name} — not listed on label" for name, val in field_status if val is None]

    limitations = [
        "Calculated per 100g/100ml, so changing portion size does not change this rating.",
        "The 0–100 number is a simple visual scale mapped from Nutri-Score points.",
    ]

    if not present:
        return NutritionScore(
            methodology_name=METHODOLOGY_NAME,
            methodology_version=METHODOLOGY_VERSION,
            methodology_source_url=METHODOLOGY_SOURCE_URL,
            product_category_used=category_used,
            basis_used=effective_basis,
            is_available=False,
            unavailable_reason="No scoreable nutrient values were found on this label.",
            summary="No per-100g/ml nutrition values were available to compute a score.",
            missing_inputs=missing,
            limitations=limitations,
        )

    is_partial = len(missing) > 0
    if is_partial:
        limitations.insert(
            0,
            f"Partial label score: calculated from available fields ({', '.join(present)}). Missing fields are not treated as zero.",
        )

    # Step 1: Negative points (N) — energy, sugars, saturated fat, salt
    neg_factors: list[ScoreFactor] = []
    neg_items = [
        ("Energy", energy_kcal * 4.184 if energy_kcal is not None else None,
         _BEV_ENERGY_KJ if is_bev else _FOOD_ENERGY_KJ,
         f"{energy_kcal:g} kcal / 100" if energy_kcal is not None else ""),
        (sugar_name, sugars_g, _BEV_SUGARS_G if is_bev else _FOOD_SUGARS_G,
         f"{sugars_g:g} g / 100" if sugars_g is not None else ""),
        ("Saturated fat", sat_fat_g, _FOOD_SAT_FAT_G,
         f"{sat_fat_g:g} g / 100" if sat_fat_g is not None else ""),
        ("Salt (from sodium)", (sodium_mg * 2.5) / 1000.0 if sodium_mg is not None else None,
         _FOOD_SALT_G,
         f"{(sodium_mg * 2.5) / 1000.0:.2f} g salt / 100" if sodium_mg is not None else ""),
    ]
    for name, value, thresholds, desc in neg_items:
        if value is not None:
            pts = _count_points(value, thresholds)
            neg_factors.append(
                ScoreFactor(
                    nutrient=name,
                    impact="negative",
                    points=pts,
                    value_description=desc,
                    reason=f"Higher {name.lower()} adds negative points.",
                )
            )
    negative_total = sum(f.points for f in neg_factors)

    # Step 2: Positive points (P) — fibre and protein
    pos_factors: list[ScoreFactor] = []
    if fibre_g is not None:
        pos_factors.append(
            ScoreFactor(
                nutrient="Dietary fibre",
                impact="positive",
                points=_count_points(fibre_g, _FOOD_FIBRE_G),
                value_description=f"{fibre_g:g} g / 100",
                reason="Fibre offsets negative points.",
            )
        )
    if protein_g is not None:
        raw_p = _count_points(protein_g, _BEV_PROTEIN_G if is_bev else _FOOD_PROTEIN_G)
        # Nutri-Score 2023 rule: solid foods with N >= 11 don't count protein points
        applied_p = 0 if (not is_bev and negative_total >= 11) else raw_p
        reason = (
            "Protein points are capped to 0 when negative points ≥ 11."
            if applied_p != raw_p
            else "Protein offsets negative points."
        )
        pos_factors.append(
            ScoreFactor(
                nutrient="Protein",
                impact="positive",
                points=applied_p,
                value_description=f"{protein_g:g} g / 100",
                reason=reason,
            )
        )
    positive_total = sum(f.points for f in pos_factors)

    # Step 3: Final score = N - P
    raw_points = negative_total - positive_total
    grade = _points_to_grade(raw_points, is_bev)
    display_score = _to_0_100(raw_points, is_bev)
    summary = _GRADE_SUMMARIES[grade]
    if is_partial:
        summary += f" (Based on available fields: {', '.join(present)}.)"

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
        summary=summary,
        positive_factors=pos_factors,
        negative_factors=neg_factors,
        calculation_breakdown=[
            f"Negative points (N) = {negative_total}",
            f"Positive points (P) = {positive_total}",
            f"Final score = N − P = {raw_points} → Grade {grade} ({display_score}/100 view)",
        ],
        missing_inputs=missing,
        limitations=limitations,
    )
