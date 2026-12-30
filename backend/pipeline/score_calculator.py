"""Calculate a conservative, application-specific nutrition estimate.

This simplified point model is inspired by Nutri-Score concepts, but is not an
implementation of or a validated substitute for the official Nutri-Score rules.
"""

from __future__ import annotations

import re
from typing import Literal

from models.schemas import MeasurementBasis, NutritionLabel, NutritionScore, ScoreFactor

METHODOLOGY_NAME = "LabelLens Nutrition Estimate"
METHODOLOGY_VERSION = "Application-specific approximation (not official Nutri-Score)"
METHODOLOGY_SOURCE_URL = "https://www.santepubliquefrance.fr/en/nutri-score"

_FOOD_ENERGY_KJ = [335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350]
_FOOD_SUGARS_G = [3.4, 6.8, 10, 14, 17, 20, 24, 27, 31, 34, 37, 41, 44, 48, 51]
_FOOD_SAT_FAT_G = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
_FOOD_SALT_G = [0.2 * i for i in range(1, 21)]
_FOOD_FIBRE_G = [3.0, 4.1, 5.2, 6.3, 7.4]
_FOOD_PROTEIN_G = [2.4, 4.8, 7.2, 9.6, 12.0, 14.0, 17.0]

_BEV_ENERGY_KJ = [30, 90, 150, 210, 240, 270, 300, 330, 360, 390]
_BEV_SUGARS_G = [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11]
_BEV_PROTEIN_G = [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0]

_BEVERAGE_CATEGORIES = {
    "beverage", "beverages", "drink", "drinks", "juice", "fruit juice",
    "apple juice", "orange juice", "soda", "soft drink", "cola", "tea",
    "black tea", "green tea", "herbal tea", "iced tea", "coffee",
    "iced coffee", "smoothie", "water", "sparkling water", "bottled water",
    "lemonade", "milk drink", "flavoured milk drink", "flavored milk drink",
    "energy drink", "sports drink", "kombucha",
}
_SOLID_CATEGORIES = {
    "food", "general food", "solid food", "general solid food",
    "biscuit", "biscuits", "cookie", "cookies", "chocolate", "chocolate bar",
    "snack", "snack food", "breakfast cereal", "cereal", "bread",
    "cracker", "crackers", "instant noodles", "noodles", "sauce",
    "instant soup", "soup", "granola bar", "protein bar", "chips",
    "potato chips", "crisps", "pasta", "rice", "jam", "spread",
}
_REQUIRED_INPUTS = (
    ("energy", "Energy"),
    ("total_sugars", "Total sugars"),
    ("saturated_fat", "Saturated fat"),
    ("sodium", "Sodium or salt"),
    ("dietary_fibre", "Dietary fibre"),
    ("protein", "Protein"),
)
_ESTIMATE_SUMMARIES = {
    "A": "This simplified estimate indicates a relatively favorable profile in the measured nutrients.",
    "B": "This simplified estimate indicates a generally favorable balance in the measured nutrients.",
    "C": "This simplified estimate indicates a mixed profile in the measured nutrients.",
    "D": "This simplified estimate indicates higher levels of some nutrients to limit relative to the measured positive factors.",
    "E": "This simplified estimate indicates a less favorable balance in the measured nutrients.",
}
_LIMITATIONS = [
    "This is an application-specific approximation, not an official Nutri-Score result; its rules have not been validated against the official algorithm.",
    "Only general solid foods and beverages are supported; category-specific rules for other product types are not implemented.",
    "The model does not include fruit, vegetable, legume, or nut content and uses simplified nutrient thresholds.",
    "The estimate uses values per 100 g or per 100 ml; portion size does not change it.",
    "The 0–100 number is an application-specific visualization, not an official Nutri-Score value.",
]

_CATEGORY_NUTRIENTS = {
    "energy": ("energy", "calories", "kcal", "kj"),
    "total_sugars": ("total sugar", "sugar", "sugars"),
    "saturated_fat": ("saturated fat", "saturates"),
    "sodium": ("sodium", "salt"),
    "dietary_fibre": ("dietary fibre", "dietary fiber", "fibre", "fiber"),
    "protein": ("protein",),
}


def _count_points(value: float, thresholds: list[float]) -> int:
    """Count how many threshold steps `value` strictly exceeds."""
    return sum(1 for threshold in thresholds if value > threshold)


def _classify_category(category: str | None) -> tuple[bool | None, str]:
    """Classify only explicit supported names; never infer from word fragments."""
    normalized = " ".join(re.findall(r"[a-z0-9]+", (category or "").casefold()))
    if normalized in _BEVERAGE_CATEGORIES:
        return True, "Beverages (approximation)"
    if normalized in _SOLID_CATEGORIES:
        return False, "General solid foods (approximation)"
    if normalized:
        return None, f"Unsupported or unclear category: {normalized}"
    return None, "Unspecified product category"


def _quantity_basis(unit: str | None) -> MeasurementBasis | None:
    normalized = (unit or "").strip().casefold()
    if normalized in {"g", "gram", "grams"}:
        return "per_100g"
    if normalized in {"ml", "millilitre", "millilitres", "milliliter", "milliliters"}:
        return "per_100ml"
    return None


def infer_score_basis(label: NutritionLabel) -> MeasurementBasis:
    """Return a per-100 basis only when the label gives a compatible quantity."""
    direct_bases = {
        column.basis
        for column in label.nutrition_columns
        if column.basis in ("per_100g", "per_100ml")
    }
    if len(direct_bases) == 1:
        return next(iter(direct_bases))
    if len(direct_bases) > 1:
        return "unknown"

    has_serving = any(column.basis == "per_serving" for column in label.nutrition_columns)
    serving_basis = _quantity_basis(label.serving_info.serving_size_unit)
    if has_serving and serving_basis:
        return serving_basis

    has_packet = any(column.basis == "per_packet" for column in label.nutrition_columns)
    packet_basis = _quantity_basis(label.serving_info.net_quantity_unit)
    if has_packet and packet_basis:
        return packet_basis
    return "unknown"


def _uncertain_inputs(label: NutritionLabel) -> set[str]:
    uncertain: set[str] = set()
    for column in label.nutrition_columns:
        for key, attrs in {
            "energy": ("energy_kcal", "energy_kj"),
            "total_sugars": ("total_sugars",),
            "saturated_fat": ("saturated_fat",),
            "sodium": ("sodium", "salt"),
            "dietary_fibre": ("dietary_fibre",),
            "protein": ("protein",),
        }.items():
            if any(
                (value := getattr(column, attr, None)) is not None and value.is_uncertain
                for attr in attrs
            ):
                uncertain.add(key)

    for field in label.uncertain_fields:
        normalized = " ".join(re.findall(r"[a-z0-9]+", field.casefold()))
        for key, aliases in _CATEGORY_NUTRIENTS.items():
            if key == "total_sugars" and "added" in normalized:
                continue
            if any(alias in normalized for alias in aliases):
                uncertain.add(key)
    return uncertain


def _points_to_estimate_grade(
    score: int, is_beverage: bool
) -> Literal["A", "B", "C", "D", "E"]:
    """Map points to an app-specific estimate letter, not an official grade."""
    cutoffs = [(2, "B"), (6, "C"), (9, "D")] if is_beverage else [
        (0, "A"), (2, "B"), (10, "C"), (18, "D")
    ]
    for limit, grade in cutoffs:
        if score <= limit:
            return grade
    return "E"


def _to_0_100(raw_points: int, is_beverage: bool) -> int:
    """Map estimate points to an application-specific 0–100 display number."""
    low, high = (-15.0, 30.0) if is_beverage else (-17.0, 55.0)
    clamped = max(low, min(high, float(raw_points)))
    return int(round((high - clamped) / (high - low) * 100.0))


def calculate_nutrition_score(
    label: NutritionLabel,
    per_100: dict[str, float | None],
    *,
    basis_used: MeasurementBasis = "unknown",
) -> NutritionScore:
    """Calculate an approximation only when all required inputs are reliable."""
    is_beverage, category_used = _classify_category(label.product_category)
    expected_basis: MeasurementBasis | None = (
        "per_100ml" if is_beverage else "per_100g" if is_beverage is False else None
    )
    missing: list[str] = []
    reasons: list[str] = []

    if expected_basis is None:
        missing.append(category_used)
        reasons.append(f"Category is not supported: {category_used}.")
    elif basis_used != expected_basis:
        missing.append(f"Per-100 basis — expected {expected_basis}, received {basis_used}.")
        reasons.append(
            f"A reliable per-100 basis is unavailable or incompatible with this category "
            f"(expected {expected_basis}, received {basis_used})."
        )

    label_basis = infer_score_basis(label)
    if label_basis != "unknown" and basis_used != label_basis:
        missing.append(f"Per-100 basis — label supports {label_basis}, received {basis_used}.")
        reasons.append(
            f"The supplied per-100 values do not match the label's known basis "
            f"({label_basis} versus {basis_used})."
        )

    uncertain = _uncertain_inputs(label)
    for key, display_name in _REQUIRED_INPUTS:
        if per_100.get(key) is None:
            missing.append(f"{display_name} — missing or unreadable")
        elif key in uncertain:
            missing.append(f"{display_name} — marked uncertain")

    for key, display_name in _REQUIRED_INPUTS:
        if key in uncertain and per_100.get(key) is None:
            continue
        if key in uncertain:
            reasons.append(f"{display_name} is marked uncertain.")

    if any(per_100.get(key) is None or key in uncertain for key, _ in _REQUIRED_INPUTS):
        absent = [
            display_name
            for key, display_name in _REQUIRED_INPUTS
            if per_100.get(key) is None or key in uncertain
        ]
        reasons.append(f"Required inputs are missing or uncertain: {', '.join(absent)}.")

    if reasons:
        unavailable_reason = "Score unavailable. " + " ".join(reasons)
        return NutritionScore(
            methodology_name=METHODOLOGY_NAME,
            methodology_version=METHODOLOGY_VERSION,
            methodology_source_url=METHODOLOGY_SOURCE_URL,
            product_category_used=category_used,
            basis_used=basis_used,
            is_available=False,
            unavailable_reason=unavailable_reason,
            summary=unavailable_reason,
            missing_inputs=missing,
            limitations=_LIMITATIONS,
        )

    assert is_beverage is not None
    energy_kcal = per_100["energy"]
    sugars_g = per_100["total_sugars"]
    sat_fat_g = per_100["saturated_fat"]
    sodium_mg = per_100["sodium"]
    fibre_g = per_100["dietary_fibre"]
    protein_g = per_100["protein"]
    assert energy_kcal is not None
    assert sugars_g is not None
    assert sat_fat_g is not None
    assert sodium_mg is not None
    assert fibre_g is not None
    assert protein_g is not None

    negative_items = [
        (
            "Energy",
            energy_kcal * 4.184,
            _BEV_ENERGY_KJ if is_beverage else _FOOD_ENERGY_KJ,
            f"{energy_kcal:g} kcal / 100",
        ),
        (
            "Total sugars",
            sugars_g,
            _BEV_SUGARS_G if is_beverage else _FOOD_SUGARS_G,
            f"{sugars_g:g} g / 100",
        ),
        (
            "Saturated fat",
            sat_fat_g,
            _FOOD_SAT_FAT_G,
            f"{sat_fat_g:g} g / 100",
        ),
        (
            "Salt (from sodium)",
            (sodium_mg * 2.5) / 1000.0,
            _FOOD_SALT_G,
            f"{(sodium_mg * 2.5) / 1000.0:.2f} g salt / 100",
        ),
    ]
    negative_factors = [
        ScoreFactor(
            nutrient=name,
            impact="negative",
            points=_count_points(value, thresholds),
            value_description=description,
            reason=f"Higher {name.lower()} adds negative points in this simplified estimate.",
        )
        for name, value, thresholds, description in negative_items
    ]
    negative_total = sum(factor.points for factor in negative_factors)

    fibre_points = _count_points(fibre_g, _FOOD_FIBRE_G)
    raw_protein_points = _count_points(
        protein_g, _BEV_PROTEIN_G if is_beverage else _FOOD_PROTEIN_G
    )
    applied_protein_points = (
        0 if (not is_beverage and negative_total >= 11) else raw_protein_points
    )
    positive_factors = [
        ScoreFactor(
            nutrient="Dietary fibre",
            impact="positive",
            points=fibre_points,
            value_description=f"{fibre_g:g} g / 100",
            reason="Fibre offsets negative points in this simplified estimate.",
        ),
        ScoreFactor(
            nutrient="Protein",
            impact="positive",
            points=applied_protein_points,
            value_description=f"{protein_g:g} g / 100",
            reason=(
                "Protein points are capped at 0 when negative points are at least 11."
                if applied_protein_points != raw_protein_points
                else "Protein offsets negative points in this simplified estimate."
            ),
        ),
    ]

    raw_points = negative_total - sum(factor.points for factor in positive_factors)
    estimate_grade = _points_to_estimate_grade(raw_points, is_beverage)
    display_score = _to_0_100(raw_points, is_beverage)
    summary = (
        f"Approximate LabelLens profile {estimate_grade}: "
        f"{_ESTIMATE_SUMMARIES[estimate_grade]} This is not an official Nutri-Score."
    )
    return NutritionScore(
        methodology_name=METHODOLOGY_NAME,
        methodology_version=METHODOLOGY_VERSION,
        methodology_source_url=METHODOLOGY_SOURCE_URL,
        product_category_used=category_used,
        basis_used=basis_used,
        is_available=True,
        estimate_grade=estimate_grade,
        raw_points=raw_points,
        display_score_0_100=display_score,
        summary=summary,
        positive_factors=positive_factors,
        negative_factors=negative_factors,
        calculation_breakdown=[
            f"Approximate category: {category_used} ({basis_used})",
            f"Negative points (N) = {negative_total}",
            f"Positive points (P) = {sum(factor.points for factor in positive_factors)}",
            f"Estimate points = N − P = {raw_points} → {estimate_grade} "
            f"({display_score}/100 application-specific view)",
        ],
        limitations=_LIMITATIONS,
    )
