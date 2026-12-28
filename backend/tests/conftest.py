"""Shared sample nutrition fixtures for backend tests."""

from __future__ import annotations

import io
from PIL import Image
import pytest

from models.schemas import (
    Ingredient,
    NutrientValue,
    NutritionColumn,
    NutritionLabel,
    ServingInformation,
)


def make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (200, 200), color: str = "white") -> bytes:
    buf = io.BytesIO()
    mode = "RGB" if fmt.upper() in ("JPEG", "WEBP") else "RGBA"
    img = Image.new(mode, size, color)
    img.save(buf, format=fmt.upper())
    return buf.getvalue()


@pytest.fixture
def sample_label() -> NutritionLabel:
    return NutritionLabel(
        is_food_label=True,
        product_name="Whole Grain Oat Biscuits",
        brand="HarvestPure",
        product_category="biscuits",
        serving_info=ServingInformation(
            serving_size_amount=30.0,
            serving_size_unit="g",
            serving_description="3 biscuits (30 g)",
            servings_per_container=5.0,
            net_quantity_amount=150.0,
            net_quantity_unit="g",
            primary_basis="per_100g",
            available_bases=["per_100g", "per_serving"],
        ),
        nutrition_columns=[
            NutritionColumn(
                basis="per_100g",
                energy_kcal=NutrientValue(name="Energy", amount=450.0, unit="kcal", basis="per_100g"),
                protein=NutrientValue(name="Protein", amount=9.0, unit="g", basis="per_100g"),
                carbohydrates=NutrientValue(name="Carbohydrates", amount=62.0, unit="g", basis="per_100g"),
                total_sugars=NutrientValue(name="Total Sugars", amount=18.0, unit="g", basis="per_100g"),
                added_sugars=NutrientValue(name="Added Sugars", amount=15.0, unit="g", basis="per_100g"),
                total_fat=NutrientValue(name="Total Fat", amount=18.0, unit="g", basis="per_100g"),
                saturated_fat=NutrientValue(name="Saturated Fat", amount=6.0, unit="g", basis="per_100g"),
                trans_fat=NutrientValue(name="Trans Fat", amount=0.0, unit="g", basis="per_100g"),
                dietary_fibre=NutrientValue(name="Dietary Fibre", amount=6.5, unit="g", basis="per_100g"),
                sodium=NutrientValue(name="Sodium", amount=360.0, unit="mg", basis="per_100g"),
            ),
        ],
        ingredients=[
            Ingredient(name="Whole grain rolled oats", percentage_declared=42.0),
            Ingredient(name="Wheat flour"),
            Ingredient(name="Sugar"),
            Ingredient(name="Palm oil"),
            Ingredient(name="Soy lecithin", ins_or_e_code="INS 322"),
            Ingredient(name="Sodium bicarbonate", ins_or_e_code="INS 500"),
            Ingredient(name="Salt"),
        ],
        declared_allergens=["Wheat", "Soy"],
        may_contain_allergens=["Tree nuts"],
        additives=["INS 322", "INS 500"],
        manufacturer_claims=["Source of Fibre"],
        extraction_confidence="high",
    )
