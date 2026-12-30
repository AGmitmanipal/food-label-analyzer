"""Deterministic nutritional calculation and assessment engine."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from models.schemas import (
    AssessmentLevel,
    ConsistencyCheck,
    MeasurementBasis,
    NutrientAssessment,
    NutrientExplanation,
    NutrientValue,
    NutritionColumn,
    NutritionLabel,
    ReferenceInfo,
)

REFERENCES_PATH = Path(__file__).resolve().parent.parent / "data" / "nutrition_references.json"


@lru_cache(maxsize=1)
def load_nutrition_references() -> dict[str, Any]:
    with REFERENCES_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def convert_unit(amount: float | None, from_unit: str | None, to_unit: str) -> float | None:
    """Convert numeric nutrient values safely between compatible units."""
    if amount is None or from_unit is None:
        return None

    f = from_unit.strip().lower()
    t = to_unit.strip().lower()
    if f == t:
        return amount

    # Energy conversions
    if f == "kj" and t == "kcal":
        return amount / 4.184
    if f == "kcal" and t == "kj":
        return amount * 4.184

    # Mass conversions
    mass_to_g = {"g": 1.0, "mg": 1e-3, "mcg": 1e-6, "µg": 1e-6, "ug": 1e-6}
    if f in mass_to_g and t in mass_to_g:
        return amount * (mass_to_g[f] / mass_to_g[t])

    # Incompatible units (e.g., % to g, IU to mg)
    return None


def calculate_daily_percentage(
    consumed_amount: float | None,
    reference_amount: float | None,
) -> float | None:
    """Calculate (consumed_amount / reference_amount) * 100 safely."""
    if consumed_amount is None or reference_amount is None:
        return None
    if reference_amount <= 0 or consumed_amount < 0:
        return None
    return round((consumed_amount / reference_amount) * 100.0, 1)


def _select_primary_column(label: NutritionLabel) -> NutritionColumn | None:
    """Choose the best available column for primary display/analysis."""
    if not label.nutrition_columns:
        return None

    priority: dict[MeasurementBasis, int] = {
        "per_serving": 0,
        "per_100g": 1,
        "per_100ml": 2,
        "per_packet": 3,
        "unknown": 4,
    }
    return sorted(label.nutrition_columns, key=lambda c: priority.get(c.basis, 5))[0]


def _find_column_by_basis(
    label: NutritionLabel, bases: tuple[MeasurementBasis, ...]
) -> NutritionColumn | None:
    for b in bases:
        for col in label.nutrition_columns:
            if col.basis == b:
                return col
    return None


def _extract_standard_nutrients(col: NutritionColumn | None) -> dict[str, float | None]:
    """Return canonical numeric nutrient amounts using reference units."""
    keys: dict[str, tuple[str, str]] = {
        "energy": ("energy_kcal", "kcal"),
        "protein": ("protein", "g"),
        "carbohydrates": ("carbohydrates", "g"),
        "total_sugars": ("total_sugars", "g"),
        "added_sugars": ("added_sugars", "g"),
        "total_fat": ("total_fat", "g"),
        "saturated_fat": ("saturated_fat", "g"),
        "trans_fat": ("trans_fat", "g"),
        "dietary_fibre": ("dietary_fibre", "g"),
        "sodium": ("sodium", "mg"),
        "cholesterol": ("cholesterol", "mg"),
    }
    result: dict[str, float | None] = {k: None for k in keys}
    if col is None:
        return result

    for out_key, (attr, target_unit) in keys.items():
        nv: NutrientValue | None = getattr(col, attr, None)
        if nv is not None and nv.amount is not None:
            converted = convert_unit(nv.amount, nv.unit or target_unit, target_unit)
            if converted is not None:
                result[out_key] = round(converted, 2)

    # Energy fallback: convert kJ to kcal ONLY if energy_kcal is missing.
    if result["energy"] is None and col.energy_kj and col.energy_kj.amount is not None:
        converted_kcal = convert_unit(col.energy_kj.amount, col.energy_kj.unit or "kJ", "kcal")
        if converted_kcal is not None:
            result["energy"] = round(converted_kcal, 1)

    # Sodium fallback: convert salt (g) to sodium (mg) if only salt is declared on the label.
    if result["sodium"] is None and col.salt and col.salt.amount is not None:
        salt_g = convert_unit(col.salt.amount, col.salt.unit or "g", "g")
        if salt_g is not None:
            result["sodium"] = round(salt_g * 400.0, 2)

    return result


def _scale_dict(values: dict[str, float | None], factor: float | None) -> dict[str, float | None]:
    if factor is None or factor <= 0:
        return {k: None for k in values}
    return {k: (round(v * factor, 2) if v is not None else None) for k, v in values.items()}


def _basis_for_quantity_unit(unit: str | None) -> MeasurementBasis | None:
    normalized = (unit or "").strip().casefold()
    if normalized in {"g", "gram", "grams"}:
        return "per_100g"
    if normalized in {"ml", "millilitre", "millilitres", "milliliter", "milliliters"}:
        return "per_100ml"
    return None


def compute_basis_maps(
    label: NutritionLabel,
) -> tuple[dict[str, float | None], dict[str, float | None], dict[str, float | None]]:
    """Compute per-100g/ml, per-serving, and per-packet nutrient maps deterministically."""
    serving = label.serving_info
    col_100 = _find_column_by_basis(label, ("per_100g", "per_100ml"))
    col_srv = _find_column_by_basis(label, ("per_serving",))
    col_pkt = _find_column_by_basis(label, ("per_packet",))

    per_100 = _extract_standard_nutrients(col_100)
    per_serving = _extract_standard_nutrients(col_srv)
    per_packet = _extract_standard_nutrients(col_pkt)
    per_100_basis = col_100.basis if col_100 else None

    srv_amt = serving.serving_size_amount
    net_amt = serving.net_quantity_amount
    srv_count = serving.servings_per_container
    serving_basis = _basis_for_quantity_unit(serving.serving_size_unit)
    packet_basis = _basis_for_quantity_unit(serving.net_quantity_unit)

    # Derive per_serving only when the serving quantity matches the column's mass/volume basis.
    if (
        col_srv is None
        and col_100 is not None
        and srv_amt is not None
        and serving_basis == col_100.basis
    ):
        per_serving = _scale_dict(per_100, srv_amt / 100.0)

    # Derive per_100 only from a serving whose unit identifies grams or millilitres.
    if col_100 is None and col_srv is not None and srv_amt is not None and serving_basis:
        per_100 = _scale_dict(per_serving, 100.0 / srv_amt)
        per_100_basis = serving_basis

    # Derive per_packet from a compatible per-100 quantity, or from serving count.
    if col_pkt is None:
        if (
            any(v is not None for v in per_100.values())
            and net_amt is not None
            and packet_basis == per_100_basis
        ):
            per_packet = _scale_dict(per_100, net_amt / 100.0)
        elif any(v is not None for v in per_serving.values()) and srv_count is not None:
            per_packet = _scale_dict(per_serving, srv_count)

    # If only per-packet values exist, net quantity must identify the mass/volume basis.
    if (
        not any(v is not None for v in per_100.values())
        and col_pkt is not None
        and net_amt
        and packet_basis
    ):
        per_100 = _scale_dict(per_packet, 100.0 / net_amt)
        per_100_basis = packet_basis

    return per_100, per_serving, per_packet


def _classify_nutrient(
    key: str,
    daily_pct: float | None,
    reference_type: str | None,
) -> tuple[AssessmentLevel, str]:
    """Nutrient-specific classification (never treat all nutrients identically)."""
    if daily_pct is None:
        return "unknown", "Not available"

    # Beneficial nutrients (higher % is generally helpful toward recommended intake)
    if key in ("protein", "dietary_fibre"):
        if daily_pct >= 20:
            return "beneficial", "High source"
        if daily_pct >= 10:
            return "beneficial", "Good source"
        if daily_pct >= 5:
            return "moderate", "Moderate source"
        return "low", "Low amount"

    # Nutrients to limit (WHO / FSSAI maximum recommended intake)
    if key in ("added_sugars", "saturated_fat", "trans_fat", "sodium", "cholesterol"):
        if key == "trans_fat" and daily_pct > 0:
            return "high", "Contains trans fat"
        if daily_pct >= 20:
            return "high", "High"
        if daily_pct >= 10:
            return "moderate", "Moderate"
        return "low", "Low"

    # General reference nutrients (energy, carbs, total_fat, total_sugars)
    if reference_type == "maximum_recommended_intake":
        if daily_pct >= 20:
            return "high", "High"
        if daily_pct >= 10:
            return "moderate", "Moderate"
        return "low", "Low"

    if daily_pct >= 20:
        return "moderate", "Notable share"
    if daily_pct >= 10:
        return "neutral", "Moderate share"
    return "low", "Low share"


NUTRIENT_COPY: dict[str, dict[str, str]] = {
    "energy": {
        "what": "Calories (kcal) measure the energy your body gets from food.",
        "why": "Your body needs energy for basic functions (breathing, heartbeat, brain activity) and physical movement.",
        "balanced": "Energy needs depend on age, sex, body size, and activity level. Pair higher-energy snacks with lighter, nutrient-dense meals.",
        "scaling": "Doubling the portion doubles the calories you consume.",
    },
    "protein": {
        "what": "Protein is a macronutrient made of amino acids, the building blocks of tissues.",
        "why": "It supports muscle maintenance, immune function, enzyme production, and helps keep you full longer.",
        "balanced": "Higher protein per serving is generally positive when not accompanied by excessive sodium or saturated fat.",
        "scaling": "Increasing the portion raises protein intake proportionally toward your daily target.",
    },
    "carbohydrates": {
        "what": "Carbohydrates include starches, natural and added sugars, and dietary fibre.",
        "why": "They are your body's primary quick energy source, especially for the brain and active muscles.",
        "balanced": "Quality matters: whole-grain carbohydrates with fibre digest more steadily than refined carbs.",
        "scaling": "Larger portions increase total carbohydrate and energy intake.",
    },
    "total_sugars": {
        "what": "Total sugars combine naturally occurring sugars (like lactose in milk or fructose in fruit) with added sugars.",
        "why": "Knowing total sugar helps you evaluate overall sweetness, though added sugars are the primary target to limit.",
        "balanced": "Check the ingredients list and added sugars line to distinguish whole-food sugars from added sweeteners.",
        "scaling": "Sugar intake scales directly with the amount you eat.",
    },
    "added_sugars": {
        "what": "Added sugars are sugars and syrups added during processing or preparation (not naturally present in whole fruit or milk).",
        "why": "High intake of added sugars contributes calories without essential nutrients and increases risk of dental caries and weight gain.",
        "balanced": "WHO recommends keeping free/added sugars below 10% of daily energy (~50 g/day on a 2000 kcal diet), with <5% (~25 g) offering extra benefit.",
        "scaling": "Even small snacks can use a large share of your daily added sugar limit when eaten in multiple servings.",
    },
    "total_fat": {
        "what": "Total fat includes unsaturated, saturated, and trans fats.",
        "why": "Fats provide essential fatty acids, help absorb fat-soluble vitamins (A, D, E, K), and support cell membranes.",
        "balanced": "WHO advises keeping total fat below 30% of daily energy, favoring unsaturated fats over saturated and trans fats.",
        "scaling": "Fats are calorie-dense (9 kcal/g), so larger portions increase total energy quickly.",
    },
    "saturated_fat": {
        "what": "Saturated fat is commonly found in butter, ghee, palm oil, coconut oil, fatty meats, and full-fat dairy.",
        "why": "Consuming too much saturated fat can raise LDL ('bad') cholesterol over time, increasing cardiovascular risk.",
        "balanced": "WHO recommends keeping saturated fat below 10% of total daily energy (~22 g/day on a 2000 kcal diet).",
        "scaling": "Check whether the label shows per-serving or per-100g saturated fat—eating the whole pack can multiply your intake.",
    },
    "trans_fat": {
        "what": "Trans fats are mainly formed industrially through partial hydrogenation of vegetable oils (and trace amounts occur naturally in ruminant dairy/meat).",
        "why": "Industrially produced trans fats raise LDL cholesterol and lower HDL cholesterol, negatively impacting heart health.",
        "balanced": "WHO and FSSAI recommend keeping trans fat intake below 1% of energy and ideally as close to zero as possible.",
        "scaling": "Note that some jurisdictions allow tiny amounts (<0.5 g or <0.2 g) to be rounded to 0; check ingredients for 'partially hydrogenated oil'.",
    },
    "dietary_fibre": {
        "what": "Dietary fibre is the indigestible part of plant foods (whole grains, vegetables, fruits, legumes, nuts).",
        "why": "It supports digestive health, feeds beneficial gut bacteria, helps steady blood sugar, and improves fullness.",
        "balanced": "Higher fibre is generally beneficial. WHO recommends at least 25 g of naturally occurring dietary fibre per day for adults.",
        "scaling": "Larger portions add fibre, though balance it against calories, sugar, and sodium.",
    },
    "sodium": {
        "what": "Sodium is a mineral found mostly in table salt (sodium chloride) and some food additives like sodium bicarbonate or MSG.",
        "why": "Your body needs small amounts for nerve signals and fluid balance, but excess sodium can raise blood pressure.",
        "balanced": "WHO recommends keeping sodium below 2000 mg/day (~5 g of salt). Never confuse sodium (mg) with salt (g): Salt (g) = Sodium (mg) × 2.5 ÷ 1000.",
        "scaling": "Packaged snacks and instant meals can supply a large share of daily sodium if you eat more than one serving.",
    },
    "cholesterol": {
        "what": "Dietary cholesterol is a fat-like substance found only in animal-derived foods.",
        "why": "Your liver produces most of the cholesterol your body needs. For most people, saturated and trans fats affect blood cholesterol more strongly than dietary cholesterol.",
        "balanced": "300 mg/day is used as a traditional packaged-food reference limit.",
        "scaling": "Cholesterol intake increases proportionally with serving size.",
    },
}


def build_nutrient_assessments(
    label: NutritionLabel,
    active_basis: MeasurementBasis,
    values_map: dict[str, float | None],
) -> list[NutrientAssessment]:
    """Generate deterministic assessments and expandable explanations for all core nutrients."""
    ref_data = load_nutrition_references()["references"]
    primary_col = _select_primary_column(label)

    # Identify fields marked uncertain in the primary column
    uncertain_map: dict[str, bool] = {}
    if primary_col:
        attr_pairs = {
            "energy": "energy_kcal",
            "protein": "protein",
            "carbohydrates": "carbohydrates",
            "total_sugars": "total_sugars",
            "added_sugars": "added_sugars",
            "total_fat": "total_fat",
            "saturated_fat": "saturated_fat",
            "trans_fat": "trans_fat",
            "dietary_fibre": "dietary_fibre",
            "sodium": "sodium",
            "cholesterol": "cholesterol",
        }
        for k, attr in attr_pairs.items():
            nv: NutrientValue | None = getattr(primary_col, attr, None)
            if nv and nv.is_uncertain:
                uncertain_map[k] = True

    basis_phrase = {
        "per_serving": "per serving",
        "per_100g": "per 100 g",
        "per_100ml": "per 100 ml",
        "per_packet": "per packet",
        "unknown": "in the listed basis",
    }[active_basis]

    assessments: list[NutrientAssessment] = []
    ordered_keys = [
        "energy",
        "protein",
        "carbohydrates",
        "total_sugars",
        "added_sugars",
        "total_fat",
        "saturated_fat",
        "trans_fat",
        "dietary_fibre",
        "sodium",
        "cholesterol",
    ]

    for key in ordered_keys:
        ref = ref_data[key]
        amt = values_map.get(key)
        ref_amt = float(ref["reference_amount"])
        unit = ref["unit"]
        daily_pct = calculate_daily_percentage(amt, ref_amt)
        level, level_label = _classify_nutrient(key, daily_pct, ref["reference_type"])
        copy = NUTRIENT_COPY[key]

        ref_type_text = {
            "recommended_intake": "recommended daily intake",
            "maximum_recommended_intake": "maximum recommended daily limit",
            "reference_value": "general daily reference value",
        }[ref["reference_type"]]

        if amt is not None and daily_pct is not None:
            amount_in_product = f"This product provides {amt:g} {unit} of {ref['nutrient_name'].lower()} {basis_phrase}."
            ref_context = (
                f"That represents {daily_pct:g}% of the {ref_amt:g} {unit} {ref_type_text} "
                f"({ref['source_organization']})."
            )
        else:
            amount_in_product = f"{ref['nutrient_name']} was not readable or not declared on this label."
            ref_context = (
                f"The general adult {ref_type_text} is {ref_amt:g} {unit} ({ref['source_organization']})."
            )

        warnings: list[str] = []
        if key == "trans_fat" and amt is not None and amt > 0:
            warnings.append("Contains measurable trans fat; WHO recommends minimizing intake.")
        if key == "sodium" and daily_pct is not None and daily_pct >= 20:
            warnings.append("Contributes 20% or more of the daily maximum sodium guideline.")
        if key == "added_sugars" and daily_pct is not None and daily_pct >= 20:
            warnings.append("Contributes 20% or more of the daily added sugar limit.")
        if uncertain_map.get(key):
            warnings.append("This value was flagged as unclear on the image; please double-check.")

        assessments.append(
            NutrientAssessment(
                key=key,
                display_name=ref["nutrient_name"],
                amount=amt,
                unit=unit,
                basis=active_basis,
                reference_amount=ref_amt,
                reference_unit=unit,
                reference_type=ref["reference_type"],
                daily_percentage=daily_pct,
                assessment_level=level,
                assessment_label=level_label,
                is_uncertain=uncertain_map.get(key, False),
                reference_info=ReferenceInfo(
                    nutrient_name=ref["nutrient_name"],
                    reference_amount=ref_amt,
                    unit=unit,
                    reference_type=ref["reference_type"],
                    applicable_population=ref["applicable_population"],
                    source_organization=ref["source_organization"],
                    source_publication=ref["source_publication"],
                    source_url=ref["source_url"],
                    date_verified=ref["date_verified"],
                ),
                explanation=NutrientExplanation(
                    what_is_it=copy["what"],
                    why_it_matters=copy["why"],
                    amount_in_product=amount_in_product,
                    reference_context=ref_context,
                    balanced_diet_context=copy["balanced"],
                    portion_scaling_note=copy["scaling"],
                ),
                warnings=warnings,
            )
        )

    return assessments


def run_consistency_checks(values: dict[str, float | None]) -> list[ConsistencyCheck]:
    """Check mathematical consistency of extracted nutrition numbers."""
    checks: list[ConsistencyCheck] = []

    energy = values.get("energy")
    protein = values.get("protein")
    carbs = values.get("carbohydrates")
    fat = values.get("total_fat")
    if all(v is not None for v in (energy, protein, carbs, fat)):
        estimated = (protein * 4.0) + (carbs * 4.0) + (fat * 9.0)
        diff = abs(energy - estimated)
        tolerance = max(25.0, energy * 0.25)
        passed = diff <= tolerance
        checks.append(
            ConsistencyCheck(
                check_name="Energy vs. macronutrients",
                passed=passed,
                message=(
                    f"Declared energy ({energy:g} kcal) aligns reasonably with calculated macronutrient energy (~{round(estimated)} kcal)."
                    if passed
                    else f"Declared energy ({energy:g} kcal) differs noticeably from calculated macronutrient energy (~{round(estimated)} kcal). Verify the label values."
                ),
            )
        )

    total_sug = values.get("total_sugars")
    added_sug = values.get("added_sugars")
    if total_sug is not None and added_sug is not None:
        passed = added_sug <= total_sug + 0.5
        checks.append(
            ConsistencyCheck(
                check_name="Added sugars vs. total sugars",
                passed=passed,
                message=(
                    "Added sugars do not exceed total sugars."
                    if passed
                    else f"Added sugars ({added_sug:g} g) exceed total sugars ({total_sug:g} g). Check if the image was misread."
                ),
            )
        )

    total_fat = values.get("total_fat")
    sat_fat = values.get("saturated_fat")
    if total_fat is not None and sat_fat is not None:
        passed = sat_fat <= total_fat + 0.5
        checks.append(
            ConsistencyCheck(
                check_name="Saturated fat vs. total fat",
                passed=passed,
                message=(
                    "Saturated fat does not exceed total fat."
                    if passed
                    else f"Saturated fat ({sat_fat:g} g) exceeds total fat ({total_fat:g} g). Please verify the label."
                ),
            )
        )

    return checks


def analyze_nutrition(label: NutritionLabel) -> tuple[
    MeasurementBasis,
    list[NutrientAssessment],
    dict[str, float | None],
    dict[str, float | None],
    dict[str, float | None],
    list[ConsistencyCheck],
]:
    """Run all deterministic nutrition calculations on an extracted NutritionLabel."""
    per_100, per_serving, per_packet = compute_basis_maps(label)
    primary_col = _select_primary_column(label)

    if any(v is not None for v in per_serving.values()):
        active_basis: MeasurementBasis = "per_serving"
        active_values = per_serving
    elif primary_col and primary_col.basis in ("per_100g", "per_100ml"):
        active_basis = primary_col.basis
        active_values = per_100
    elif any(v is not None for v in per_100.values()):
        active_basis = "per_100g"
        active_values = per_100
    elif any(v is not None for v in per_packet.values()):
        active_basis = "per_packet"
        active_values = per_packet
    else:
        active_basis = "unknown"
        active_values = {k: None for k in per_100}

    assessments = build_nutrient_assessments(label, active_basis, active_values)
    checks = run_consistency_checks(active_values)
    return active_basis, assessments, per_100, per_serving, per_packet, checks
