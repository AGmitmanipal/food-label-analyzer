"""Tests for deterministic nutrition calculations, scoring, and schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.schemas import NutrientValue, NutritionColumn, NutritionLabel
from pipeline.ingredient_analyzer import analyze_ingredients
from pipeline.nutrition_analyzer import (
    analyze_nutrition,
    calculate_daily_percentage,
    convert_unit,
)
from pipeline.score_calculator import calculate_nutrition_score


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


def test_nutri_score_is_reproducible_and_handles_missing(sample_label):
    _, _, per_100, _, _, _ = analyze_nutrition(sample_label)
    score1 = calculate_nutrition_score(sample_label, per_100, basis_used="per_100g")
    score2 = calculate_nutrition_score(sample_label, per_100, basis_used="per_100g")

    assert score1.is_available is True
    assert score1.official_grade == score2.official_grade
    assert score1.raw_points == score2.raw_points
    assert 0 <= score1.display_score_0_100 <= 100

    # Partial label (only energy listed) should still produce a transparent partial score
    partial = {"energy": 200.0, "total_sugars": None, "saturated_fat": None, "sodium": None}
    partial_score = calculate_nutrition_score(sample_label, partial, basis_used="per_100g")
    assert partial_score.is_available is True
    assert partial_score.official_grade is not None
    assert any("Partial label score" in lim for lim in partial_score.limitations)

    # Literally zero scoreable nutrients → unavailable
    empty = {"energy": None, "total_sugars": None, "saturated_fat": None, "sodium": None, "dietary_fibre": None, "protein": None}
    no_score = calculate_nutrition_score(sample_label, empty, basis_used="per_100g")
    assert no_score.is_available is False
    assert no_score.official_grade is None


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
