"""
Generador principal de recetas usando IA - Refactorizado y optimizado
"""
import logging
from typing import Dict, List
from app.services.hf_api_service import get_hf_api
from app.utils.recipe.prompt_builder import build_recipe_prompt
from app.utils.recipe.time_estimator import extract_total_cooking_time
from app.utils.text_processing import extract_recipe_name, extract_description, extract_servings, extract_dietary_info
from app.services.recipe.processor import RecipeProcessor
from app.services.recipe.validator import RecipeValidator
from app.services.recipe.fallback import create_fallback_recipe
from app.core.exceptions import RecipeGenerationError, APIError
from app.schemas.recipe import RecipeResponse

logger = logging.getLogger(__name__)


class RecipeGenerator:
    """Generador de recetas con IA"""
    
    def __init__(self):
        self.hf_api = get_hf_api()
        self.processor = RecipeProcessor()
        self.validator = RecipeValidator()
    
    async def generate(self, ingredients: List[str], prompt: str = None) -> Dict:
        """
        Genera una receta usando IA con validación completa
        
        Args:
            ingredients: Lista de ingredientes a usar
            prompt: Prompt adicional para personalización
            
        Returns:
            Dict: Datos de la receta estructurada
            
        Raises:
            RecipeGenerationError: Si falla la generación
        """
        try:
            logger.info(f"Generando receta con ingredientes: {', '.join(ingredients)}")
            
            # Construir prompt optimizado
            recipe_prompt = build_recipe_prompt(ingredients, prompt)
            
            # Generar texto con la API
            try:
                response = await self.hf_api.generate_text(
                    recipe_prompt,
                    parameters={
                        "max_new_tokens": 600,
                        "temperature": 0.8,
                        "do_sample": True,
                        "top_p": 0.9,
                        "repetition_penalty": 1.1
                    }
                )
                
                generated_text = response['generated_text']
                
                # Validaciones básicas del texto generado
                if not self._validate_generated_text(generated_text):
                    logger.warning("Texto generado no cumple criterios mínimos")
                    return create_fallback_recipe(ingredients)
                
            except APIError as e:
                logger.error(f"Error en API: {str(e)}")
                return create_fallback_recipe(ingredients)
            
            # Procesar texto generado
            try:
                structured_recipe = await self._process_generated_text(
                    generated_text, 
                    ingredients
                )
                
                # Validar estructura final
                if not self.validator.validate_recipe_structure(structured_recipe, ingredients):
                    logger.warning("Estructura de receta inválida, aplicando correcciones...")
                    structured_recipe = self.validator.apply_corrections(
                        structured_recipe, 
                        ingredients, 
                        generated_text
                    )
                
                logger.info(f"Receta generada exitosamente: {structured_recipe['name']}")
                return structured_recipe
                
            except Exception as parse_error:
                logger.error(f"Error procesando respuesta: {str(parse_error)}")
                return create_fallback_recipe(ingredients)
                
        except Exception as e:
            logger.error(f"Error inesperado en generación: {str(e)}")
            raise RecipeGenerationError(f"Error interno: {str(e)}")
    
    def _validate_generated_text(self, text: str) -> bool:
        """Valida que el texto generado tenga la estructura mínima esperada"""
        MIN_LENGTH = 150
        REQUIRED_SECTIONS = ['ingredientes', 'pasos']
        
        if len(text) < MIN_LENGTH:
            return False
        
        text_lower = text.lower()
        return all(section in text_lower for section in REQUIRED_SECTIONS)
    
    async def _process_generated_text(self, text: str, original_ingredients: List[str]) -> Dict:
        """Procesa el texto generado y extrae la estructura de la receta"""
        
        # Extraer componentes usando el procesador
        ingredients = self.processor.extract_and_validate_ingredients(text, original_ingredients)
        steps = self.processor.extract_recipe_steps(text)
        
        # Extraer metadata
        cooking_time = extract_total_cooking_time(text, steps) or 30
        
        return {
            "name": extract_recipe_name(text, original_ingredients) or f"Receta con {original_ingredients[0]}",
            "description": extract_description(text, original_ingredients),
            "ingredients": ingredients,
            "steps": steps,
            "cooking_time": cooking_time,
            "servings": extract_servings(text) or 2,
            "dietary_info": extract_dietary_info(text, original_ingredients),
            "model_version": "cooky-qwen3-instruct-v1"
        }


# Función de conveniencia para mantener compatibilidad
async def generate_with_ai(ingredients: List[str], prompt: str = None) -> Dict:
    """
    Función wrapper para mantener compatibilidad con código existente
    """
    generator = RecipeGenerator()
    return await generator.generate(ingredients, prompt)