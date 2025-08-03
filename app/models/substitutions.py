from typing import List
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Diccionario de sustituciones (podría venir de la base de datos)
SUBSTITUTIONS = {
    "lacteos": {
        "leche": ["leche de almendras", "leche de soja"],
        "queso": ["queso vegano", "tofu"]
    },
    "gluten": {
        "trigo": ["harina de arroz", "harina de almendras"]
    }
}

def apply_substitutions(
    ingredients: List[str],
    banned_ingredients: List[str],
    dietary_restrictions: List[str]
) -> List[str]:
    """
    Aplica sustituciones basadas en restricciones dietéticas
    """
    logger.info(f"Applying substitutions for {dietary_restrictions}")
    
    substituted_ingredients = []
    
    for ingredient in ingredients:
        if ingredient.lower() in banned_ingredients:
            continue
            
        sub_found = False
        for restriction in dietary_restrictions:
            if restriction in SUBSTITUTIONS:
                for original, substitutes in SUBSTITUTIONS[restriction].items():
                    if ingredient.lower() == original.lower():
                        substituted_ingredients.append(substitutes[0])
                        sub_found = True
                        break
        if not sub_found:
            substituted_ingredients.append(ingredient)
    
    return substituted_ingredients