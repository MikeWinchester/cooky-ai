# app/services/hf_api_service.py
import os
import logging
from openai import OpenAI
from app.core.config import settings
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

class HuggingFaceAPI:
    def __init__(self):
        self.client = OpenAI(
            base_url=settings.hf_api_url,
            api_key=settings.hf_api_token,
        )
        self.model = settings.hf_model
    
    def generate_text(self, prompt: str, parameters: Optional[Dict] = None) -> Dict:
        """
        Genera texto usando la nueva API de Hugging Face compatible con OpenAI
        
        Args:
            prompt: Texto de entrada para el modelo
            parameters: Parámetros adicionales para la generación
            
        Returns:
            Dict con la respuesta del modelo
        """
        try:
            # Parámetros por defecto
            default_params = {
                "max_tokens": parameters.get("max_new_tokens", 500) if parameters else 500,
                "temperature": parameters.get("temperature", 0.7) if parameters else 0.7,
            }
            
            # Crear completion
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un chef experto especializado en crear recetas deliciosas y fáciles de seguir."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                **default_params
            )
            
            # Extraer el contenido de la respuesta
            generated_text = completion.choices[0].message.content
            
            logger.info(f"✅ Generación exitosa con {self.model}")
            
            # Formato compatible con el código existente
            return {
                "generated_text": generated_text,
                "model_used": self.model,
                "usage": {
                    "prompt_tokens": completion.usage.prompt_tokens if completion.usage else 0,
                    "completion_tokens": completion.usage.completion_tokens if completion.usage else 0,
                    "total_tokens": completion.usage.total_tokens if completion.usage else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Error en la generación: {str(e)}")
            raise RuntimeError(f"Error al generar texto: {str(e)}")
    
    def generate_recipe(self, ingredients: List[str], prompt: str = None) -> Dict:
        """
        Método específico para generar recetas
        """
        # Construir el prompt específico para recetas
        ingredients_text = ", ".join(ingredients)
        
        recipe_prompt = f"""Crea una receta completa usando estos ingredientes: {ingredients_text}

Requisitos:
- Nombre atractivo para la receta
- Lista de ingredientes con cantidades exactas
- Pasos detallados y fáciles de seguir
- Tiempo de preparación y cocción
- Número de porciones

{f'Requisitos adicionales: {prompt}' if prompt else ''}

Formato la respuesta de manera clara y estructurada."""
        
        return self.generate_text(recipe_prompt)

# Mantener compatibilidad con el código existente
hf_api = HuggingFaceAPI()