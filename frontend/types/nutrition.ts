export type MeasurementBasis = "per_serving" | "per_100g" | "per_100ml" | "per_packet" | "unknown";
export type ReferenceType = "recommended_intake" | "maximum_recommended_intake" | "reference_value";
export type AssessmentLevel = "low" | "moderate" | "high" | "beneficial" | "neutral" | "unknown";
export type IngredientCategoryLevel =
  | "generally_beneficial"
  | "neutral_or_functional"
  | "consider_limiting"
  | "allergen_awareness"
  | "insufficient_information";

export interface NutrientValue {
  name: string;
  amount: number | null;
  unit: string | null;
  basis: MeasurementBasis;
  raw_text?: string | null;
  is_uncertain: boolean;
}

export interface ServingInformation {
  serving_size_amount: number | null;
  serving_size_unit: string | null;
  serving_description: string | null;
  servings_per_container: number | null;
  net_quantity_amount: number | null;
  net_quantity_unit: string | null;
  primary_basis: MeasurementBasis;
  available_bases: MeasurementBasis[];
}

export interface NutritionColumn {
  basis: MeasurementBasis;
  basis_label?: string | null;
  energy_kcal?: NutrientValue | null;
  energy_kj?: NutrientValue | null;
  protein?: NutrientValue | null;
  carbohydrates?: NutrientValue | null;
  total_sugars?: NutrientValue | null;
  added_sugars?: NutrientValue | null;
  total_fat?: NutrientValue | null;
  saturated_fat?: NutrientValue | null;
  trans_fat?: NutrientValue | null;
  dietary_fibre?: NutrientValue | null;
  sodium?: NutrientValue | null;
  salt?: NutrientValue | null;
  cholesterol?: NutrientValue | null;
  vitamins_and_minerals: NutrientValue[];
}

export interface Ingredient {
  name: string;
  ins_or_e_code?: string | null;
  percentage_declared?: number | null;
  notes?: string | null;
}

export interface NutritionLabel {
  is_food_label: boolean;
  rejection_reason?: string | null;
  product_name: string | null;
  brand: string | null;
  product_category: string | null;
  serving_info: ServingInformation;
  nutrition_columns: NutritionColumn[];
  ingredients: Ingredient[];
  ingredients_raw_text?: string | null;
  declared_allergens: string[];
  may_contain_allergens: string[];
  additives: string[];
  manufacturer_claims: string[];
  uncertain_fields: string[];
  image_quality_notes?: string | null;
  extraction_confidence: "high" | "medium" | "low";
}

export interface ReferenceInfo {
  nutrient_name: string;
  reference_amount: number;
  unit: string;
  reference_type: ReferenceType;
  applicable_population: string;
  source_organization: string;
  source_publication: string;
  source_url: string;
  date_verified: string;
}

export interface NutrientExplanation {
  what_is_it: string;
  why_it_matters: string;
  amount_in_product: string;
  reference_context: string;
  balanced_diet_context: string;
  portion_scaling_note: string;
}

export interface NutrientAssessment {
  key: string;
  display_name: string;
  amount: number | null;
  unit: string | null;
  basis: MeasurementBasis;
  reference_amount: number | null;
  reference_unit: string | null;
  reference_type: ReferenceType | null;
  daily_percentage: number | null;
  assessment_level: AssessmentLevel;
  assessment_label: string;
  is_uncertain: boolean;
  reference_info: ReferenceInfo | null;
  explanation: NutrientExplanation | null;
  warnings: string[];
}

export interface IngredientAssessment {
  name: string;
  common_name: string;
  purpose_in_product: string;
  ingredient_category: string;
  assessment_category: IngredientCategoryLevel;
  assessment_label: string;
  nutritional_contribution: string;
  potential_concerns: string | null;
  allergen_info: string | null;
  plain_language_explanation: string;
  evidence_source: string | null;
  ins_or_e_code: string | null;
  uncertainty_note: string | null;
}

export interface ScoreFactor {
  nutrient: string;
  impact: "positive" | "negative";
  points: number;
  value_description: string;
  reason: string;
}

export interface NutritionScore {
  methodology_name: string;
  methodology_version: string;
  methodology_source_url: string;
  product_category_used: string;
  basis_used: MeasurementBasis;
  is_available: boolean;
  unavailable_reason: string | null;
  estimate_grade: "A" | "B" | "C" | "D" | "E" | null;
  /** Present only in reports saved by older frontend versions. */
  official_grade?: "A" | "B" | "C" | "D" | "E" | null;
  raw_points: number | null;
  display_score_0_100: number | null;
  display_score_label: string;
  summary: string;
  positive_factors: ScoreFactor[];
  negative_factors: ScoreFactor[];
  calculation_breakdown: string[];
  missing_inputs: string[];
  limitations: string[];
}

export interface ConsumptionGuidance {
  consumption_suitability: "regular" | "moderate" | "occasional" | "insufficient_data";
  suitability_label: string;
  plain_language_summary: string;
  nutrients_to_watch: string[];
  nutritional_strengths: string[];
  nutritional_limitations: string[];
  portion_considerations: string[];
  suggested_alternatives: string[];
  disclaimer: string;
}

export interface ConsistencyCheck {
  check_name: string;
  passed: boolean;
  message: string;
}

export interface TokenUsageSummary {
  input_tokens: number;
  output_tokens: number;
  model: string | null;
}

export interface AnalysisResponse {
  product_name: string | null;
  brand: string | null;
  product_category: string | null;
  extracted_label: NutritionLabel;
  active_basis: MeasurementBasis;
  nutrient_assessments: NutrientAssessment[];
  per_100_nutrients: Record<string, number | null>;
  per_serving_nutrients: Record<string, number | null>;
  per_packet_nutrients: Record<string, number | null>;
  ingredient_assessments: IngredientAssessment[];
  nutrition_score: NutritionScore;
  consumption_guidance: ConsumptionGuidance;
  consistency_checks: ConsistencyCheck[];
  missing_information: string[];
  uncertain_information: string[];
  token_usage: TokenUsageSummary;
  disclaimer: string;
}

export interface SavedReport {
  id: string;
  savedAt: string;
  isSample?: boolean;
  report: AnalysisResponse;
}

export interface ApiErrorDetail {
  error_code: string;
  message: string;
  suggestion?: string | null;
}
