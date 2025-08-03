from typing import List
from app.models.recipe_model import generate_with_ai
from app.models.substitutions import apply_substitutions
from app.schemas.recipe import RecipeResponse

async def generate_recipe_service(
    ingredients: List[str],
    dietary_restrictions: List[str],
    banned_ingredients: List[str],
    prompt: str = None
) -> RecipeResponse:

    final_ingredients = apply_substitutions(
        ingredients,
        banned_ingredients,
        dietary_restrictions
    )
    
    # Generar receta
    recipe_data = await generate_with_ai(
        ingredients=final_ingredients,
        prompt=prompt
    )
    
    # Validar y convertir a RecipeResponse
    return RecipeResponse(**recipe_data)