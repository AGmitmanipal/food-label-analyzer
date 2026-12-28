"""Simple ingredient assessment builder.

No hardcoded ingredient database: uses the assessment returned by Claude during
extraction, plus basic allergen / INS-code detection from the label itself.
"""

from __future__ import annotations

from models.schemas import (
    Ingredient,
    IngredientAssessment,
    IngredientCategoryLevel,
    NutritionLabel,
)

CATEGORY_LABELS: dict[IngredientCategoryLevel, str] = {
    "generally_beneficial": "Generally beneficial",
    "neutral_or_functional": "Neutral or functional",
    "consider_limiting": "Consider limiting",
    "allergen_awareness": "Allergen awareness",
    "insufficient_information": "Insufficient information",
}


def _match_declared_allergen(name: str, declared: list[str]) -> str | None:
    lower = name.lower()
    for allergen in declared:
        if allergen and allergen.lower() in lower:
            return f"Matches declared allergen: {allergen}."
    return None


def analyze_single_ingredient(
    ingredient: Ingredient,
    declared_allergens: list[str],
) -> IngredientAssessment:
    """Turn an extracted Ingredient into an IngredientAssessment without hardcoded rules."""
    name = ingredient.name.strip()
    allergen_info = ingredient.allergen_note or _match_declared_allergen(name, declared_allergens)

    category: IngredientCategoryLevel = (
        ingredient.assessment_category
        or ("allergen_awareness" if allergen_info else None)
        or ("neutral_or_functional" if ingredient.ins_or_e_code else None)
        or "insufficient_information"
    )
    if allergen_info and category == "neutral_or_functional":
        category = "allergen_awareness"

    uncertainty_note = None
    if ingredient.percentage_declared is None:
        uncertainty_note = "Exact quantity is not declared on the label."

    return IngredientAssessment(
        name=name,
        common_name=name,
        purpose_in_product=ingredient.purpose or (
            f"Food additive ({ingredient.ins_or_e_code})"
            if ingredient.ins_or_e_code
            else "Listed ingredient in this product."
        ),
        ingredient_category="Food additive" if ingredient.ins_or_e_code else "Ingredient",
        assessment_category=category,
        assessment_label=CATEGORY_LABELS[category],
        nutritional_contribution=(
            f"Declared at {ingredient.percentage_declared:g}% of product."
            if ingredient.percentage_declared is not None
            else "Exact contribution depends on quantity used."
        ),
        potential_concerns=(
            "Check allergen declaration before consuming." if allergen_info else None
        ),
        allergen_info=allergen_info,
        plain_language_explanation=(
            ingredient.explanation
            or "Extracted directly from the food label."
        ),
        evidence_source=None,
        ins_or_e_code=ingredient.ins_or_e_code,
        uncertainty_note=uncertainty_note,
    )


def analyze_ingredients(label: NutritionLabel) -> list[IngredientAssessment]:
    """Assess every ingredient extracted from the label."""
    return [
        analyze_single_ingredient(ing, label.declared_allergens)
        for ing in label.ingredients
        if ing.name and ing.name.strip()
    ]
