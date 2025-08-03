from typing import List
from app.core.config import settings

def validate_ingredients(ingredients: List[str]) -> bool:
    """Valida la lista de ingredientes"""
    if not ingredients:
        return False
        
    if len(ingredients) > settings.MAX_INGREDIENTS:
        return False
        
    return all(isinstance(i, str) and len(i) > 0 for i in ingredients)

def validate_prompt(prompt: str) -> bool:
    """Valida el texto del prompt"""
    if prompt and len(prompt) > settings.MAX_PROMPT_LENGTH:
        return False
    return True