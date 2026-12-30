"""End-to-end LabelLens analysis pipeline."""

from __future__ import annotations

import logging

from models.schemas import (
    AnalysisResponse,
    ConsumptionGuidance,
    NutrientAssessment,
    NutritionLabel,
    NutritionScore,
    TokenUsageSummary,
)
from pipeline.file_upload import delete_file, upload_validated_image
from pipeline.image_validator import validate_image
from pipeline.ingredient_analyzer import analyze_ingredients
from pipeline.label_extractor import extract_label
from pipeline.nutrition_analyzer import analyze_nutrition
from pipeline.score_calculator import calculate_nutrition_score, infer_score_basis

logger = logging.getLogger(__name__)


def build_consumption_guidance(
    label: NutritionLabel,
    assessments: list[NutrientAssessment],
    score: NutritionScore,
) -> ConsumptionGuidance:
    """Generate practical, non-medical, evidence-based consumption guidance."""
    strengths: list[str] = []
    limitations: list[str] = []
    watch: list[str] = []
    portion_notes: list[str] = []
    alternatives: list[str] = []

    by_key = {a.key: a for a in assessments}

    protein = by_key.get("protein")
    fibre = by_key.get("dietary_fibre")
    added_sug = by_key.get("added_sugars")
    sat_fat = by_key.get("saturated_fat")
    sodium = by_key.get("sodium")
    trans_fat = by_key.get("trans_fat")

    if protein and protein.daily_percentage is not None and protein.daily_percentage >= 10:
        strengths.append(f"Provides {protein.amount:g} g protein ({protein.daily_percentage:g}% of daily reference).")
    if fibre and fibre.daily_percentage is not None and fibre.daily_percentage >= 10:
        strengths.append(f"Good source of dietary fibre ({fibre.amount:g} g, {fibre.daily_percentage:g}% of daily reference).")
    if sodium and sodium.daily_percentage is not None and sodium.daily_percentage < 10:
        strengths.append(f"Low sodium contribution ({sodium.amount:g} mg, {sodium.daily_percentage:g}% of daily max).")
    if added_sug and added_sug.daily_percentage is not None and added_sug.daily_percentage < 5:
        strengths.append(f"Low added sugars ({added_sug.amount:g} g).")

    if added_sug and added_sug.daily_percentage is not None and added_sug.daily_percentage >= 15:
        watch.append(f"Added sugars ({added_sug.amount:g} g — {added_sug.daily_percentage:g}% of daily max)")
        limitations.append("High share of added sugars can quickly add up over the day.")
        alternatives.append("Look for unsweetened or lower-added-sugar versions of this product category.")
    if sodium and sodium.daily_percentage is not None and sodium.daily_percentage >= 15:
        watch.append(f"Sodium ({sodium.amount:g} mg — {sodium.daily_percentage:g}% of daily max)")
        limitations.append("Notable sodium content relative to the WHO 2000 mg/day guideline.")
        alternatives.append("Compare similar brands for lower sodium per 100 g/ml.")
    if sat_fat and sat_fat.daily_percentage is not None and sat_fat.daily_percentage >= 15:
        watch.append(f"Saturated fat ({sat_fat.amount:g} g — {sat_fat.daily_percentage:g}% of daily max)")
        limitations.append("Notable saturated fat relative to the 22 g/day guideline.")
        alternatives.append("Choose options made with unsaturated oils (e.g., sunflower, olive, or canola) and lower saturated fat.")
    if trans_fat and trans_fat.amount is not None and trans_fat.amount > 0:
        watch.append(f"Trans fat ({trans_fat.amount:g} g)")
        limitations.append("Contains measurable trans fat; WHO recommends minimizing intake.")

    if fibre and fibre.daily_percentage is not None and fibre.daily_percentage < 5:
        limitations.append("Low in dietary fibre; pairing with fruit, vegetables, or whole grains can improve balance.")
    if not alternatives:
        alternatives.append("Whole, minimally processed foods with shorter ingredient lists and higher fibre are often good everyday staples.")

    serving = label.serving_info
    if serving.serving_size_amount and serving.serving_size_unit:
        portion_notes.append(
            f"Check how your actual portion compares to the declared serving size ({serving.serving_size_amount:g} {serving.serving_size_unit})."
        )
    if serving.servings_per_container and serving.servings_per_container > 1.5:
        portion_notes.append(
            f"This package contains roughly {serving.servings_per_container:g} servings; eating the whole pack multiplies your nutrient intake."
        )
    else:
        portion_notes.append(
            "Use the interactive portion calculator below to see how changing your serving size affects daily reference percentages."
        )

    if not score.is_available or score.estimate_grade is None:
        suitability = "insufficient_data"
        suitability_label = "Insufficient data for overall estimate"
        summary = (
            "Some required nutritional values were missing, unreadable, uncertain, or not expressed on a known per-100 basis, "
            "so an overall estimate is unavailable. "
            "Review the available nutrients and ingredients below."
        )
    elif score.estimate_grade in ("A", "B"):
        suitability = "regular"
        suitability_label = "Relatively favorable in this approximate estimate"
        summary = (
            f"The LabelLens estimate is {score.estimate_grade}, based on the measured nutrients per 100 g/ml. "
            "This simplified estimate is not an official Nutri-Score or personalized dietary advice."
        )
    elif score.estimate_grade == "C":
        suitability = "moderate"
        suitability_label = "Mixed profile in this approximate estimate"
        summary = (
            "The LabelLens estimate is C, indicating a mixed profile in the measured nutrients. "
            "This simplified estimate is not an official Nutri-Score or personalized dietary advice."
        )
    else:
        suitability = "occasional"
        suitability_label = "Less favorable in this approximate estimate"
        summary = (
            f"The LabelLens estimate is {score.estimate_grade}, reflecting higher levels of some nutrients to limit "
            "relative to measured positive factors. This is not personalized dietary advice."
        )

    return ConsumptionGuidance(
        consumption_suitability=suitability,  # type: ignore[arg-type]
        suitability_label=suitability_label,
        plain_language_summary=summary,
        nutrients_to_watch=watch,
        nutritional_strengths=strengths,
        nutritional_limitations=limitations,
        portion_considerations=portion_notes,
        suggested_alternatives=alternatives,
    )


def _collect_missing_fields(assessments: list[NutrientAssessment], label: NutritionLabel) -> list[str]:
    missing = [a.display_name for a in assessments if a.amount is None]
    if not label.ingredients:
        missing.append("Ingredients list")
    if label.serving_info.serving_size_amount is None:
        missing.append("Serving size")
    if label.serving_info.net_quantity_amount is None:
        missing.append("Net package quantity")
    return missing


def build_analysis_response(
    label: NutritionLabel,
    token_usage: TokenUsageSummary | None = None,
) -> AnalysisResponse:
    """Run all deterministic analysis stages from an extracted NutritionLabel."""
    active_basis, assessments, per_100, per_serving, per_packet, checks = analyze_nutrition(label)
    score_basis = infer_score_basis(label)
    score = calculate_nutrition_score(label, per_100, basis_used=score_basis)
    ingredient_assessments = analyze_ingredients(label)
    guidance = build_consumption_guidance(label, assessments, score)
    missing = _collect_missing_fields(assessments, label)

    uncertain = list(label.uncertain_fields)
    if label.image_quality_notes:
        uncertain.append(f"Image note: {label.image_quality_notes}")

    return AnalysisResponse(
        product_name=label.product_name,
        brand=label.brand,
        product_category=label.product_category,
        extracted_label=label,
        active_basis=active_basis,
        nutrient_assessments=assessments,
        per_100_nutrients=per_100,
        per_serving_nutrients=per_serving,
        per_packet_nutrients=per_packet,
        ingredient_assessments=ingredient_assessments,
        nutrition_score=score,
        consumption_guidance=guidance,
        consistency_checks=checks,
        missing_information=missing,
        uncertain_information=uncertain,
        token_usage=token_usage or TokenUsageSummary(),
    )


def run_pipeline(
    primary_file,
    *,
    client=None,
    model: str | None = None,
) -> AnalysisResponse:
    """Validate, upload to Anthropic Files API, extract, always clean up, and analyze."""
    validated_image = validate_image(primary_file)
    file_id: str | None = None
    try:
        file_id = upload_validated_image(validated_image, client=client)
        label, token_usage = extract_label(file_id, client=client, model=model)
        return build_analysis_response(label, token_usage=token_usage)
    finally:
        # Always attempt cleanup of the uploaded file, even on extraction error.
        if file_id:
            delete_file(file_id, client=client)


def recalculate_from_label(label: NutritionLabel) -> AnalysisResponse:
    """Recalculate all assessments locally from user-corrected label data (0 API calls)."""
    return build_analysis_response(label, token_usage=TokenUsageSummary())
