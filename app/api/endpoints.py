from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from app.schemas.recipe import RecipeRequest, RecipeResponse, RecipeListResponse
from app.services.generator import generate_recipe_service, generate_multiple_recipes_service
from app.api.dependencies import verify_api_key
from app.core.exceptions import RecipeGenerationError, ValidationError
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post(
    "/generate-recipe",
    response_model=RecipeResponse,
    summary="Generar una receta con IA",
    description="Genera una receta personalizada basada en ingredientes, restricciones dietéticas y preferencias",
    dependencies=[Depends(verify_api_key)],
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Receta generada exitosamente"},
        401: {"description": "API Key inválida"},
        422: {"description": "Error en la generación de receta"},
        500: {"description": "Error interno del servidor"}
    }
)
async def generate_recipe(request: RecipeRequest):
    """
    Genera una receta basada en:
    - Ingredientes proporcionados (2-10 ingredientes)
    - Restricciones dietéticas opcionales
    - Ingredientes prohibidos opcionales
    - Prompt personalizado opcional
    """
    try:
        logger.info(
            "Iniciando generación de receta individual",
            extra={
                "ingredients_count": len(request.ingredients),
                "dietary_restrictions": request.dietary_restrictions,
                "has_prompt": bool(request.prompt)
            }
        )
        
        recipe = await generate_recipe_service(
            ingredients=request.ingredients,
            dietary_restrictions=request.dietary_restrictions,
            banned_ingredients=request.banned_ingredients,
            prompt=request.prompt,
            servings=request.servings
        )
        
        logger.info(f"Receta generada exitosamente: {recipe.name}")
        return recipe
        
    except ValidationError as e:
        logger.warning(f"Error de validación: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {str(e)}"
        )
    except RecipeGenerationError as e:
        logger.error(f"Error específico de generación: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Recipe generation failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error inesperado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error occurred"
        )


@router.post(
    "/generate-multiple-recipes",
    response_model=RecipeListResponse,
    summary="Generar múltiples recetas con IA",
    description="Genera entre 2 y 5 recetas personalizadas basadas en los mismos ingredientes con diferentes enfoques",
    dependencies=[Depends(verify_api_key)],
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Recetas generadas exitosamente"},
        401: {"description": "API Key inválida"},
        422: {"description": "Error en la generación de recetas"},
        500: {"description": "Error interno del servidor"}
    }
)
async def generate_multiple_recipes(
    request: RecipeRequest,
    count: int = Query(
        default=3, 
        ge=2, 
        le=5, 
        description="Número de recetas a generar (entre 2 y 5)"
    ),
    prompts: Optional[List[str]] = Query(
        default=None,
        description="Lista de prompts específicos para cada receta (opcional)"
    )
):
    """
    Genera múltiples recetas basadas en:
    - Los mismos ingredientes base
    - Diferentes enfoques culinarios automáticos o prompts personalizados
    - Las mismas restricciones dietéticas aplicadas a todas
    - Número configurable de recetas (2-5)
    
    Si no se proporcionan prompts específicos, se generarán automáticamente
    con diferentes enfoques: rápido, saludable, tradicional, gourmet, casero.
    """
    try:
        logger.info(
            "Iniciando generación de múltiples recetas",
            extra={
                "ingredients_count": len(request.ingredients),
                "dietary_restrictions": request.dietary_restrictions,
                "count": count,
                "custom_prompts": bool(prompts)
            }
        )
        
        # Validar que el número de prompts coincida con count si se proporcionan
        if prompts and len(prompts) != count:
            raise ValidationError(
                f"El número de prompts ({len(prompts)}) debe coincidir con el count ({count})"
            )
        
        recipe_list = await generate_multiple_recipes_service(
            ingredients=request.ingredients,
            count=count,
            dietary_restrictions=request.dietary_restrictions,
            banned_ingredients=request.banned_ingredients,
            prompts=prompts
        )
        
        logger.info(
            f"Generadas {recipe_list.total} recetas exitosamente en {recipe_list.generation_time:.2f}s"
        )
        return recipe_list
        
    except ValidationError as e:
        logger.warning(f"Error de validación: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Validation error: {str(e)}"
        )
    except RecipeGenerationError as e:
        logger.error(f"Error específico de generación: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Multiple recipe generation failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error inesperado en generación múltiple: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error occurred"
        )
