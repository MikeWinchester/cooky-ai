"""
Excepciones personalizadas para el proyecto Cooky
"""


class CookyBaseException(Exception):
    """Excepción base para el proyecto Cooky"""
    
    def __init__(self, message: str, details: str = None):
        self.message = message
        self.details = details
        super().__init__(self.message)


class RecipeGenerationError(CookyBaseException):
    """Error durante la generación de recetas"""
    pass


class APIError(CookyBaseException):
    """Error en las APIs externas (Hugging Face, etc.)"""
    pass


class ValidationError(CookyBaseException):
    """Error de validación de datos de entrada"""
    pass


class ConfigurationError(CookyBaseException):
    """Error en la configuración del sistema"""
    pass


class IngredientProcessingError(CookyBaseException):
    """Error en el procesamiento de ingredientes"""
    pass