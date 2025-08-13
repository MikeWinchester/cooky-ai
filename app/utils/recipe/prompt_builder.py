"""
Construcción de prompts optimizados para la generación de recetas
"""
from typing import List


def build_recipe_prompt(ingredients: List[str], prompt: str = None) -> str:
    """Construye el prompt optimizado para evitar ingredientes no solicitados"""
    ingredients_text = ", ".join(ingredients)
    
    strict_rules = f"""
REGLAS ABSOLUTAS:
1. USAR EXCLUSIVAMENTE estos ingredientes: {ingredients_text}
2. NO INVENTAR ingredientes adicionales bajo ninguna circunstancia
3. Ingredientes básicos como sal, pimienta o aceite deben ser considerados como ya disponibles

FORMATO REQUERIDO PARA LA RESPUESTA:
**NOMBRE:** [Nombre creativo de la receta]
**DESCRIPCIÓN:** [Breve descripción de 1-2 oraciones]
**INGREDIENTES:**
- [Cantidad] [Unidad] de [Ingrediente] (ej: 2 rebanadas de pan, 15 ml de mayonesa)
- [Cantidad] [Unidad] de [Ingrediente] (opcional)

**PASOS:**
1. [Acción clara] (Tiempo: X minutos)
2. [Acción clara] (Tiempo: X minutos)
...

**TIEMPO TOTAL:** [Suma de todos los tiempos] minutos
**PORCIONES:** [Número] personas
**INFORMACIÓN DIETÉTICA:** [etiquetas relevantes]

EJEMPLOS CORRECTOS:
- "2 rebanadas de pan"
- "15 ml de mayonesa" (1 cucharada)
- "5 ml de mostaza" (1 cucharadita)
- "1 hoja de lechuga"
"""
    
    return f"""Necesito una receta {prompt + ' ' if prompt else ''}usando SOLO estos ingredientes: {ingredients_text}.

{strict_rules}"""