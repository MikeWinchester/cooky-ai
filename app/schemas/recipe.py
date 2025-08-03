from typing import List, Optional
from pydantic import BaseModel

class RecipeRequest(BaseModel):
    ingredients: List[str]
    dietary_restrictions: List[str] = []
    banned_ingredients: List[str] = []
    prompt: Optional[str] = None

class RecipeStep(BaseModel):
    step: str
    time: Optional[int] = None 

class RecipeIngredient(BaseModel):
    name: str
    quantity: float
    unit: str
    is_optional: bool = False

class RecipeResponse(BaseModel):
    name: str
    description: str
    ingredients: List[RecipeIngredient]
    steps: List[RecipeStep]
    cooking_time: int
    servings: int = 2
    dietary_info: List[str] = []
    model_version: str = "cooky-mistral-7b-v1"