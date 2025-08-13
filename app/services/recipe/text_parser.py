"""
Parser de texto para extraer secciones específicas de recetas generadas
"""
import re
from typing import List, Dict
from app.utils.recipe.time_estimator import estimate_step_time
from .fallback import create_default_steps


def extract_recipe_steps(text: str) -> List[Dict]:
    """Extrae y valida los pasos de la receta"""
    steps = []
    
    # Buscar sección de pasos con patrón más flexible
    steps_match = re.search(
        r'(?:\*\*PASOS:\*\*|PASOS:|Pasos de preparación:)\s*\n(.*?)(?=\*\*|\Z)', 
        text, 
        re.DOTALL | re.IGNORECASE
    )
    
    if not steps_match:
        return create_default_steps()
    
    steps_text = steps_match.group(1).strip()
    
    # Extraer pasos numerados (1., 2., etc.) o con viñetas
    step_pattern = r'^\s*(\d+)\.\s*(.+?)(?=\s*\d+\.|\s*$|\s*\(Tiempo:\s*(\d+)\s*minutos?\))'
    
    for line in steps_text.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        # Buscar paso con tiempo
        time_match = re.search(r'\(Tiempo:\s*(\d+)\s*minutos?\)', line)
        time = int(time_match.group(1)) if time_match else estimate_step_time(line)
        
        # Buscar número de paso
        step_match = re.match(r'^\s*(\d+)\.\s*(.+)', line)
        if step_match:
            step_text = step_match.group(2)
            if time_match:
                step_text = step_text.replace(time_match.group(0), '').strip()
            
            steps.append({
                "step": step_text,
                "time": time
            })
        elif steps:  # Continuación del paso anterior
            steps[-1]["step"] += " " + line
    
    return steps if steps else create_default_steps()