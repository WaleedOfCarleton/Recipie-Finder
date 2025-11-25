# api/models/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional

class RecommendRequest(BaseModel):
    ingredients: List[str] = Field(..., description="List of ingredient keywords")
    mood: Optional[str] = Field(None, description="Mood label or numeric 0..10")
    temp_c: Optional[float] = Field(None, description="Temperature in Celsius")
    user_id: Optional[int] = Field(None, description="Optional user id")
    top_k: Optional[int] = Field(10, ge=1, le=100)
    use_pref: Optional[bool] = Field(True)
    pref_weight: Optional[float] = Field(0.25, ge=0.0, le=1.0)
    disliked_ingredients: Optional[List[str]] = Field([], description="Ingredients to exclude")
    max_calories: Optional[int] = Field(None, description="Max calories filter")
    diet_type: Optional[str] = Field(None, description="diet filter e.g. vegetarian, vegan, keto")

class RecommendItem(BaseModel):
    id: int
    name: str
    ingredients_list: List[str] = Field(default_factory=list, description="Ingredients for the recipe")
    calories: Optional[float] = Field(None, description="Calories per serving")
    protein: Optional[float] = Field(None, description="Protein grams")
    fat: Optional[float] = Field(None, description="Fat grams")
    carbs: Optional[float] = Field(None, description="Carb grams")
    similarity_score: Optional[float] = None
    nutrition_score: Optional[float] = None
    prob_like: Optional[float] = None
    final_score: Optional[float] = None

class RecommendResponse(BaseModel):
    used_pref_model: bool
    context_score: float
    results: List[RecommendItem]
