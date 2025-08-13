"""
Estimación de tiempos de cocción y preparación
"""
import re
from typing import List, Dict


def estimate_step_time(step_text: str) -> int:
    """Estima el tiempo para un paso basado en su contenido"""
    if not step_text:
        return 0
    
    step_lower = step_text.lower()
    
    # Primero buscar tiempos explícitos en el texto
    time_patterns = [
        r'(\d+)\s*minutos?',
        r'(\d+)\s*min\b',
        r'durante\s*(\d+)\s*minutos?',
        r'por\s*(\d+)\s*minutos?'
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, step_text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    # Tiempos basados en acciones específicas
    time_mapping = [
        (["hornear", "asar", "gratinar", "cocinar al horno"], 25),
        (["hervir", "cocer", "sancochar", "cocinar"], 15),
        (["freír", "dorar", "saltear", "sofreír"], 8),
        (["tostar", "plancha", "grill"], 6),
        (["mezclar", "combinar", "integrar", "batir"], 3),
        (["picar", "cortar", "rebanar", "triturar", "rallar"], 4),
        (["lavar", "secar", "pelar", "limpiar"], 2),
        (["calentar", "derretir", "templar", "entibiar"], 4),
        (["decorar", "presentar", "armar", "montar"], 3),
        (["reposar", "descansar", "enfriar"], 10)
    ]
    
    for actions, time in time_mapping:
        if any(action in step_lower for action in actions):
            return time
    
    # Estimación por longitud y complejidad del paso
    word_count = len(step_text.split())
    if word_count > 25:
        return 8
    elif word_count > 15:
        return 6
    elif word_count > 10:
        return 4
    elif word_count > 5:
        return 2
    
    return 1


def extract_total_cooking_time(text: str, steps: List[Dict] = None) -> int:
    """Extrae tiempo total de cocción en minutos"""
    # Intentar extraer de texto primero
    time_patterns = [
        r'\*\*TIEMPO TOTAL:\*\*\s*(\d+)\s*minutos?',
        r'TIEMPO TOTAL:\s*(\d+)\s*minutos?',
        r'Tiempo total:\s*(\d+)\s*minutos?',
        r'(\d+)\s*minutos?\s*(?:total|en total)'
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                time_value = int(match.group(1))
                if 5 <= time_value <= 480:
                    return time_value
            except (ValueError, TypeError):
                continue
    
    # Calcular basado en pasos si están disponibles
    if steps:
        try:
            steps_total = sum(step.get('time', 0) or 0 for step in steps)
            if steps_total > 0:
                return steps_total
        except TypeError:
            pass
    
    # Tiempo por defecto basado en número de ingredientes
    return 30