"""
Validador de recetas y aplicador de correcciones
"""
import logging
from typing import Dict, List
from app.services.recipe.fallback import create_default_steps, create_fallback_ingredients
from app.utils.recipe.unit_standardizer import get_default_unit
from app.utils.recipe.time_estimator import estimate_step_time
from fuzzywuzzy import fuzz
from app.schemas.recipe import RecipeResponse, RecipeIngredient, RecipeStep

logger = logging.getLogger(__name__)


class RecipeValidator:
    """Validador de estructura y contenido de recetas"""
    
    def validate_recipe_structure(self, recipe: Dict, original_ingredients: List[str]) -> bool:
        """
        Valida que la receta tenga la estructura correcta y contenido válido
        
        Args:
            recipe: Diccionario con datos de la receta
            original_ingredients: Lista de ingredientes originales
            
        Returns:
            bool: True si la estructura es válida
        """
        try:
            # Validar claves requeridas
            required_keys = ['name', 'description', 'ingredients', 'steps', 'cooking_time']
            if not all(key in recipe for key in required_keys):
                logger.error(f"Faltan claves requeridas en la receta")
                return False
            
            # Validar ingredientes
            if not self._validate_ingredients_structure(recipe['ingredients']):
                return False
            
            # Validar pasos
            if not self._validate_steps_structure(recipe['steps']):
                return False
            
            # Validar que todos los ingredientes originales estén presentes
            if not self._validate_original_ingredients_present(recipe['ingredients'], original_ingredients):
                return False
            
            # Validar usando esquemas Pydantic
            try:
                RecipeResponse(**recipe)
                return True
            except Exception as pydantic_error:
                logger.error(f"Error de validación Pydantic: {str(pydantic_error)}")
                return False
                
        except Exception as e:
            logger.error(f"Error validando estructura: {str(e)}")
            return False
    
    def apply_corrections(self, recipe: Dict, original_ingredients: List[str], generated_text: str) -> Dict:
        """
        Aplica correcciones a una receta con estructura inválida
        
        Args:
            recipe: Receta con problemas
            original_ingredients: Ingredientes originales
            generated_text: Texto generado original
            
        Returns:
            Dict: Receta corregida
        """
        logger.info("Aplicando correcciones a la receta")
        
        # Corregir ingredientes
        recipe['ingredients'] = self._fix_ingredients(
            recipe.get('ingredients', []), 
            original_ingredients
        )
        
        # Corregir pasos
        recipe['steps'] = self._fix_steps(recipe.get('steps', []))
        
        # Corregir campos faltantes
        recipe = self._fix_missing_fields(recipe, original_ingredients)
        
        # Validación final con esquema Pydantic
        try:
            validated_recipe = RecipeResponse(**recipe)
            return validated_recipe.dict()
        except Exception as e:
            logger.error(f"Error en validación final: {str(e)}")
            # Retornar versión básica pero funcional
            return self._create_minimal_valid_recipe(original_ingredients)
    
    def _validate_ingredients_structure(self, ingredients: List) -> bool:
        """Valida la estructura de ingredientes"""
        if not isinstance(ingredients, list) or len(ingredients) == 0:
            return False
        
        for ingredient in ingredients:
            if not isinstance(ingredient, dict):
                return False
            
            required_fields = ['name', 'quantity', 'unit']
            if not all(field in ingredient for field in required_fields):
                return False
            
            if not isinstance(ingredient['quantity'], (int, float)) or ingredient['quantity'] <= 0:
                return False
        
        return True
    
    def _validate_steps_structure(self, steps: List) -> bool:
        """Valida la estructura de pasos"""
        if not isinstance(steps, list) or len(steps) == 0:
            return False
        
        for step in steps:
            if not isinstance(step, dict):
                return False
            
            if 'step' not in step or not isinstance(step['step'], str):
                return False
            
            if len(step['step'].strip()) < 5:
                return False
        
        return True
    
    def _validate_original_ingredients_present(self, recipe_ingredients: List[Dict], originals: List[str]) -> bool:
        """Valida que todos los ingredientes originales estén presentes"""
        recipe_names = {ing['name'].lower() for ing in recipe_ingredients}
        original_names = {orig.lower() for orig in originals}
        
        # Verificar cobertura con fuzzy matching
        covered_originals = set()
        for recipe_name in recipe_names:
            for original in original_names:
                if fuzz.token_set_ratio(recipe_name, original) > 70:
                    covered_originals.add(original)
        
        coverage_ratio = len(covered_originals) / len(original_names)
        return coverage_ratio >= 0.8  # Al menos 80% de cobertura
    
    def _fix_ingredients(self, ingredients: List, originals: List[str]) -> List[Dict]:
        """Corrige la lista de ingredientes"""
        if not ingredients or not self._validate_ingredients_structure(ingredients):
            return create_fallback_ingredients(originals)
        
        # Asegurar que todos los originales estén presentes
        present_names = {ing['name'].lower() for ing in ingredients}
        
        for original in originals:
            if original.lower() not in present_names:
                ingredients.append({
                    "name": original,
                    "quantity": 1.0,
                    "unit": get_default_unit(original),
                    "is_optional": False
                })
        
        return ingredients
    
    def _fix_steps(self, steps: List) -> List[Dict]:
        """Corrige la lista de pasos"""
        if not steps or not self._validate_steps_structure(steps):
            return create_default_steps()
        
        # Asegurar que todos los pasos tengan tiempo
        for step in steps:
            if 'time' not in step or step['time'] is None:
                step['time'] = estimate_step_time(step['step'])
        
        return steps
    
    def _fix_missing_fields(self, recipe: Dict, originals: List[str]) -> Dict:
        """Corrige campos faltantes en la receta"""
        # Campos con valores por defecto
        defaults = {
            'name': f"Receta con {originals[0] if originals else 'ingredientes'}",
            'description': f"Una deliciosa receta preparada con {', '.join(originals[:3])}.",
            'cooking_time': 30,
            'servings': 2,
            'dietary_info': [],
            'model_version': 'cooky-v1'
        }
        
        for field, default_value in defaults.items():
            if field not in recipe or not recipe[field]:
                recipe[field] = default_value
        
        return recipe
    
    def _create_minimal_valid_recipe(self, originals: List[str]) -> Dict:
        """Crea una receta mínima pero válida como último recurso"""
        return {
            'name': f"Receta Simple con {originals[0] if originals else 'Ingredientes'}",
            'description': "Una receta básica preparada con los ingredientes disponibles.",
            'ingredients': create_fallback_ingredients(originals),
            'steps': create_default_steps(),
            'cooking_time': 30,
            'servings': 2,
            'dietary_info': [],
            'model_version': 'cooky-fallback-v1'
        }


# Instancia global para compatibilidad
_validator_instance = None

def get_recipe_validator() -> RecipeValidator:
    """Factory function para obtener instancia del validador"""
    global _validator_instance
    
    if _validator_instance is None:
        _validator_instance = RecipeValidator()
    
    return _validator_instance