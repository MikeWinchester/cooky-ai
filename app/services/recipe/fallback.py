"""
Manejo de fallbacks cuando falla la generación o parsing de recetas
"""
from typing import Dict, List
from app.utils.recipe.unit_standardizer import get_default_unit
import logging

logger = logging.getLogger(__name__)


def create_fallback_ingredients(original_ingredients: List[str]) -> List[Dict]:
    """
    Crea ingredientes fallback basados en la lista original
    
    Args:
        original_ingredients: Lista de ingredientes originales
        
    Returns:
        List[Dict]: Lista de ingredientes con estructura válida
    """
    if not original_ingredients:
        return [{
            "name": "Ingredientes disponibles",
            "quantity": 1.0,
            "unit": "unidades",
            "is_optional": False
        }]
    
    return [
        {
            "name": ingredient.strip().title(),
            "quantity": 1.0,
            "unit": get_default_unit(ingredient),
            "is_optional": False
        } for ingredient in original_ingredients if ingredient.strip()
    ]


def create_default_steps() -> List[Dict]:
    """
    Crea pasos por defecto cuando falla el parsing
    
    Returns:
        List[Dict]: Lista de pasos básicos de preparación
    """
    return [
        {
            "step": "Preparar y lavar todos los ingredientes necesarios",
            "time": 5
        },
        {
            "step": "Procesar los ingredientes según el método de cocción apropiado",
            "time": 15
        },
        {
            "step": "Combinar todos los ingredientes siguiendo las técnicas culinarias tradicionales",
            "time": 10
        },
        {
            "step": "Servir inmediatamente y disfrutar de la preparación",
            "time": 2
        }
    ]


def create_fallback_recipe(original_ingredients: List[str]) -> Dict:
    """
    Crea una receta básica como fallback con valores por defecto seguros
    
    Args:
        original_ingredients: Lista de ingredientes originales
        
    Returns:
        Dict: Receta fallback completa y válida
    """
    if not original_ingredients:
        original_ingredients = ["ingredientes disponibles"]
    
    # Determinar nombre inteligente
    main_ingredient = original_ingredients[0].strip().title()
    recipe_name = _generate_fallback_name(original_ingredients)
    
    # Generar descripción básica
    description = _generate_fallback_description(original_ingredients)
    
    # Calcular tiempo total de los pasos por defecto
    default_steps = create_default_steps()
    total_time = sum(step.get('time', 0) for step in default_steps)
    
    logger.warning(f"Usando receta fallback: {recipe_name}")
    
    return {
        "name": recipe_name,
        "description": description,
        "ingredients": create_fallback_ingredients(original_ingredients),
        "steps": default_steps,
        "cooking_time": total_time,
        "servings": 2,
        "dietary_info": _infer_dietary_info(original_ingredients),
        "model_version": "cooky-fallback-v1",
        "difficulty": "fácil"
    }


def _generate_fallback_name(ingredients: List[str]) -> str:
    """Genera un nombre inteligente para la receta fallback"""
    if not ingredients:
        return "Receta Básica"
    
    main_ingredient = ingredients[0].strip().title()
    
    # Patrones de nombres según ingredientes
    if len(ingredients) == 1:
        return f"Preparación de {main_ingredient}"
    elif len(ingredients) == 2:
        return f"{ingredients[0].title()} con {ingredients[1].title()}"
    else:
        return f"Receta de {main_ingredient} y Más"


def _generate_fallback_description(ingredients: List[str]) -> str:
    """Genera una descripción básica para la receta fallback"""
    if not ingredients:
        return "Una receta básica preparada con ingredientes simples."
    
    ingredient_text = ", ".join(ingredients[:3])
    
    descriptions = [
        f"Una preparación casera y deliciosa con {ingredient_text}.",
        f"Receta tradicional que combina {ingredient_text} de manera sencilla.",
        f"Plato nutritivo y fácil de preparar usando {ingredient_text}."
    ]
    
    # Seleccionar descripción basada en el primer ingrediente
    index = len(ingredients[0]) % len(descriptions)
    return descriptions[index]


def _infer_dietary_info(ingredients: List[str]) -> List[str]:
    """
    Infiere información dietética básica de los ingredientes
    
    Args:
        ingredients: Lista de ingredientes
        
    Returns:
        List[str]: Tags dietéticas inferidas
    """
    ingredients_text = ' '.join(ingredients).lower()
    dietary_tags = []
    
    # Detectar categorías dietéticas
    meat_keywords = ['pollo', 'carne', 'pescado', 'jamón', 'cerdo', 'res', 'pavo']
    dairy_keywords = ['queso', 'leche', 'crema', 'mantequilla', 'yogur']
    gluten_keywords = ['harina', 'pan', 'pasta', 'trigo', 'avena']
    
    has_meat = any(meat in ingredients_text for meat in meat_keywords)
    has_dairy = any(dairy in ingredients_text for dairy in dairy_keywords)
    has_gluten = any(gluten in ingredients_text for gluten in gluten_keywords)
    
    # Clasificación dietética
    if not has_meat:
        if not has_dairy:
            dietary_tags.append('vegano')
        else:
            dietary_tags.append('vegetariano')
    
    if not has_gluten:
        dietary_tags.append('sin_gluten')
    
    # Tags adicionales por defecto
    dietary_tags.append('casero')
    
    return dietary_tags


def create_emergency_recipe() -> Dict:
    """
    Crea una receta de emergencia cuando todo falla
    
    Returns:
        Dict: Receta de emergencia mínima pero válida
    """
    logger.error("Creando receta de emergencia - fallo total en generación")
    
    return {
        "name": "Receta de Emergencia",
        "description": "Una receta básica cuando no se pueden procesar los ingredientes solicitados.",
        "ingredients": [
            {
                "name": "Ingredientes disponibles",
                "quantity": 1.0,
                "unit": "porción",
                "is_optional": False
            }
        ],
        "steps": [
            {
                "step": "Usar los ingredientes disponibles de la manera más apropiada",
                "time": 20
            },
            {
                "step": "Servir y disfrutar",
                "time": 2
            }
        ],
        "cooking_time": 22,
        "servings": 1,
        "dietary_info": ["básico"],
        "model_version": "cooky-emergency-v1",
        "difficulty": "muy_fácil"
    }