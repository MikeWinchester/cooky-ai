"""
Procesador consolidado para recetas - Combina ingredient_processor y text_parser
"""
import re
import logging
from typing import Dict, List, Optional
from fuzzywuzzy import fuzz
from app.utils.recipe.unit_standardizer import standardize_unit, get_default_unit
from app.utils.recipe.time_estimator import estimate_step_time
from app.services.recipe.fallback import create_fallback_ingredients, create_default_steps

logger = logging.getLogger(__name__)


class RecipeProcessor:
    """Procesador principal para extraer y validar componentes de recetas"""
    
    def extract_and_validate_ingredients(self, text: str, original_ingredients: List[str]) -> List[Dict]:
        """Extrae y valida ingredientes con máxima precisión"""
        try:
            # Extraer sección de ingredientes
            ingredient_section = self._extract_ingredient_section(text)
            
            if not ingredient_section:
                logger.warning("No se encontró sección de ingredientes")
                return create_fallback_ingredients(original_ingredients)
            
            # Procesar líneas de ingredientes
            ingredients = self._parse_ingredient_lines(ingredient_section)
            
            if not ingredients:
                logger.warning("No se pudieron parsear ingredientes")
                return create_fallback_ingredients(original_ingredients)
            
            # Hacer matching con ingredientes originales
            matched_ingredients = self._match_with_original_ingredients(ingredients, original_ingredients)
            
            # Validación final
            if len(matched_ingredients) < len(original_ingredients):
                logger.warning(
                    f"Faltan ingredientes. Esperados: {original_ingredients}, "
                    f"Encontrados: {[i['name'] for i in matched_ingredients]}"
                )
                # Añadir ingredientes faltantes
                matched_ingredients = self._add_missing_ingredients(
                    matched_ingredients, 
                    original_ingredients
                )
            
            return matched_ingredients
            
        except Exception as e:
            logger.error(f"Error extrayendo ingredientes: {str(e)}")
            return create_fallback_ingredients(original_ingredients)
    
    def extract_recipe_steps(self, text: str) -> List[Dict]:
        """Extrae y valida los pasos de la receta"""
        try:
            steps = []
            
            # Buscar sección de pasos
            steps_section = self._extract_steps_section(text)
            
            if not steps_section:
                logger.warning("No se encontró sección de pasos")
                return create_default_steps()
            
            # Procesar pasos
            steps = self._parse_step_lines(steps_section)
            
            if not steps:
                logger.warning("No se pudieron parsear pasos")
                return create_default_steps()
            
            # Validar y ordenar pasos
            return self._validate_and_order_steps(steps)
            
        except Exception as e:
            logger.error(f"Error extrayendo pasos: {str(e)}")
            return create_default_steps()
    
    def _extract_ingredient_section(self, text: str) -> Optional[str]:
        """Extrae la sección de ingredientes del texto"""
        patterns = [
            r'(?:\*\*INGREDIENTES:\*\*|INGREDIENTES:)\s*\n((?:.|\n)*?)(?=\n\s*\*\*PASOS:\*\*|\n\s*PASOS:|$)',
            r'(?:\*\*Ingredientes:\*\*|Ingredientes:)\s*\n((?:.|\n)*?)(?=\n\s*\*\*Pasos:\*\*|\n\s*Pasos:|$)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_steps_section(self, text: str) -> Optional[str]:
        """Extrae la sección de pasos del texto"""
        patterns = [
            r'(?:\*\*PASOS:\*\*|PASOS:)\s*\n(.*?)(?=\*\*|\Z)',
            r'(?:\*\*Pasos:\*\*|Pasos:)\s*\n(.*?)(?=\*\*|\Z)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _parse_ingredient_lines(self, section: str) -> List[Dict]:
        """Parsea líneas de ingredientes desde una sección"""
        ingredients = []
        lines = [line.strip() for line in section.split('\n') if line.strip()]
        
        for line in lines:
            # Saltar líneas que no son ingredientes
            if self._should_skip_line(line):
                continue
            
            ingredient = self._parse_single_ingredient_line(line)
            if ingredient:
                ingredients.append(ingredient)
        
        return ingredients
    
    def _parse_step_lines(self, section: str) -> List[Dict]:
        """Parsea líneas de pasos desde una sección"""
        steps = []
        lines = [line.strip() for line in section.split('\n') if line.strip()]
        
        for line in lines:
            if not line:
                continue
            
            step = self._parse_single_step_line(line)
            if step:
                steps.append(step)
            elif steps:  # Continuación del paso anterior
                steps[-1]["step"] += " " + line
        
        return steps
    
    def _should_skip_line(self, line: str) -> bool:
        """Determina si una línea debe saltarse durante el parsing"""
        skip_patterns = [
            r'^(TIEMPO|PORCIONES|INFORMACIÓN)',
            r'^\s*$',  # Líneas vacías
            r'^\*\*[A-Z]+:\*\*'  # Headers de sección
        ]
        
        return any(re.match(pattern, line, re.IGNORECASE) for pattern in skip_patterns)
    
    def _parse_single_ingredient_line(self, line: str) -> Optional[Dict]:
        """Parsea una línea individual de ingrediente"""
        # Limpiar prefijos comunes
        line = re.sub(r'^[-*•\d+\.\)]+\s*', '', line).strip()
        if not line:
            return None
        
        # Patrón para ml (15 ml = 1 cucharada, 5 ml = 1 cucharadita)
        ml_match = re.match(r'(\d+)\s*ml\s+de\s+([a-zA-Záéíóúñ\s]+)', line, re.IGNORECASE)
        if ml_match:
            quantity_ml = int(ml_match.group(1))
            name = ml_match.group(2).strip()
            
            if quantity_ml == 15:
                return {"name": name, "quantity": 1, "unit": "cucharada", "is_optional": False}
            elif quantity_ml == 5:
                return {"name": name, "quantity": 1, "unit": "cucharadita", "is_optional": False}
            else:
                return {"name": name, "quantity": quantity_ml, "unit": "ml", "is_optional": False}
        
        # Patrón completo: cantidad + unidad + ingrediente
        complete_pattern = r'(\d+(?:\.\d+)?)\s+([a-zA-Záéíóúñ]+)\s+(?:de\s+)?([a-zA-Záéíóúñ\s]+)'
        complete_match = re.match(complete_pattern, line, re.IGNORECASE)
        
        if complete_match:
            return {
                "name": complete_match.group(3).strip(),
                "quantity": float(complete_match.group(1)),
                "unit": standardize_unit(complete_match.group(2)),
                "is_optional": 'opcional' in line.lower()
            }
        
        # Patrón simple: cantidad + ingrediente
        simple_pattern = r'(\d+(?:\.\d+)?)\s+([a-zA-Záéíóúñ\s]+)'
        simple_match = re.match(simple_pattern, line, re.IGNORECASE)
        
        if simple_match:
            name = simple_match.group(2).strip()
            return {
                "name": name,
                "quantity": float(simple_match.group(1)),
                "unit": get_default_unit(name),
                "is_optional": 'opcional' in line.lower()
            }
        
        # Si no coincide con ningún patrón, intentar extraer solo el nombre
        cleaned_name = re.sub(r'[^\w\s]', '', line).strip()
        if cleaned_name:
            return {
                "name": cleaned_name,
                "quantity": 1.0,
                "unit": get_default_unit(cleaned_name),
                "is_optional": 'opcional' in line.lower()
            }
        
        return None
    
    def _parse_single_step_line(self, line: str) -> Optional[Dict]:
        """Parsea una línea individual de paso"""
        # Extraer tiempo si está presente
        time_match = re.search(r'\(Tiempo:\s*(\d+)\s*minutos?\)', line, re.IGNORECASE)
        time = int(time_match.group(1)) if time_match else estimate_step_time(line)
        
        # Buscar número de paso
        step_match = re.match(r'^\s*(\d+)\.\s*(.+)', line)
        if step_match:
            step_text = step_match.group(2)
            # Remover indicación de tiempo del texto
            if time_match:
                step_text = step_text.replace(time_match.group(0), '').strip()
            
            return {
                "step": step_text,
                "time": time,
                "order": int(step_match.group(1))
            }
        
        return None
    
    def _match_with_original_ingredients(self, extracted: List[Dict], originals: List[str]) -> List[Dict]:
        """Hace matching inteligente entre ingredientes extraídos y originales"""
        matched = []
        used_originals = set()
        
        # Matching con fuzzy string matching mejorado
        for ingredient in extracted:
            best_match = None
            best_score = 0
            
            for original in originals:
                if original.lower() in used_originals:
                    continue
                
                # Múltiples métricas de matching
                token_score = fuzz.token_set_ratio(ingredient['name'].lower(), original.lower())
                partial_score = fuzz.partial_ratio(ingredient['name'].lower(), original.lower())
                score = max(token_score, partial_score)
                
                if score > best_score:
                    best_score = score
                    best_match = original
            
            # Umbral de matching más flexible
            if best_score > 60:
                matched.append({
                    "name": best_match,
                    "quantity": ingredient['quantity'],
                    "unit": ingredient['unit'],
                    "is_optional": ingredient.get('is_optional', False)
                })
                used_originals.add(best_match.lower())
        
        return matched
    
    def _add_missing_ingredients(self, matched: List[Dict], originals: List[str]) -> List[Dict]:
        """Añade ingredientes originales que no fueron encontrados"""
        matched_names = {ing['name'].lower() for ing in matched}
        
        for original in originals:
            if original.lower() not in matched_names:
                matched.append({
                    "name": original,
                    "quantity": 1.0,
                    "unit": get_default_unit(original),
                    "is_optional": False
                })
        
        return matched
    
    def _validate_and_order_steps(self, steps: List[Dict]) -> List[Dict]:
        """Valida y ordena los pasos de la receta"""
        if not steps:
            return create_default_steps()
        
        # Asignar orden si no existe
        for i, step in enumerate(steps):
            if 'order' not in step or step['order'] is None:
                step['order'] = i + 1
        
        # Ordenar por número de paso
        ordered_steps = sorted(steps, key=lambda x: x.get('order', 999))
        
        # Remover campo 'order' para el resultado final
        for step in ordered_steps:
            step.pop('order', None)
        
        return ordered_steps


# Instancia global para compatibilidad
_processor_instance = None

def get_recipe_processor() -> RecipeProcessor:
    """Factory function para obtener instancia del procesador"""
    global _processor_instance
    
    if _processor_instance is None:
        _processor_instance = RecipeProcessor()
    
    return _processor_instance