"""
Estandarización y manejo de unidades de medida para ingredientes
"""


def standardize_unit(unit: str) -> str:
    """Estandariza unidades manteniendo las específicas"""
    unit = unit.lower().strip()
    unit_mapping = {
        'cda': 'cucharadas', 'cdas': 'cucharadas', 'cucharada': 'cucharadas',
        'cdta': 'cucharaditas', 'cucharadita': 'cucharaditas',
        'rebanada': 'rebanadas', 'loncha': 'lonchas', 'hoja': 'hojas',
        'rodaja': 'rodajas', 'g': 'gramos', 'ml': 'mililitros',
        'gr': 'gramos', 'gramo': 'gramos', 'kg': 'kilogramos',
        'l': 'litros', 'lt': 'litros', 'taza': 'tazas'
    }
    return unit_mapping.get(unit, unit)


def get_default_unit(ingredient_name: str) -> str:
    """Asigna unidad por defecto según el tipo de ingrediente"""
    ingredient_lower = ingredient_name.lower()
    
    specific_units = {
        'mayonesa': 'cucharadas',
        'mostaza': 'cucharaditas', 
        'ketchup': 'cucharaditas',
        'aceite': 'cucharadas',
        'pan': 'rebanadas',
        'jamón': 'lonchas',
        'queso': 'lonchas',
        'lechuga': 'hojas',
        'tomate': 'rodajas',
        'cebolla': 'rodajas',
        'tortilla': 'unidades'
    }
    
    for ingredient, unit in specific_units.items():
        if ingredient in ingredient_lower:
            return unit
    
    return 'unidades'