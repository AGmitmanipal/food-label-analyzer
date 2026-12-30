"""Pydantic schemas for extraction, analysis, scoring, and API responses."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator

AllowedUnit = Literal["g", "mg", "mcg", "µg", "kcal", "kJ", "%", "ml", "IU"]
MeasurementBasis = Literal["per_serving", "per_100g", "per_100ml", "per_packet", "unknown"]
ReferenceType = Literal["recommended_intake", "maximum_recommended_intake", "reference_value"]
AssessmentLevel = Literal[
    "low",
    "moderate",
    "high",
    "beneficial",
    "neutral",
    "unknown",
]
IngredientCategoryLevel = Literal[
    "generally_beneficial",
    "neutral_or_functional",
    "consider_limiting",
    "allergen_awareness",
    "insufficient_information",
]

VALID_UNITS = {"g", "mg", "mcg", "µg", "kcal", "kj", "kJ", "%", "ml", "IU", "iu"}


class NutrientValue(BaseModel):
    """A single nutrient measurement preserving its original unit."""

    name: str
    amount: float | None = None
    unit: str | None = None
    basis: MeasurementBasis = "unknown"
    raw_text: str | None = None
    is_uncertain: bool = False

    @field_validator("amount")
    @classmethod
    def check_non_negative(cls, v: float | None) -> float | None:
        if v is not None and v < 0:
            raise ValueError("Nutrient amount cannot be negative")
        return v

    @field_validator("unit")
    @classmethod
    def normalize_unit(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        lower_map = {
            "g": "g",
            "gram": "g",
            "grams": "g",
            "mg": "mg",
            "milligram": "mg",
            "milligrams": "mg",
            "mcg": "mcg",
            "µg": "mcg",
            "ug": "mcg",
            "kcal": "kcal",
            "cal": "kcal",
            "calories": "kcal",
            "kj": "kJ",
            "%": "%",
            "ml": "ml",
            "iu": "IU",
        }
        normalized = lower_map.get(cleaned.lower(), cleaned)
        if normalized not in VALID_UNITS:
            raise ValueError(f"Invalid nutrient unit: {cleaned}")
        return normalized


class ServingInformation(BaseModel):
    """Serving and package quantity metadata extracted from the label."""

    serving_size_amount: float | None = None
    serving_size_unit: str | None = None
    serving_description: str | None = None
    servings_per_container: float | None = None
    net_quantity_amount: float | None = None
    net_quantity_unit: str | None = None
    primary_basis: MeasurementBasis = "unknown"
    available_bases: list[MeasurementBasis] = Field(default_factory=list)

    @field_validator("serving_size_amount", "servings_per_container", "net_quantity_amount")
    @classmethod
    def check_positive_if_present(cls, v: float | None) -> float | None:
        if v is not None and v <= 0:
            raise ValueError("Serving or quantity value must be greater than zero")
        return v

    @model_validator(mode="after")
    def check_serving_consistency(self) -> "ServingInformation":
        # Warn/normalize only if units match and values are obviously impossible (>100000x mismatch)
        if (
            self.serving_size_amount
            and self.net_quantity_amount
            and self.serving_size_unit
            and self.net_quantity_unit
            and self.serving_size_unit.lower() == self.net_quantity_unit.lower()
        ):
            if self.serving_size_amount > self.net_quantity_amount * 1.05:
                raise ValueError(
                    "Serving size cannot exceed the declared net package quantity"
                )
        return self


class NutritionColumn(BaseModel):
    """Represents one column from a multi-column nutrition facts table."""

    basis: MeasurementBasis = "unknown"
    basis_label: str | None = None
    energy_kcal: NutrientValue | None = None
    energy_kj: NutrientValue | None = None
    protein: NutrientValue | None = None
    carbohydrates: NutrientValue | None = None
    total_sugars: NutrientValue | None = None
    added_sugars: NutrientValue | None = None
    total_fat: NutrientValue | None = None
    saturated_fat: NutrientValue | None = None
    trans_fat: NutrientValue | None = None
    dietary_fibre: NutrientValue | None = None
    sodium: NutrientValue | None = None
    salt: NutrientValue | None = None
    cholesterol: NutrientValue | None = None
    vitamins_and_minerals: list[NutrientValue] = Field(default_factory=list)


class Ingredient(BaseModel):
    """Extracted ingredient entry with optional plain-language assessment from Claude."""

    name: str
    ins_or_e_code: str | None = None
    percentage_declared: float | None = None
    purpose: str | None = None
    assessment_category: IngredientCategoryLevel | None = None
    explanation: str | None = None
    allergen_note: str | None = None
    notes: str | None = None


class NutritionLabel(BaseModel):
    """Structured representation of a packaged food label extracted by Claude."""

    is_food_label: bool = True
    rejection_reason: str | None = None
    product_name: str | None = None
    brand: str | None = None
    product_category: str | None = None
    serving_info: ServingInformation = Field(default_factory=ServingInformation)
    nutrition_columns: list[NutritionColumn] = Field(default_factory=list)
    ingredients: list[Ingredient] = Field(default_factory=list)
    ingredients_raw_text: str | None = None
    declared_allergens: list[str] = Field(default_factory=list)
    may_contain_allergens: list[str] = Field(default_factory=list)
    additives: list[str] = Field(default_factory=list)
    manufacturer_claims: list[str] = Field(default_factory=list)
    uncertain_fields: list[str] = Field(default_factory=list)
    image_quality_notes: str | None = None
    extraction_confidence: Literal["high", "medium", "low"] = "medium"

    @model_validator(mode="after")
    def validate_plausible_values(self) -> "NutritionLabel":
        for col in self.nutrition_columns:
            # Physical plausibility checks for per-100g/per-100ml columns
            if col.basis in ("per_100g", "per_100ml"):
                for attr in (
                    "protein",
                    "carbohydrates",
                    "total_sugars",
                    "added_sugars",
                    "total_fat",
                    "saturated_fat",
                    "trans_fat",
                    "dietary_fibre",
                ):
                    nv: NutrientValue | None = getattr(col, attr, None)
                    if nv and nv.amount is not None and nv.unit == "g" and nv.amount > 100.5:
                        raise ValueError(
                            f"Impossible value: {attr} cannot exceed 100g per 100g/ml"
                        )
                if (
                    col.energy_kcal
                    and col.energy_kcal.amount is not None
                    and col.energy_kcal.amount > 950
                ):
                    raise ValueError(
                        "Impossible value: energy per 100g/ml cannot exceed 950 kcal"
                    )
        return self


class NutrientExplanation(BaseModel):
    """Expandable plain-language explanation for a single nutrient."""

    what_is_it: str
    why_it_matters: str
    amount_in_product: str
    reference_context: str
    balanced_diet_context: str
    portion_scaling_note: str


class ReferenceInfo(BaseModel):
    """Authoritative reference benchmark metadata."""

    nutrient_name: str
    reference_amount: float
    unit: str
    reference_type: ReferenceType
    applicable_population: str
    source_organization: str
    source_publication: str
    source_url: str
    date_verified: str


class NutrientAssessment(BaseModel):
    """Deterministic assessment for a single nutrient."""

    key: str
    display_name: str
    amount: float | None = None
    unit: str | None = None
    basis: MeasurementBasis = "unknown"
    reference_amount: float | None = None
    reference_unit: str | None = None
    reference_type: ReferenceType | None = None
    daily_percentage: float | None = None
    assessment_level: AssessmentLevel = "unknown"
    assessment_label: str = "Not available"
    is_uncertain: bool = False
    reference_info: ReferenceInfo | None = None
    explanation: NutrientExplanation | None = None
    warnings: list[str] = Field(default_factory=list)


class IngredientAssessment(BaseModel):
    """Structured analysis of a single ingredient."""

    name: str
    common_name: str
    purpose_in_product: str
    ingredient_category: str
    assessment_category: IngredientCategoryLevel
    assessment_label: str
    nutritional_contribution: str
    potential_concerns: str | None = None
    allergen_info: str | None = None
    plain_language_explanation: str
    evidence_source: str | None = None
    ins_or_e_code: str | None = None
    uncertainty_note: str | None = None


class ScoreFactor(BaseModel):
    """A positive or negative factor contributing to the nutrition score."""

    nutrient: str
    impact: Literal["positive", "negative"]
    points: int
    value_description: str
    reason: str


class NutritionScore(BaseModel):
    """Application-specific nutrition estimate and its limitations."""

    methodology_name: str
    methodology_version: str
    methodology_source_url: str
    product_category_used: str
    basis_used: MeasurementBasis = "unknown"
    is_available: bool = False
    unavailable_reason: str | None = None
    estimate_grade: Literal["A", "B", "C", "D", "E"] | None = None
    raw_points: int | None = None
    display_score_0_100: int | None = None
    display_score_label: str = "Application-specific 0–100 view derived from approximation points"
    summary: str
    positive_factors: list[ScoreFactor] = Field(default_factory=list)
    negative_factors: list[ScoreFactor] = Field(default_factory=list)
    calculation_breakdown: list[str] = Field(default_factory=list)
    missing_inputs: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ConsumptionGuidance(BaseModel):
    """Plain-language, non-medical consumption guidance."""

    consumption_suitability: Literal["regular", "moderate", "occasional", "insufficient_data"]
    suitability_label: str
    plain_language_summary: str
    nutrients_to_watch: list[str] = Field(default_factory=list)
    nutritional_strengths: list[str] = Field(default_factory=list)
    nutritional_limitations: list[str] = Field(default_factory=list)
    portion_considerations: list[str] = Field(default_factory=list)
    suggested_alternatives: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "This report provides general nutritional information for educational purposes only. "
        "It is not medical advice, and individual dietary needs vary."
    )


class ConsistencyCheck(BaseModel):
    """Result of a mathematical consistency check on label values."""

    check_name: str
    passed: bool
    message: str


class TokenUsageSummary(BaseModel):
    """API token usage tracked without logging any user content."""

    input_tokens: int = 0
    output_tokens: int = 0
    model: str | None = None


class AnalysisResponse(BaseModel):
    """Complete JSON response returned by POST /api/analyze and /api/recalculate."""

    product_name: str | None = None
    brand: str | None = None
    product_category: str | None = None
    extracted_label: NutritionLabel
    active_basis: MeasurementBasis = "unknown"
    nutrient_assessments: list[NutrientAssessment] = Field(default_factory=list)
    per_100_nutrients: dict[str, float | None] = Field(default_factory=dict)
    per_serving_nutrients: dict[str, float | None] = Field(default_factory=dict)
    per_packet_nutrients: dict[str, float | None] = Field(default_factory=dict)
    ingredient_assessments: list[IngredientAssessment] = Field(default_factory=list)
    nutrition_score: NutritionScore
    consumption_guidance: ConsumptionGuidance
    consistency_checks: list[ConsistencyCheck] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    uncertain_information: list[str] = Field(default_factory=list)
    token_usage: TokenUsageSummary = Field(default_factory=TokenUsageSummary)
    disclaimer: str = (
        "Uploaded images are processed via the Anthropic API and deleted immediately after analysis. "
        "Nutritional assessments are general estimates based on WHO, FSSAI, and ICMR-NIN references."
    )


class ErrorResponse(BaseModel):
    """Consistent error response payload."""

    error_code: str
    message: str
    suggestion: str | None = None
