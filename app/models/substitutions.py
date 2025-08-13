"""
Sistema de sustituciones de ingredientes basado en restricciones dietéticas
"""
from typing import List, Dict, Optional
from app.core.config import settings
from app.core.exceptions import IngredientProcessingError
import logging

logger = logging.getLogger(__name__)


class IngredientSubstitutions:
    """Manejador de sustituciones de ingredientes"""
    
    def __init__(self):
        self.substitutions = self._load_substitutions()
    
    def _load_substitutions(self) -> Dict[str, Dict[str, List[str]]]:
        """Carga el diccionario de sustituciones (en futuro podría venir de BD)"""
        return {
            "vegetariano": {
                "carne": ["proteína vegetal", "tofu", "seitán"],
                "pollo": ["tofu", "tempeh", "proteína de soja"],
                "pescado": ["algas nori", "tofu ahumado"],
                "jamón": ["jamón vegetal", "tofu ahumado"],
                "chorizo": ["chorizo vegetal", "tempeh especiado"]
            },
            "vegano": {
                # Incluye todo lo vegetariano más lácteos
                "carne": ["proteína vegetal", "tofu", "seitán"],
                "pollo": ["tofu", "tempeh", "proteína de soja"],
                "pescado": ["algas nori", "tofu ahumado"],
                "jamón": ["jamón vegetal", "tofu ahumado"],
                "leche": ["leche de almendras", "leche de soja", "leche de avena"],
                "queso": ["queso vegano", "levadura nutricional"],
                "mantequilla": ["margarina vegetal", "aceite de coco"],
                "huevo": ["harina de garbanzo", "semillas de lino molidas"],
                "yogur": ["yogur de coco", "yogur de soja"],
                "crema": ["crema de coco", "crema de anacardos"]
            },
            "sin_gluten": {
                "harina": ["harina de arroz", "harina de almendras", "harina de coco"],
                "pan": ["pan sin gluten", "tortillas de maíz"],
                "pasta": ["pasta de arroz", "pasta de quinoa"],
                "avena": ["avena certificada sin gluten", "quinoa"],
                "trigo": ["arroz", "quinoa", "maíz"]
            },
            "sin_lactosa": {
                "leche": ["leche sin lactosa", "leche de almendras", "leche de soja"],
                "queso": ["queso sin lactosa", "queso de cabra"],
                "yogur": ["yogur sin lactosa", "yogur de coco"],
                "mantequilla": ["margarina sin lactosa", "aceite de coco"],
                "crema": ["crema sin lactosa", "crema de coco"]
            },
            "keto": {
                "pan": ["pan keto", "hojas de lechuga"],
                "pasta": ["zoodles", "shirataki"],
                "arroz": ["coliflor rallada", "brócoli rallado"],
                "azúcar": ["stevia", "eritritol"],
                "harina": ["harina de almendras", "harina de coco"]
            },
            "bajo_en_grasa": {
                "aceite": ["spray antiadherente", "caldo de verduras"],
                "mantequilla": ["puré de manzana", "yogur griego"],
                "crema": ["leche evaporada", "yogur griego"],
                "queso": ["queso bajo en grasa", "requesón"]
            }
        }
    
    def apply_substitutions(
        self,
        ingredients: List[str],
        banned_ingredients: List[str],
        dietary_restrictions: List[str]
    ) -> List[str]:
        """
        Aplica sustituciones basadas en restricciones dietéticas
        
        Args:
            ingredients: Lista de ingredientes originales
            banned_ingredients: Ingredientes prohibidos
            dietary_restrictions: Restricciones dietéticas activas
            
        Returns:
            List[str]: Ingredientes con sustituciones aplicadas
            
        Raises:
            IngredientProcessingError: Si no quedan ingredientes válidos
        """
        try:
            logger.info(f"Aplicando sustituciones para restricciones: {dietary_restrictions}")
            
            # Normalizar entradas
            normalized_ingredients = [ing.strip().lower() for ing in ingredients if ing.strip()]
            normalized_banned = [ing.strip().lower() for ing in banned_ingredients if ing.strip()]
            
            if not normalized_ingredients:
                raise IngredientProcessingError("Lista de ingredientes vacía")
            
            substituted_ingredients = []
            substitutions_applied = []
            
            for ingredient in normalized_ingredients:
                # Saltar ingredientes prohibidos
                if ingredient in normalized_banned:
                    logger.debug(f"Ingrediente prohibido omitido: {ingredient}")
                    continue
                
                # Buscar sustituciones
                substitution_found = False
                
                for restriction in dietary_restrictions:
                    if restriction in self.substitutions:
                        substitution = self._find_substitution(ingredient, restriction)
                        if substitution:
                            substituted_ingredients.append(substitution)
                            substitutions_applied.append(f"{ingredient} → {substitution}")
                            substitution_found = True
                            break
                
                # Si no se encontró sustitución, mantener original
                if not substitution_found:
                    substituted_ingredients.append(ingredient)
            
            # Validar resultado
            if not substituted_ingredients:
                raise IngredientProcessingError("No quedan ingredientes válidos después de aplicar restricciones")
            
            # Log de sustituciones aplicadas
            if substitutions_applied:
                logger.info(f"Sustituciones aplicadas: {'; '.join(substitutions_applied)}")
            
            return substituted_ingredients
            
        except Exception as e:
            logger.error(f"Error aplicando sustituciones: {str(e)}")
            raise IngredientProcessingError(f"Error en sustituciones: {str(e)}")
    
    def _find_substitution(self, ingredient: str, restriction: str) -> Optional[str]:
        """
        Busca una sustitución específica para un ingrediente
        
        Args:
            ingredient: Ingrediente a sustituir
            restriction: Restricción dietética activa
            
        Returns:
            Optional[str]: Sustitución encontrada o None
        """
        restriction_subs = self.substitutions.get(restriction, {})
        
        # Búsqueda exacta
        if ingredient in restriction_subs:
            return restriction_subs[ingredient][0]  # Primera opción
        
        # Búsqueda parcial
        for original, substitutes in restriction_subs.items():
            if original in ingredient or ingredient in original:
                return substitutes[0]
        
        return None
    
    def get_available_substitutions(self, ingredient: str) -> Dict[str, List[str]]:
        """
        Obtiene todas las sustituciones disponibles para un ingrediente
        
        Args:
            ingredient: Ingrediente a consultar
            
        Returns:
            Dict: Mapa de restricción a lista de sustitutos
        """
        available = {}
        ingredient_lower = ingredient.lower()
        
        for restriction, subs in self.substitutions.items():
            for original, substitutes in subs.items():
                if original == ingredient_lower or original in ingredient_lower:
                    available[restriction] = substitutes
        
        return available
    
    def add_custom_substitution(
        self, 
        restriction: str, 
        original: str, 
        substitutes: List[str]
    ) -> None:
        """
        Añade una sustitución personalizada
        
        Args:
            restriction: Restricción dietética
            original: Ingrediente original
            substitutes: Lista de sustitutos
        """
        if restriction not in self.substitutions:
            self.substitutions[restriction] = {}
        
        self.substitutions[restriction][original.lower()] = substitutes
        logger.info(f"Sustitución personalizada añadida: {original} → {substitutes}")


# Instancia global
_substitutions_instance = None

def get_substitutions_manager() -> IngredientSubstitutions:
    """Factory function para obtener instancia del manejador de sustituciones"""
    global _substitutions_instance
    
    if _substitutions_instance is None:
        _substitutions_instance = IngredientSubstitutions()
    
    return _substitutions_instance


# Función de compatibilidad con código existente
def apply_substitutions(
    ingredients: List[str],
    banned_ingredients: List[str],
    dietary_restrictions: List[str]
) -> List[str]:
    """
    Función wrapper para mantener compatibilidad
    """
    manager = get_substitutions_manager()
    return manager.apply_substitutions(ingredients, banned_ingredients, dietary_restrictions)