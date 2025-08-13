from typing import List
from app.services.recipe.generator import generate_with_ai
from app.models.substitutions import apply_substitutions
from app.schemas.recipe import RecipeResponse, RecipeRequest, RecipeListResponse
from app.core.exceptions import RecipeGenerationError, ValidationError
import logging
import time

logger = logging.getLogger(__name__)


async def generate_recipe_service(
    ingredients: List[str],
    dietary_restrictions: List[str] = None,
    banned_ingredients: List[str] = None,
    prompt: str = None,
    servings: int = 2
) -> RecipeResponse:
    """
    Servicio principal para generar una receta individual
    
    Args:
        ingredients: Lista de ingredientes disponibles
        dietary_restrictions: Restricciones dietéticas a aplicar
        banned_ingredients: Ingredientes que no se deben usar
        prompt: Instrucciones adicionales para la receta
        servings: Número de porciones deseadas
        
    Returns:
        RecipeResponse: Receta generada y validada
        
    Raises:
        ValidationError: Si los datos de entrada son inválidos
        RecipeGenerationError: Si falla la generación de la receta
    """
    try:
        # Validar entrada usando el esquema Pydantic
        request_data = RecipeRequest(
            ingredients=ingredients,
            dietary_restrictions=dietary_restrictions or [],
            banned_ingredients=banned_ingredients or [],
            prompt=prompt,
            servings=servings
        )
        
        logger.info(
            "Iniciando generación de receta",
            extra={
                "ingredients": request_data.ingredients,
                "restrictions": request_data.dietary_restrictions,
                "servings": request_data.servings
            }
        )
        
        # Aplicar sustituciones de ingredientes
        final_ingredients = apply_substitutions(
            request_data.ingredients,
            request_data.banned_ingredients,
            [r.value for r in request_data.dietary_restrictions]
        )
        
        if not final_ingredients:
            raise ValidationError("No quedan ingredientes válidos después de aplicar restricciones")
        
        logger.debug(f"Ingredientes finales después de sustituciones: {final_ingredients}")
        
        # Generar receta con IA
        recipe_data = await generate_with_ai(
            ingredients=final_ingredients,
            prompt=request_data.prompt
        )
        
        # Ajustar porciones si es diferente a la generada
        if request_data.servings != recipe_data.get('servings', 2):
            recipe_data = _adjust_recipe_servings(recipe_data, request_data.servings)
        
        # Validar y crear respuesta usando el esquema
        recipe_response = RecipeResponse(**recipe_data)
        
        logger.info(f"Receta generada exitosamente: {recipe_response.name}")
        return recipe_response
        
    except ValidationError:
        raise
    except RecipeGenerationError:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en generate_recipe_service: {str(e)}")
        raise RecipeGenerationError(f"Error interno en la generación: {str(e)}")


async def generate_multiple_recipes_service(
    ingredients: List[str],
    count: int = 3,
    dietary_restrictions: List[str] = None,
    banned_ingredients: List[str] = None,
    prompts: List[str] = None
) -> RecipeListResponse:
    """
    Servicio para generar múltiples recetas en lote
    
    Args:
        ingredients: Lista de ingredientes disponibles
        count: Número de recetas a generar (máximo 5)
        dietary_restrictions: Restricciones dietéticas
        banned_ingredients: Ingredientes prohibidos
        prompts: Lista de prompts específicos (opcional)
        
    Returns:
        RecipeListResponse: Lista de recetas generadas
    """
    start_time = time.time()
    
    if count > 5:
        raise ValidationError("Máximo 5 recetas por solicitud")
    
    recipes = []
    
    # Generar prompts variados si no se proporcionan
    if not prompts:
        prompt_variations = [
            "receta rápida y fácil",
            "algo saludable y nutritivo", 
            "plato tradicional",
            "preparación gourmet",
            "comida casera"
        ]
        prompts = prompt_variations[:count]
    
    # Generar cada receta
    for i, prompt in enumerate(prompts[:count]):
        try:
            logger.info(f"Generando receta {i+1}/{count}")
            
            recipe = await generate_recipe_service(
                ingredients=ingredients,
                dietary_restrictions=dietary_restrictions,
                banned_ingredients=banned_ingredients,
                prompt=prompt
            )
            
            recipes.append(recipe)
            
        except Exception as e:
            logger.warning(f"Falló generación de receta {i+1}: {str(e)}")
            # Continuar con las siguientes recetas
            continue
    
    if not recipes:
        raise RecipeGenerationError("No se pudo generar ninguna receta")
    
    generation_time = time.time() - start_time
    
    logger.info(f"Generadas {len(recipes)} recetas en {generation_time:.2f} segundos")
    
    return RecipeListResponse(
        recipes=recipes,
        total=len(recipes),
        generation_time=generation_time
    )


def _adjust_recipe_servings(recipe_data: dict, target_servings: int) -> dict:
    """
    Ajusta las cantidades de ingredientes según el número de porciones deseadas
    
    Args:
        recipe_data: Datos de la receta original
        target_servings: Número de porciones objetivo
        
    Returns:
        dict: Receta con cantidades ajustadas
    """
    current_servings = recipe_data.get('servings', 2)
    if current_servings == target_servings:
        return recipe_data
    
    multiplier = target_servings / current_servings
    
    # Ajustar cantidades de ingredientes
    for ingredient in recipe_data.get('ingredients', []):
        ingredient['quantity'] = round(ingredient['quantity'] * multiplier, 2)
    
    # Actualizar servings
    recipe_data['servings'] = target_servings
    
    logger.debug(f"Receta ajustada de {current_servings} a {target_servings} porciones")
    
    return recipe_data