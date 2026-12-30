"""Tests for deterministic nutrition calculations, scoring, and schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.schemas import NutrientValue, NutritionColumn, NutritionLabel
from pipeline.ingredient_analyzer import analyze_ingredients
from pipeline.nutrition_analyzer import (
    analyze_nutrition,
    calculate_daily_percentage,
    compute_basis_maps,
    convert_unit,
)
from pipeline.score_calculator import calculate_nutrition_score, infer_score_basis


COMPLETE_PER_100 = {
    "energy": 200.0,
    "total_sugars": 5.0,
    "saturated_fat": 1.0,
    "sodium": 100.0,
    "dietary_fibre": 3.0,
    "protein": 4.0,
}


def test_unit_conversions():
    assert round(convert_unit(1000, "mg", "g"), 4) == 1.0
    assert round(convert_unit(2.5, "g", "mg"), 4) == 2500.0
    assert round(convert_unit(418.4, "kJ", "kcal"), 2) == 100.0
    assert convert_unit(50, "%", "g") is None
    assert convert_unit(None, "g", "mg") is None


def test_daily_percentage_handles_edge_cases():
    assert calculate_daily_percentage(25.0, 50.0) == 50.0
    assert calculate_daily_percentage(None, 50.0) is None
    assert calculate_daily_percentage(10.0, 0.0) is None
    assert calculate_daily_percentage(-5.0, 50.0) is None


def test_schema_rejects_negative_and_impossible_values():
    with pytest.raises(ValidationError):
        NutrientValue(name="Sugar", amount=-2.0, unit="g")

    with pytest.raises(ValidationError):
        NutritionLabel(
            nutrition_columns=[
                NutritionColumn(
                    basis="per_100g",
                    protein=NutrientValue(name="Protein", amount=120.0, unit="g", basis="per_100g"),
                )
            ]
        )


def test_per_serving_and_whole_packet_derivation(sample_label):
    active_basis, assessments, per_100, per_serving, per_packet, checks = analyze_nutrition(sample_label)

    assert active_basis == "per_serving"
    assert per_serving["energy"] == pytest.approx(135.0, rel=1e-2)
    assert per_serving["sodium"] == pytest.approx(108.0, rel=1e-2)
    assert per_packet["energy"] == pytest.approx(675.0, rel=1e-2)
    assert per_packet["protein"] == pytest.approx(13.5, rel=1e-2)
    assert len(assessments) == 11
    assert any(c.passed for c in checks)


def test_unknown_serving_unit_does_not_create_a_per_100_basis():
    label = NutritionLabel(
        product_category="biscuits",
        serving_info={"serving_size_amount": 2.0},
        nutrition_columns=[
            NutritionColumn(
                basis="per_serving",
                energy_kcal=NutrientValue(name="Energy", amount=100.0, unit="kcal"),
                protein=NutrientValue(name="Protein", amount=2.0, unit="g"),
            )
        ],
    )

    per_100, _, _ = compute_basis_maps(label)

    assert per_100["energy"] is None
    assert per_100["protein"] is None
    assert infer_score_basis(label) == "unknown"
    score = calculate_nutrition_score(label, per_100, basis_used=infer_score_basis(label))
    assert score.is_available is False
    assert any("basis" in value.lower() for value in score.missing_inputs)


def test_per_100_derivation_requires_compatible_mass_or_volume_units():
    label = NutritionLabel(
        product_category="biscuits",
        serving_info={"serving_size_amount": 50.0, "serving_size_unit": "g"},
        nutrition_columns=[
            NutritionColumn(
                basis="per_serving",
                energy_kj=NutrientValue(name="Energy", amount=418.4, unit="kJ"),
                total_sugars=NutrientValue(name="Total sugars", amount=2.5, unit="g"),
                saturated_fat=NutrientValue(name="Saturated fat", amount=0.5, unit="g"),
                salt=NutrientValue(name="Salt", amount=0.125, unit="g"),
                dietary_fibre=NutrientValue(name="Dietary fibre", amount=1.5, unit="g"),
                protein=NutrientValue(name="Protein", amount=2.0, unit="g"),
            )
        ],
    )

    per_100, _, _ = compute_basis_maps(label)
    score = calculate_nutrition_score(label, per_100, basis_used=infer_score_basis(label))

    assert per_100["energy"] == pytest.approx(200.0)
    assert per_100["sodium"] == pytest.approx(100.0)
    assert score.is_available is True
    assert score.basis_used == "per_100g"


def test_approximate_score_requires_every_nutrient_and_rejects_uncertain_values(sample_label):
    _, _, per_100, _, _, _ = analyze_nutrition(sample_label)
    score1 = calculate_nutrition_score(sample_label, per_100, basis_used="per_100g")
    score2 = calculate_nutrition_score(sample_label, per_100, basis_used="per_100g")

    assert score1.is_available is True
    assert score1.estimate_grade == score2.estimate_grade
    assert score1.raw_points == score2.raw_points
    assert 0 <= score1.display_score_0_100 <= 100
    assert "official_grade" not in score1.model_dump()
    assert "not an official Nutri-Score" in score1.summary

    protein_only = {key: None for key in COMPLETE_PER_100}
    protein_only["protein"] = 20.0
    protein_score = calculate_nutrition_score(
        sample_label, protein_only, basis_used="per_100g"
    )
    assert protein_score.is_available is False
    assert protein_score.estimate_grade is None
    assert "Energy" in protein_score.unavailable_reason
    assert "Total sugars" in protein_score.unavailable_reason
    assert "Saturated fat" in protein_score.unavailable_reason
    assert "Sodium or salt" in protein_score.unavailable_reason
    assert "Dietary fibre" in protein_score.unavailable_reason

    sample_label.nutrition_columns[0].protein.is_uncertain = True
    uncertain_score = calculate_nutrition_score(sample_label, per_100, basis_used="per_100g")
    assert uncertain_score.is_available is False
    assert "Protein — marked uncertain" in uncertain_score.missing_inputs


def test_zero_values_are_present_and_added_sugar_does_not_replace_total_sugars():
    zeros = {key: 0.0 for key in COMPLETE_PER_100}
    zero_score = calculate_nutrition_score(
        NutritionLabel(product_category="biscuits"), zeros, basis_used="per_100g"
    )
    assert zero_score.is_available is True
    assert zero_score.estimate_grade is not None
    assert zero_score.missing_inputs == []

    without_total_sugars = dict(COMPLETE_PER_100)
    without_total_sugars["total_sugars"] = None
    without_total_sugars["added_sugars"] = 0.0
    missing_sugar_score = calculate_nutrition_score(
        NutritionLabel(product_category="biscuits"),
        without_total_sugars,
        basis_used="per_100g",
    )
    assert missing_sugar_score.is_available is False
    assert "Total sugars — missing or unreadable" in missing_sugar_score.missing_inputs


def test_food_category_uses_explicit_names_and_rejects_unsupported_categories():
    chocolate = calculate_nutrition_score(
        NutritionLabel(product_category="Chocolate"), COMPLETE_PER_100, basis_used="per_100g"
    )
    steak = calculate_nutrition_score(
        NutritionLabel(product_category="steak"), COMPLETE_PER_100, basis_used="per_100g"
    )
    tea = calculate_nutrition_score(
        NutritionLabel(product_category="green tea"),
        COMPLETE_PER_100,
        basis_used="per_100ml",
    )
    unknown = calculate_nutrition_score(
        NutritionLabel(product_category="mystery product"),
        COMPLETE_PER_100,
        basis_used="per_100g",
    )
    unknown_basis = calculate_nutrition_score(
        NutritionLabel(product_category="biscuits"),
        COMPLETE_PER_100,
        basis_used="unknown",
    )
    mismatched_basis = calculate_nutrition_score(
        NutritionLabel(
            product_category="biscuits",
            nutrition_columns=[NutritionColumn(basis="per_100ml")],
        ),
        COMPLETE_PER_100,
        basis_used="per_100g",
    )

    assert chocolate.product_category_used.startswith("General solid foods")
    assert chocolate.is_available is True
    assert "Beverages" not in steak.product_category_used
    assert steak.is_available is False
    assert tea.product_category_used.startswith("Beverages")
    assert tea.is_available is True
    assert unknown.is_available is False
    assert "Unsupported or unclear category" in unknown.unavailable_reason
    assert unknown_basis.is_available is False
    assert any("basis" in value.lower() for value in unknown_basis.missing_inputs)
    assert mismatched_basis.is_available is False


def test_ingredient_analysis_is_dynamic(sample_label):
    sample_label.ingredients[0].assessment_category = "generally_beneficial"
    sample_label.ingredients[0].explanation = "Whole grain source of fibre."
    results = analyze_ingredients(sample_label)
    assert len(results) == len(sample_label.ingredients)
    by_name = {r.name: r for r in results}

    assert by_name["Whole grain rolled oats"].assessment_category == "generally_beneficial"
    assert by_name["Soy lecithin"].assessment_category == "allergen_awareness"
    assert "soy" in (by_name["Soy lecithin"].allergen_info or "").lower()
    assert by_name["Sodium bicarbonate"].assessment_category == "neutral_or_functional"
    assert by_name["Sugar"].assessment_category == "insufficient_information"
    assert "not declared" in (by_name["Sugar"].uncertainty_note or "")
