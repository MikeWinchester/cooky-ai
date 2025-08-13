"""
Utilidades consolidadas para procesamiento de texto - 
Combina text_extractors.py y funcionalidades relacionadas
"""
import re
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class TextProcessor:
    """Procesador centralizado de texto para extraer información de recetas"""
    
    @staticmethod
    def extract_recipe_name(text: str, ingredients: List[str] = None) -> Optional[str]:
        """
        Extrae el nombre de la receta del texto generado
        
        Args:
            text: Texto completo de la receta
            ingredients: Lista de ingredientes para generar nombre fallback
            
        Returns:
            Optional[str]: Nombre de la receta o None
        """
        # Patrones de búsqueda ordenados por prioridad
        name_patterns = [
            r'\*\*NOMBRE:\*\*\s*([^\n]+?)\s*(?:\n|$)',
            r'NOMBRE:\s*([^\n]+?)\s*(?:\n|$)',
            r'^\s*#\s*([^\n]+?)\s*(?:\n|$)',
            r'^\s*\*\*([^\n]+?)\*\*\s*(?:\n|$)',
            r'^([A-ZÁÉÍÓÚÑ][a-záéíóúñ\s]+)(?:\n|$)'  # Título en mayúscula inicial
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text.strip(), re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                if TextProcessor._is_valid_recipe_name(name):
                    return name[:60]  # Limitar longitud
        
        # Buscar en primeras líneas que parezcan título
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        for line in lines[:3]:
            if TextProcessor._looks_like_title(line):
                return line[:60]
        
        # Generar nombre basado en ingredientes
        return TextProcessor._generate_name_from_ingredients(ingredients)
    
    @staticmethod
    def extract_description(text: str, ingredients: List[str]) -> str:
        """
        Extrae o genera una descripción de la receta
        
        Args:
            text: Texto completo de la receta
            ingredients: Lista de ingredientes para descripción fallback
            
        Returns:
            str: Descripción de la receta
        """
        # Buscar descripción explícita
        desc_patterns = [
            r'\*\*DESCRIPCIÓN:\*\*\s*([^\n*]+)',
            r'DESCRIPCIÓN:\s*([^\n*]+)',
            r'Descripción:\s*([^\n*]+)'
        ]
        
        for pattern in desc_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                desc = match.group(1).strip()
                if len(desc) > 10 and not desc.isdigit():
                    return desc[:200]  # Limitar longitud
        
        # Buscar párrafos descriptivos en el texto
        paragraphs = re.split(r'\n\s*\n', text)
        for paragraph in paragraphs[:3]:
            cleaned = paragraph.strip()
            if (50 < len(cleaned) < 300 and 
                not any(keyword in cleaned.lower() for keyword in ['ingredientes', 'pasos', 'preparación', 'tiempo']) and
                not re.match(r'^\d+\.', cleaned)):
                
                # Tomar la primera oración
                sentences = re.split(r'[.!?]+', cleaned)
                if sentences and len(sentences[0]) > 20:
                    return sentences[0].strip() + '.'
        
        # Descripción por defecto
        return TextProcessor._generate_description_from_ingredients(ingredients)
    
    @staticmethod
    def extract_servings(text: str) -> int:
        """
        Extrae número de porciones del texto
        
        Args:
            text: Texto completo de la receta
            
        Returns:
            int: Número de porciones (por defecto 2)
        """
        serving_patterns = [
            r'\*\*PORCIONES:\*\*\s*(\d+)\s*(?:personas?|porciones?)',
            r'PORCIONES:\s*(\d+)\s*(?:personas?|porciones?)',
            r'Porciones:\s*(\d+)',
            r'(\d+)\s*(?:porcion|racion|persona|serving)s?',
            r'rinde\s*(?:para\s*)?(\d+)',
            r'para\s*(\d+)\s*(?:personas?|porciones?)'
        ]
        
        for pattern in serving_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    servings = int(match.group(1))
                    if 1 <= servings <= 20:
                        return servings
                except ValueError:
                    continue
        
        return 2  # Valor por defecto
    
    @staticmethod
    def extract_dietary_info(text: str, ingredients: List[str]) -> List[str]:
        """
        Extrae información dietética de la receta
        
        Args:
            text: Texto completo de la receta
            ingredients: Lista de ingredientes para inferir tags
            
        Returns:
            List[str]: Lista de tags dietéticas
        """
        dietary_tags = []
        text_lower = text.lower()
        ingredients_text = ' '.join(ingredients).lower()
        
        # Buscar tags explícitas en el texto
        explicit_tags = TextProcessor._extract_explicit_dietary_tags(text_lower)
        dietary_tags.extend(explicit_tags)
        
        # Inferir tags basándose en ingredientes
        inferred_tags = TextProcessor._infer_dietary_tags_from_ingredients(ingredients_text)
        dietary_tags.extend(inferred_tags)
        
        # Remover duplicados manteniendo orden
        return list(dict.fromkeys(dietary_tags))
    
    @staticmethod
    def extract_difficulty_level(text: str, steps_count: int = 0) -> str:
        """
        Extrae o infiere el nivel de dificultad
        
        Args:
            text: Texto completo de la receta
            steps_count: Número de pasos de la receta
            
        Returns:
            str: Nivel de dificultad
        """
        # Buscar nivel explícito
        difficulty_patterns = [
            r'dificultad:\s*(fácil|medio|difícil|muy fácil|muy difícil)',
            r'nivel:\s*(fácil|medio|difícil|muy fácil|muy difícil)',
            r'(fácil|medio|difícil)\s*de\s*preparar'
        ]
        
        for pattern in difficulty_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).lower()
        
        # Inferir basándose en características
        return TextProcessor._infer_difficulty(text, steps_count)
    
    # Métodos auxiliares privados
    @staticmethod
    def _is_valid_recipe_name(name: str) -> bool:
        """Valida si un texto parece un nombre válido de receta"""
        if not name or len(name) < 3:
            return False
        
        # Excluir patrones que no son nombres
        invalid_patterns = [
            r'^(ingredientes|pasos|preparación)',
            r'^\d+[\.\)]',  # Números de lista
            r'^[*\-•]',     # Viñetas
            r'tiempo|minutos|porciones'
        ]
        
        for pattern in invalid_patterns:
            if re.search(pattern, name, re.IGNORECASE):
                return False
        
        return True
    
    @staticmethod
    def _looks_like_title(line: str) -> bool:
        """Determina si una línea parece un título"""
        return (
            5 < len(line) < 60 and
            not any(keyword in line.lower() for keyword in ['ingredientes', 'pasos', 'descripción', 'tiempo']) and
            not re.match(r'^\d+[\.\)]', line) and
            not line.startswith(('*', '-', '•')) and
            not line.endswith(('.', '!', '?'))
        )
    
    @staticmethod
    def _generate_name_from_ingredients(ingredients: List[str]) -> str:
        """Genera nombre basado en ingredientes"""
        if not ingredients:
            return "Receta Deliciosa"
        
        main_ingredients = [ing.strip().title() for ing in ingredients[:2]]
        
        if len(main_ingredients) == 2:
            return f"{main_ingredients[0]} con {main_ingredients[1]}"
        elif main_ingredients:
            return f"Receta de {main_ingredients[0]}"
        
        return "Receta Casera"
    
    @staticmethod
    def _generate_description_from_ingredients(ingredients: List[str]) -> str:
        """Genera descripción basada en ingredientes"""
        if not ingredients:
            return "Una deliciosa receta preparada con ingredientes frescos."
        
        ingredient_list = ", ".join(ingredients[:3])
        
        templates = [
            f"Una deliciosa preparación que combina {ingredient_list} de manera exquisita.",
            f"Receta casera y nutritiva elaborada con {ingredient_list}.",
            f"Plato tradicional que realza el sabor de {ingredient_list}."
        ]
        
        # Seleccionar template basándose en el primer ingrediente
        index = len(ingredients[0]) % len(templates)
        return templates[index]
    
    @staticmethod
    def _extract_explicit_dietary_tags(text: str) -> List[str]:
        """Extrae tags dietéticas explícitas del texto"""
        tags = []
        
        # Patrones de búsqueda para tags explícitas
        tag_patterns = {
            'vegetariano': r'vegetarian[oa]?',
            'vegano': r'vegan[oa]?',
            'sin_gluten': r'sin\s*gluten|gluten\s*free',
            'sin_lactosa': r'sin\s*lactosa|lactose\s*free',
            'keto': r'keto|cetogénic[oa]',
            'bajo_en_grasa': r'bajo\s*en\s*grasa|low\s*fat|light',
            'saludable': r'saludable|healthy|nutritiv[oa]',
            'casero': r'casero|homemade'
        }
        
        for tag, pattern in tag_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                tags.append(tag)
        
        return tags
    
    @staticmethod
    def _infer_dietary_tags_from_ingredients(ingredients_text: str) -> List[str]:
        """Infiere tags dietéticas basándose en ingredientes"""
        tags = []
        
        # Definir categorías de ingredientes
        meat_keywords = ['pollo', 'carne', 'pescado', 'jamón', 'cerdo', 'res', 'pavo']
        dairy_keywords = ['queso', 'leche', 'crema', 'mantequilla', 'yogur']
        gluten_keywords = ['harina', 'pan', 'pasta', 'trigo', 'avena']
        healthy_keywords = ['verduras', 'frutas', 'ensalada', 'quinoa', 'avena']
        
        # Detectar presencia de categorías
        has_meat = any(meat in ingredients_text for meat in meat_keywords)
        has_dairy = any(dairy in ingredients_text for dairy in dairy_keywords)
        has_gluten = any(gluten in ingredients_text for gluten in gluten_keywords)
        has_healthy = any(healthy in ingredients_text for healthy in healthy_keywords)
        
        # Clasificar según ingredientes
        if not has_meat:
            if not has_dairy:
                tags.append('vegano')
            else:
                tags.append('vegetariano')
        
        if not has_gluten:
            tags.append('sin_gluten')
        
        if has_healthy:
            tags.append('saludable')
        
        # Tag por defecto
        tags.append('casero')
        
        return tags
    
    @staticmethod
    def _infer_difficulty(text: str, steps_count: int) -> str:
        """Infiere dificultad basándose en características del texto"""
        text_lower = text.lower()
        
        # Palabras que indican complejidad
        complex_keywords = [
            'hornear', 'gratinar', 'flamear', 'reducir', 'emulsionar',
            'templar', 'montar', 'glasear', 'confitar'
        ]
        
        easy_keywords = [
            'mezclar', 'combinar', 'servir', 'cortar', 'rebanar',
            'calentar', 'hervir', 'fácil', 'rápido', 'simple'
        ]
        
        complex_count = sum(1 for word in complex_keywords if word in text_lower)
        easy_count = sum(1 for word in easy_keywords if word in text_lower)
        
        # Decisión basada en múltiples factores
        if steps_count <= 3 and easy_count > complex_count:
            return 'muy_fácil'
        elif steps_count <= 5 and easy_count >= complex_count:
            return 'fácil'
        elif steps_count > 8 or complex_count > easy_count + 2:
            return 'difícil'
        else:
            return 'medio'


# Funciones de compatibilidad para mantener la API existente
def extract_recipe_name(text: str, ingredients: List[str] = None) -> Optional[str]:
    """Función wrapper para compatibilidad"""
    return TextProcessor.extract_recipe_name(text, ingredients)

def extract_description(text: str, ingredients: List[str]) -> str:
    """Función wrapper para compatibilidad"""
    return TextProcessor.extract_description(text, ingredients)

def extract_servings(text: str) -> int:
    """Función wrapper para compatibilidad"""
    return TextProcessor.extract_servings(text)

def extract_dietary_info(text: str, ingredients: List[str]) -> List[str]:
    """Función wrapper para compatibilidad"""
    return TextProcessor.extract_dietary_info(text, ingredients)