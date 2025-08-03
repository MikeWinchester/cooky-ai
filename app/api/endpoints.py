from fastapi import APIRouter, Depends, HTTPException
from app.schemas.recipe import RecipeRequest, RecipeResponse
from app.services.generator import generate_recipe_service
from app.core.security import verify_api_key

router = APIRouter()

@router.post(
    "/generate-recipe",
    response_model=RecipeResponse,
    summary="Generar una receta con IA",
    dependencies=[Depends(verify_api_key)]
)
async def generate_recipe(request: RecipeRequest):
    """
    Genera una receta basada en:
    - ingredientes proporcionados
    - restricciones dietéticas
    - ingredientes prohibidos
    """
    try:
        return await generate_recipe_service(
            ingredients=request.ingredients,
            dietary_restrictions=request.dietary_restrictions,
            banned_ingredients=request.banned_ingredients,
            prompt=request.prompt
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating recipe: {str(e)}"
        )