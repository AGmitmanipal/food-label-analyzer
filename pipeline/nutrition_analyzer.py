from models.schemas import NutritionLabel


def analyze_nutrition(label: dict) -> NutritionLabel:
    return NutritionLabel.model_validate(label)