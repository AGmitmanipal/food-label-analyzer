from pydantic import BaseModel


class NutritionLabel(BaseModel):
    product_name: str | None = None
    serving_size_g: float | None = None
    nutrition_basis: str | None = None
    calories_kcal: float | None = None
    protein_g: float | None = None
    carbohydrates_g: float | None = None
    total_sugar_g: float | None = None
    added_sugar_g: float | None = None
    saturated_fat_g: float | None = None
    sodium_mg: float | None = None
    ingredients: list[str] | None = None
    allergens: list[str] | None = None