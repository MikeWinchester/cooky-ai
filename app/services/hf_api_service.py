import logging
from openai import OpenAI
from typing import Optional, Dict, Any
from app.core.config import settings
from app.core.exceptions import APIError
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class HuggingFaceAPI:
    """Cliente para la API de Hugging Face compatible con OpenAI"""
    
    def __init__(self):
        """Inicializa el cliente de HF API"""
        if not settings.is_hf_api_configured:
            raise APIError("Hugging Face API no está configurada correctamente")
            
        self.client = OpenAI(
            base_url=settings.hf_api_url,
            api_key=settings.hf_token,
            timeout=settings.hf_timeout
        )
        self.model = settings.hf_model
        
        logger.info(f"HuggingFaceAPI inicializada con modelo: {self.model}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def generate_text(self, prompt: str, parameters: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Genera texto usando la API de Hugging Face con reintentos automáticos
        
        Args:
            prompt: Prompt para la generación
            parameters: Parámetros de generación opcionales
            
        Returns:
            Dict con el texto generado y metadata
            
        Raises:
            APIError: Si falla la comunicación con la API
        """
        try:
            # Parámetros por defecto mejorados
            default_params = {
                "max_tokens": 500,
                "temperature": 0.7,
                "top_p": 0.9,
                "frequency_penalty": 0.1,
                "presence_penalty": 0.1
            }
            
            # Combinar con parámetros personalizados
            if parameters:
                # Mapear parámetros específicos de HF a OpenAI
                if "max_new_tokens" in parameters:
                    parameters["max_tokens"] = parameters.pop("max_new_tokens")
                if "do_sample" in parameters:
                    parameters.pop("do_sample")  # No compatible con OpenAI API
                if "repetition_penalty" in parameters:
                    # Convertir a frequency_penalty
                    parameters["frequency_penalty"] = parameters.pop("repetition_penalty") - 1.0
                
                default_params.update(parameters)
            
            logger.debug(f"Generando texto con parámetros: {default_params}")
            
            # Llamada a la API de forma asíncrona
            loop = asyncio.get_event_loop()
            completion = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system", 
                            "content": "Eres un chef experto especializado en crear recetas deliciosas y detalladas."
                        },
                        {"role": "user", "content": prompt}
                    ],
                    **default_params
                )
            )
            
            # Validar respuesta
            if not completion or not completion.choices:
                raise APIError("Respuesta vacía de la API de Hugging Face")
            
            generated_text = completion.choices[0].message.content
            if not generated_text or len(generated_text.strip()) < 50:
                raise APIError("Texto generado demasiado corto o vacío")
            
            # Construir respuesta estructurada
            response = {
                "generated_text": generated_text,
                "model_used": self.model,
                "usage": {
                    "prompt_tokens": getattr(completion.usage, 'prompt_tokens', 0),
                    "completion_tokens": getattr(completion.usage, 'completion_tokens', 0),
                    "total_tokens": getattr(completion.usage, 'total_tokens', 0)
                },
                "finish_reason": completion.choices[0].finish_reason
            }
            
            logger.info(
                "Generación exitosa",
                extra={
                    "model": self.model,
                    "tokens_used": response["usage"]["total_tokens"],
                    "text_length": len(generated_text)
                }
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error en HuggingFace API: {str(e)}")
            raise APIError(f"Error al generar texto: {str(e)}")
    
    def test_connection(self) -> bool:
        """
        Prueba la conexión con la API de Hugging Face
        
        Returns:
            bool: True si la conexión es exitosa
        """
        try:
            test_response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Test"}],
                max_tokens=10
            )
            return bool(test_response and test_response.choices)
        except Exception as e:
            logger.error(f"Test de conexión falló: {str(e)}")
            return False


# Instancia singleton con inicialización lazy
_hf_api_instance = None

def get_hf_api() -> HuggingFaceAPI:
    """Factory function para obtener instancia de HuggingFaceAPI"""
    global _hf_api_instance
    
    if _hf_api_instance is None:
        _hf_api_instance = HuggingFaceAPI()
    
    return _hf_api_instance


# Para compatibilidad con código existente
hf_api = get_hf_api()