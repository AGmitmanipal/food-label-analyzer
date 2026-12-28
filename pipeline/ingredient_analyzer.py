"""Deterministic ingredient-by-ingredient analysis using safe, non-alarmist rules."""

from __future__ import annotations

import re

from models.schemas import (
    Ingredient,
    IngredientAssessment,
    IngredientCategoryLevel,
    NutritionLabel,
)

# Verified general food science knowledge base for common ingredients and INS/E-numbers.
# Deliberately neutral and evidence-informed; never claims additives are automatically harmful.
KNOWN_INGREDIENTS: list[dict] = [
    {
        "patterns": [r"\bwhole\s*wheat\b", r"\bwholegrain\b", r"\bwhole\s*grain\b", r"\boats?\b", r"\brolled\s*oats\b", r"\bbrown\s*rice\b", r"\bragi\b", r"\bmillet\b", r"\bbarley\b"],
        "common_name": "Whole grain",
        "purpose": "Primary grain base providing structure, texture, and slow-digesting carbohydrates.",
        "category": "Grain / Flour",
        "assessment": "generally_beneficial",
        "label": "Generally beneficial",
        "nutrition": "Contributes dietary fibre, B vitamins, minerals, and complex carbohydrates.",
        "concerns": None,
        "allergen": "Wheat, oats (if cross-contacted), and barley contain gluten.",
        "explanation": "Whole grains retain the bran, germ, and endosperm, offering more fibre and micronutrients than refined grains.",
        "source": "WHO Carbohydrate intake guideline (2023)",
    },
    {
        "patterns": [r"\brefined\s*wheat\b", r"\bmaida\b", r"\bwheat\s*flour\b", r"\bwhite\s*flour\b", r"\bennriched\s*flour\b", r"\ball[- ]purpose\s*flour\b"],
        "common_name": "Wheat flour",
        "purpose": "Provides structure, binding, and texture in baked goods and snacks.",
        "category": "Grain / Flour",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Provides primarily carbohydrates and small amounts of protein; typically lower in fibre if refined.",
        "concerns": "If refined (e.g., maida), it provides less fibre than whole-wheat flour.",
        "allergen": "Contains wheat / gluten.",
        "explanation": "A staple baking ingredient. When used as the main base without whole grains, overall dietary fibre tends to be lower.",
        "source": "WHO Healthy Diet Fact Sheet",
    },
    {
        "patterns": [r"\bsugar\b", r"\bsucrose\b", r"\bcane\s*sugar\b", r"\bliquid\s*glucose\b", r"\bglucose\s*syrup\b", r"\bhigh\s*fructose\s*corn\s*syrup\b", r"\bcorn\s*syrup\b", r"\bmaltose\b", r"\bdextrose\b", r"\bjaggery\b", r"\binvert\s*syrup\b", r"\bhoney\b"],
        "common_name": "Added sweetener / sugar",
        "purpose": "Adds sweetness, browning, moisture retention, and shelf stability.",
        "category": "Sweetener",
        "assessment": "consider_limiting",
        "label": "Consider limiting",
        "nutrition": "Provides quick-absorbing carbohydrates (4 kcal/g) with minimal vitamins or fibre.",
        "concerns": "Frequent excess intake of free/added sugars increases risk of dental caries and excess calorie intake.",
        "allergen": None,
        "explanation": "Added sweeteners contribute to the 'added sugars' total. Check the nutrition table for exact grams rather than assuming from list order alone.",
        "source": "WHO Sugars intake guideline (2015)",
    },
    {
        "patterns": [r"\bpalm\s*oil\b", r"\bpalmolein\b", r"\bpalm\s*olein\b", r"\bcoconut\s*oil\b", r"\bbutter\b", r"\bghee\b", r"\bmilk\s*fat\b"],
        "common_name": "Saturated-fat-rich oil or fat",
        "purpose": "Adds richness, crispness, mouthfeel, and frying/baking stability.",
        "category": "Fat / Oil",
        "assessment": "consider_limiting",
        "label": "Consider limiting",
        "nutrition": "Energy-dense (9 kcal/g); higher proportion of saturated fatty acids compared to liquid seed oils.",
        "concerns": "Excess saturated fat intake can raise LDL cholesterol levels over time.",
        "allergen": "Butter, ghee, and milk fat are derived from milk.",
        "explanation": "A common food fat that improves texture and stability. Balance total saturated fat intake across your day (<10% of energy).",
        "source": "WHO Saturated & trans-fatty acid guideline (2023)",
    },
    {
        "patterns": [r"\bpartially\s*hydrogenated\b", r"\bvanaspati\b"],
        "common_name": "Partially hydrogenated oil",
        "purpose": "Solidifies liquid oil for longer shelf life and flaky/creamy texture.",
        "category": "Fat / Oil",
        "assessment": "consider_limiting",
        "label": "Consider limiting",
        "nutrition": "Source of energy and fat; can contain industrially produced trans fatty acids.",
        "concerns": "WHO advises avoiding industrially produced trans fats as they adversely affect heart health.",
        "allergen": None,
        "explanation": "Partially hydrogenated oils are a major source of industrial trans fats, even if small amounts round down on some labels.",
        "source": "WHO Saturated & trans-fatty acid guideline (2023)",
    },
    {
        "patterns": [r"\bsalt\b", r"\biodised\s*salt\b", r"\bsea\s*salt\b", r"\bsodium\s*chloride\b"],
        "common_name": "Table salt",
        "purpose": "Enhances flavor and acts as a traditional preservative.",
        "category": "Seasoning",
        "assessment": "consider_limiting",
        "label": "Consider limiting",
        "nutrition": "Provides sodium (~40% by weight) and often iodine when iodized.",
        "concerns": "High sodium intake is associated with elevated blood pressure.",
        "allergen": None,
        "explanation": "Essential in small amounts, but many packaged foods contain notable sodium. Check the nutrition table for sodium in mg.",
        "source": "WHO Sodium intake guideline (2012)",
    },
    {
        "patterns": [r"\bmilk\b", r"\bskim\s*milk\b", r"\bwhey\b", r"\bmilk\s*solids\b", r"\bcasein\b", r"\bcream\b", r"\byogurt\b", r"\bcurd\b", r"\bcheese\b"],
        "common_name": "Dairy ingredient",
        "purpose": "Provides protein, creaminess, browning, and calcium.",
        "category": "Dairy",
        "assessment": "allergen_awareness",
        "label": "Allergen awareness",
        "nutrition": "Supplies protein, calcium, and B vitamins; fat content varies by dairy type.",
        "concerns": "Not suitable for people with milk allergy or severe lactose intolerance.",
        "allergen": "Milk (common major allergen).",
        "explanation": "Dairy ingredients add nutrition and flavor but must be flagged clearly for individuals avoiding milk or lactose.",
        "source": "FSSAI Labelling and Display Regulations (2020)",
    },
    {
        "patterns": [r"\bsoy\s*lecithin\b", r"\blecithin\b", r"\bins\s*322\b", r"\be\s*322\b"],
        "common_name": "Lecithin (emulsifier)",
        "purpose": "Helps fat and water ingredients mix smoothly and prevents separation.",
        "category": "Emulsifier / Additive",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Used in very small functional amounts; minimal impact on calories or macros.",
        "concerns": "If derived from soy, relevant for people with severe soy allergy (refined soy lecithin usually has minimal protein).",
        "allergen": "May be soy-derived; check allergen declaration.",
        "explanation": "A widely used phospholipid emulsifier naturally found in soybeans, egg yolks, and sunflower seeds. Generally recognized as safe at food-use levels.",
        "source": "Codex General Standard for Food Additives (INS 322)",
    },
    {
        "patterns": [r"\bcitric\s*acid\b", r"\bins\s*330\b", r"\be\s*330\b"],
        "common_name": "Citric acid",
        "purpose": "Acidity regulator, tart flavor enhancer, and mild antioxidant.",
        "category": "Acidity regulator / Additive",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Negligible caloric or macronutrient contribution at typical levels.",
        "concerns": "No general safety concern at normal dietary levels; very acidic drinks can wear tooth enamel if sipped constantly.",
        "allergen": None,
        "explanation": "An organic acid found naturally in citrus fruits, widely used to balance flavor and stabilize packaged foods.",
        "source": "Codex General Standard for Food Additives (INS 330)",
    },
    {
        "patterns": [r"\bsodium\s*benzoate\b", r"\bins\s*211\b", r"\be\s*211\b"],
        "common_name": "Sodium benzoate",
        "purpose": "Preservative that inhibits yeast, mold, and bacterial growth in acidic foods.",
        "category": "Preservative / Additive",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Negligible macronutrient contribution; contributes a tiny amount of sodium.",
        "concerns": "Approved for use within regulatory limits (ADI 0–5 mg/kg body weight by JECFA).",
        "allergen": None,
        "explanation": "A regulated food preservative that extends shelf life in acidic sauces and beverages. Presence alone does not mean a product is unsafe.",
        "source": "Codex General Standard for Food Additives (INS 211)",
    },
    {
        "patterns": [r"\bsodium\s*bicarbonate\b", r"\bbaking\s*soda\b", r"\bins\s*500\b", r"\be\s*500\b"],
        "common_name": "Baking soda (raising agent)",
        "purpose": "Helps baked goods rise and balances acidity.",
        "category": "Raising agent / Additive",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Contains sodium; contributes modestly to total sodium depending on amount used.",
        "concerns": None,
        "allergen": None,
        "explanation": "A standard kitchen and commercial leavening agent.",
        "source": "Codex General Standard for Food Additives (INS 500)",
    },
    {
        "patterns": [r"\bpeanut\b", r"\bgroundnut\b", r"\balmond\b", r"\bcashew\b", r"\bwalnut\b", r"\bhazelnut\b", r"\bpistachio\b", r"\btree\s*nut\b"],
        "common_name": "Nuts / peanuts",
        "purpose": "Provides flavor, crunch, healthy fats, and protein.",
        "category": "Nuts & Seeds",
        "assessment": "allergen_awareness",
        "label": "Allergen awareness",
        "nutrition": "Rich in unsaturated fats, plant protein, fibre, and vitamin E.",
        "concerns": "Peanuts and tree nuts are major food allergens that can trigger severe reactions in allergic individuals.",
        "allergen": "Peanut / Tree nut allergen.",
        "explanation": "Nutritionally dense whole ingredients for those without allergies, but strictly flagged for allergen safety.",
        "source": "FSSAI Labelling and Display Regulations (2020)",
    },
    {
        "patterns": [r"\bwater\b", r"\bpurified\s*water\b", r"\bcarbonated\s*water\b"],
        "common_name": "Water",
        "purpose": "Hydrating base, solvent, or texture modifier.",
        "category": "Base ingredient",
        "assessment": "neutral_or_functional",
        "label": "Neutral or functional",
        "nutrition": "Zero calories and macronutrients.",
        "concerns": None,
        "allergen": None,
        "explanation": "Essential for hydration and used as the primary carrier in beverages and moist foods.",
        "source": None,
    },
]

ALLERGEN_KEYWORDS = {
    "wheat": "Wheat / Gluten",
    "gluten": "Gluten",
    "barley": "Barley / Gluten",
    "rye": "Rye / Gluten",
    "milk": "Milk",
    "soy": "Soy",
    "soya": "Soy",
    "peanut": "Peanuts",
    "groundnut": "Peanuts",
    "almond": "Tree nuts",
    "cashew": "Tree nuts",
    "walnut": "Tree nuts",
    "hazelnut": "Tree nuts",
    "pistachio": "Tree nuts",
    "egg": "Eggs",
    "fish": "Fish",
    "shellfish": "Shellfish",
    "shrimp": "Shellfish",
    "sesame": "Sesame",
    "mustard": "Mustard",
    "sulphite": "Sulphites",
    "sulfite": "Sulphites",
}


def _detect_allergen(name: str, declared: list[str]) -> str | None:
    lower = name.lower()
    for kw, label in ALLERGEN_KEYWORDS.items():
        if kw in lower:
            return f"Related to common allergen: {label}."
    for dec in declared:
        if dec.lower() in lower:
            return f"Listed allergen: {dec}."
    return None


def analyze_single_ingredient(
    ingredient: Ingredient,
    declared_allergens: list[str],
) -> IngredientAssessment:
    raw_name = ingredient.name.strip()
    lower = raw_name.lower()
    code_hint = ingredient.ins_or_e_code or ""
    search_text = f"{lower} {code_hint.lower()}"

    matched_rule = None
    for rule in KNOWN_INGREDIENTS:
        if any(re.search(pat, search_text) for pat in rule["patterns"]):
            matched_rule = rule
            break

    allergen_note = _detect_allergen(raw_name, declared_allergens)
    uncertainty_note = None
    if ingredient.percentage_declared is None:
        uncertainty_note = (
            "Exact quantity is not declared on the label; amounts cannot be inferred from ingredient order alone."
        )

    if matched_rule:
        assessment_cat: IngredientCategoryLevel = matched_rule["assessment"]
        assessment_label = matched_rule["label"]
        if allergen_note and assessment_cat == "neutral_or_functional":
            assessment_cat = "allergen_awareness"
            assessment_label = "Allergen awareness"

        return IngredientAssessment(
            name=raw_name,
            common_name=matched_rule["common_name"],
            purpose_in_product=matched_rule["purpose"],
            ingredient_category=matched_rule["category"],
            assessment_category=assessment_cat,
            assessment_label=assessment_label,
            nutritional_contribution=matched_rule["nutrition"],
            potential_concerns=matched_rule["concerns"],
            allergen_info=allergen_note or matched_rule["allergen"],
            plain_language_explanation=matched_rule["explanation"],
            evidence_source=matched_rule["source"],
            ins_or_e_code=ingredient.ins_or_e_code,
            uncertainty_note=uncertainty_note,
        )

    # Check if it looks like an additive code (INS / E-number)
    ins_match = re.search(r"\b(ins|e)\s*\d{3,4}[a-z]?\b", search_text, re.IGNORECASE)
    if ingredient.ins_or_e_code or ins_match:
        code = ingredient.ins_or_e_code or ins_match.group(0).upper()
        return IngredientAssessment(
            name=raw_name,
            common_name=f"Food additive ({code})",
            purpose_in_product="Functional ingredient (e.g., stabilizer, emulsifier, color, or preservative).",
            ingredient_category="Food Additive",
            assessment_category="neutral_or_functional" if not allergen_note else "allergen_awareness",
            assessment_label="Neutral or functional" if not allergen_note else "Allergen awareness",
            nutritional_contribution="Typically used in small amounts with minimal calorie contribution.",
            potential_concerns=(
                "Food additives are regulated by authorities such as Codex and FSSAI. "
                "Specific function and safety limits depend on the exact additive code."
            ),
            allergen_info=allergen_note,
            plain_language_explanation=(
                "This ingredient includes a standard INS/E-number. Additive codes identify approved functional substances "
                "and do not automatically indicate harm."
            ),
            evidence_source="Codex General Standard for Food Additives",
            ins_or_e_code=code,
            uncertainty_note=uncertainty_note
            or "Exact functional role and amount were not specified in our local reference database.",
        )

    return IngredientAssessment(
        name=raw_name,
        common_name=raw_name,
        purpose_in_product="Contributes to the product's flavor, texture, or formulation.",
        ingredient_category="Unclassified ingredient",
        assessment_category="allergen_awareness" if allergen_note else "insufficient_information",
        assessment_label="Allergen awareness" if allergen_note else "Insufficient information",
        nutritional_contribution="Nutritional contribution cannot be determined without composition details.",
        potential_concerns=None,
        allergen_info=allergen_note,
        plain_language_explanation=(
            "This ingredient was extracted from the label but is not yet in our verified local reference library. "
            "No health claim is made without verified data."
        ),
        evidence_source=None,
        ins_or_e_code=ingredient.ins_or_e_code,
        uncertainty_note=uncertainty_note
        or "Ingredient identity or exact quantity is not available in the local reference library.",
    )


def analyze_ingredients(label: NutritionLabel) -> list[IngredientAssessment]:
    """Analyze every extracted ingredient deterministically."""
    if not label.ingredients:
        return []
    return [
        analyze_single_ingredient(ing, label.declared_allergens)
        for ing in label.ingredients
        if ing.name and ing.name.strip()
    ]
