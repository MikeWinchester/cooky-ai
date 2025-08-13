from fastapi import APIRouter, Depends
from app.schemas.recipe import RecipeRequest, RecipeResponse
from app.services.recipe.core.service import generate_recipe_service
from app.api.dependencies import verify_api_key

router = APIRouter(prefix="/recipes", tags=["recipes"])

@router.post(
    "/generate",
    response_model=RecipeResponse,
    summary="Generar una receta con IA",
    dependencies=[Depends(verify_api_key)]
)
async def generate_recipe(request: RecipeRequest):
    return await generate_recipe_service(
        ingredients=request.ingredients,
        dietary_restrictions=request.dietary_restrictions,
        banned_ingredients=request.banned_ingredients,
        prompt=request.prompt
    )