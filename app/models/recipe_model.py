# app/models/recipe_model.py
import logging
from app.services.hf_api_service import hf_api
from typing import Dict, List
import re

logger = logging.getLogger(__name__)

async def generate_with_ai(ingredients: List[str], prompt: str = None) -> Dict:
    """
    Genera una receta usando la API de Hugging Face
    
    Args:
        ingredients: Lista de ingredientes
        prompt: Instrucciones adicionales
        
    Returns:
        Dict con la receta generada en el formato correcto para RecipeResponse
    """
    try:
        logger.info(f"Generando receta con ingredientes: {', '.join(ingredients)}")
        
        # Construir el prompt específico para recetas
        ingredients_text = ", ".join(ingredients)
        
        recipe_prompt = f"""Crea una receta completa usando estos ingredientes: {ingredients_text}

Requisitos:
- Nombre atractivo y descriptivo
- Lista de ingredientes con cantidades exactas (usar números, no "al gusto")
- Pasos detallados y numerados
- Tiempo de preparación y cocción en minutos
- Número de porciones

{f'Requisitos adicionales: {prompt}' if prompt else ''}

Formato la respuesta de manera clara y estructurada con títulos."""
        
        # Llamar a la API
        response = hf_api.generate_text(
            recipe_prompt,
            parameters={
                "max_new_tokens": 400,
                "temperature": 0.7,
                "do_sample": True,
                "return_full_text": False
            }
        )
        
        # Extraer el texto generado
        generated_text = response.get("generated_text", "")
        
        # Parsear y estructurar la respuesta
        structured_recipe = parse_ai_output_to_schema(generated_text, ingredients)
        
        logger.info("✅ Receta generada y estructurada exitosamente")
        return structured_recipe
        
    except Exception as e:
        logger.error(f"Error en la generación: {str(e)}")
        raise RuntimeError(f"Error al generar receta: {str(e)}")

def parse_ai_output_to_schema(text: str, original_ingredients: List[str]) -> Dict:
    try:
        # Extraer información básica
        name = extract_recipe_name(text) or "Receta Deliciosa"
        description = extract_description(text) or f"Una deliciosa receta preparada con {', '.join(original_ingredients[:3])}."
        
        # Extraer ingredientes estructurados (formato RecipeIngredient)
        ingredients_list = extract_recipe_ingredients(text, original_ingredients)
        
        # Extraer pasos estructurados (formato RecipeStep)
        steps_list = extract_recipe_steps(text)
        
        # Extraer tiempo total en minutos (int)
        cooking_time = extract_total_cooking_time(text)
        
        # Extraer porciones
        servings = extract_servings(text) or 2
        
        # Información dietética
        dietary_info = extract_dietary_info(text, original_ingredients)
        
        # Construir respuesta en el formato correcto para RecipeResponse
        recipe_response = {
            "name": name,
            "description": description,
            "ingredients": ingredients_list,
            "steps": steps_list,
            "cooking_time": cooking_time,
            "servings": servings,
            "dietary_info": dietary_info,
            "model_version": "cooky-mistral-7b-v1"
        }
        
        return recipe_response
        
    except Exception as e:
        logger.warning(f"Error parseando respuesta de IA: {e}")
        # Retornar estructura mínima válida en caso de error
        return create_fallback_recipe(original_ingredients)

def extract_recipe_name(text: str) -> str:
    """Extrae el nombre de la receta del texto"""
    lines = text.split('\n')
    for line in lines[:5]:  # Buscar en las primeras 5 líneas
        line = line.strip()
        if line and (
            line.startswith('#') or 
            'receta' in line.lower() or 
            (len(line) < 100 and any(word in line.lower() for word in ['pollo', 'pasta', 'sopa', 'ensalada', 'guiso']))
        ):
            return line.replace('#', '').strip()
    return "Receta Especial"

def extract_description(text: str) -> str:
    """Extrae o genera una descripción de la receta"""
    # Buscar párrafos descriptivos
    paragraphs = text.split('\n\n')
    for paragraph in paragraphs[:3]:
        if len(paragraph) > 50 and len(paragraph) < 200:
            sentences = paragraph.split('.')
            if len(sentences) > 0:
                return sentences[0].strip() + '.'
    
    return "Una receta deliciosa y fácil de preparar."

def extract_recipe_ingredients(text: str, original_ingredients: List[str]) -> List[Dict]:
    """
    Extrae ingredientes en formato RecipeIngredient
    Cada ingrediente debe tener: name, quantity (float), unit, is_optional (bool)
    """
    ingredients = []
    lines = text.split('\n')
    
    in_ingredients_section = False
    for line in lines:
        line = line.strip()
        
        # Detectar inicio de sección de ingredientes
        if any(keyword in line.lower() for keyword in ['ingrediente', 'materiale', 'necesitas']):
            in_ingredients_section = True
            continue
        
        # Detectar fin de sección de ingredientes
        if in_ingredients_section and any(keyword in line.lower() for keyword in ['paso', 'instruccion', 'preparacion']):
            break
        
        # Procesar líneas de ingredientes
        if in_ingredients_section and line:
            ingredient_dict = parse_ingredient_to_schema(line)
            if ingredient_dict:
                ingredients.append(ingredient_dict)
    
    # Si no se encontraron ingredientes, crear desde los originales
    if not ingredients:
        for i, ingredient in enumerate(original_ingredients):
            ingredients.append({
                "name": ingredient,
                "quantity": 1.0,  # Cantidad por defecto
                "unit": get_default_unit(ingredient),
                "is_optional": False
            })
    
    return ingredients

def parse_ingredient_to_schema(line: str) -> Dict:
    """
    Parsea una línea de ingrediente individual según el esquema RecipeIngredient
    """
    # Limpiar la línea
    line = re.sub(r'^[-*•\d+\.\)]+\s*', '', line).strip()
    
    if not line:
        return None
    
    # Patrones para extraer cantidad, unidad y nombre
    patterns = [
        # Patrón: "2 tazas de arroz" o "500 gr de pollo"
        r'(\d+(?:\.\d+)?)\s*(gr?|kg|ml|l|litros?|tazas?|cucharadas?|cdas?|cdts?|unidades?|piezas?|dientes?)\s+(?:de\s+)?(.+)',
        # Patrón: "2 huevos" (solo número y ingrediente)
        r'(\d+(?:\.\d+)?)\s+(.+)',
        # Patrón: solo ingrediente
        r'(.+)'
    ]
    
    is_optional = 'opcional' in line.lower() or 'al gusto' in line.lower()
    
    for pattern in patterns:
        match = re.match(pattern, line, re.IGNORECASE)
        if match:
            groups = match.groups()
            if len(groups) == 3:
                quantity = safe_float_conversion(groups[0])
                return {
                    "name": groups[2].strip(),
                    "quantity": quantity,
                    "unit": standardize_unit(groups[1]),
                    "is_optional": is_optional
                }
            elif len(groups) == 2:
                quantity = safe_float_conversion(groups[0])
                return {
                    "name": groups[1].strip(),
                    "quantity": quantity,
                    "unit": get_default_unit(groups[1]),
                    "is_optional": is_optional
                }
            else:
                return {
                    "name": groups[0].strip(),
                    "quantity": 1.0,
                    "unit": get_default_unit(groups[0]),
                    "is_optional": is_optional
                }
    
    return {
        "name": line,
        "quantity": 1.0,
        "unit": "unidad",
        "is_optional": is_optional
    }

def safe_float_conversion(value: str) -> float:
    """Convierte string a float de manera segura"""
    try:
        # Manejar fracciones simples como "1/2"
        if '/' in value:
            parts = value.split('/')
            if len(parts) == 2:
                return float(parts[0]) / float(parts[1])
        
        return float(value)
    except (ValueError, ZeroDivisionError):
        return 1.0

def standardize_unit(unit: str) -> str:
    """Estandariza las unidades de medida"""
    unit = unit.lower().strip()
    
    unit_mapping = {
        'gr': 'gramos',
        'g': 'gramos',
        'kg': 'kilogramos',
        'ml': 'mililitros',
        'l': 'litros',
        'litro': 'litros',
        'litros': 'litros',
        'taza': 'tazas',
        'tazas': 'tazas',
        'cucharada': 'cucharadas',
        'cucharadas': 'cucharadas',
        'cda': 'cucharadas',
        'cdas': 'cucharadas',
        'cucharadita': 'cucharaditas',
        'cdt': 'cucharaditas',
        'cdts': 'cucharaditas',
        'unidad': 'unidades',
        'unidades': 'unidades',
        'pieza': 'piezas',
        'piezas': 'piezas',
        'diente': 'dientes',
        'dientes': 'dientes'
    }
    
    return unit_mapping.get(unit, unit)

def get_default_unit(ingredient_name: str) -> str:
    """Asigna unidad por defecto según el tipo de ingrediente"""
    ingredient_name = ingredient_name.lower()
    
    if any(word in ingredient_name for word in ['ajo', 'diente']):
        return 'dientes'
    elif any(word in ingredient_name for word in ['huevo', 'cebolla', 'tomate', 'papa']):
        return 'unidades'
    elif any(word in ingredient_name for word in ['sal', 'pimienta', 'azúcar', 'harina']):
        return 'gramos'
    elif any(word in ingredient_name for word in ['aceite', 'agua', 'leche', 'caldo']):
        return 'mililitros'
    else:
        return 'unidades'

def extract_recipe_steps(text: str) -> List[Dict]:
    """
    Extrae pasos en formato RecipeStep
    Cada paso debe tener: step (str), time (Optional[int])
    """
    steps = []
    lines = text.split('\n')
    
    in_steps_section = False
    
    for line in lines:
        line = line.strip()
        
        # Detectar inicio de sección de pasos
        if any(keyword in line.lower() for keyword in ['paso', 'instruccion', 'preparacion', 'elaboracion']):
            in_steps_section = True
            continue
        
        # Procesar líneas de pasos
        if in_steps_section and line:
            # Si la línea empieza con número, es un paso
            if re.match(r'^\d+[\.\)]\s*', line) or len(line) > 20:
                step_text = re.sub(r'^\d+[\.\)]\s*', '', line).strip()
                if step_text:
                    # Extraer tiempo del paso si está mencionado
                    step_time = extract_time_from_step(step_text)
                    
                    steps.append({
                        "step": step_text,
                        "time": step_time  # None si no se encuentra tiempo específico
                    })
    
    # Si no se encontraron pasos, crear pasos básicos
    if not steps:
        steps = [
            {
                "step": "Preparar todos los ingredientes y tenerlos listos.",
                "time": None
            },
            {
                "step": "Seguir el método de cocción tradicional para estos ingredientes.",
                "time": None
            },
            {
                "step": "Servir caliente y disfrutar.",
                "time": None
            }
        ]
    
    return steps

def extract_time_from_step(step_text: str) -> int:
    """Extrae tiempo específico de un paso (en minutos)"""
    time_patterns = [
        r'(\d+)\s*minutos?',
        r'(\d+)\s*min',
        r'durante\s*(\d+)\s*minutos?',
        r'por\s*(\d+)\s*minutos?'
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, step_text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return None

def extract_total_cooking_time(text: str) -> int:
    """
    Extrae tiempo total de cocción en minutos (int)
    """
    time_patterns = [
        r'tiempo total[:\s]+(\d+)\s*(?:min|minutos?)',
        r'(\d+)\s*(?:min|minutos?)\s+total',
        r'preparaci[óo]n[:\s]+(\d+)\s*(?:min|minutos?)',
        r'cocci[óo]n[:\s]+(\d+)\s*(?:min|minutos?)',
        r'(\d+)\s*(?:min|minutos?)'
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return 30  # Tiempo por defecto en minutos

def extract_servings(text: str) -> int:
    """Extrae número de porciones"""
    serving_patterns = [
        r'(\d+)\s*(?:porcion|racion|persona|serving)',
        r'rinde\s*(\d+)',
        r'para\s*(\d+)'
    ]
    
    for pattern in serving_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return 2  # Por defecto según el esquema

def extract_dietary_info(text: str, ingredients: List[str]) -> List[str]:
    """Extrae información dietética de la receta"""
    dietary_tags = []
    text_lower = text.lower()
    ingredients_text = ' '.join(ingredients).lower()
    
    # Detectar tags dietéticos comunes
    if not any(meat in ingredients_text for meat in ['pollo', 'carne', 'pescado', 'jamón']):
        if not any(dairy in ingredients_text for dairy in ['queso', 'leche', 'crema', 'mantequilla']):
            dietary_tags.append('vegano')
        else:
            dietary_tags.append('vegetariano')
    
    if 'sin gluten' in text_lower or not any(gluten in ingredients_text for gluten in ['harina', 'pan', 'pasta']):
        dietary_tags.append('sin gluten')
    
    if 'bajo en grasa' in text_lower or 'light' in text_lower:
        dietary_tags.append('bajo en grasa')
    
    return dietary_tags

def create_fallback_recipe(original_ingredients: List[str]) -> Dict:
    """Crea una receta básica como fallback con el formato correcto"""
    return {
        "name": f"Receta con {', '.join(original_ingredients[:2])}",
        "description": f"Una deliciosa receta preparada con {', '.join(original_ingredients)}.",
        "ingredients": [
            {
                "name": ingredient,
                "quantity": 1.0,
                "unit": get_default_unit(ingredient),
                "is_optional": False
            } for ingredient in original_ingredients
        ],
        "steps": [
            {
                "step": "Preparar y lavar todos los ingredientes.",
                "time": None
            },
            {
                "step": "Cocinar según el método tradicional.",
                "time": None
            },
            {
                "step": "Servir caliente y disfrutar.",
                "time": None
            }
        ],
        "cooking_time": 30,  # int en minutos
        "servings": 2,
        "dietary_info": [],
        "model_version": "cooky-mistral-7b-v1"
    }