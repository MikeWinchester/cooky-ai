from pydantic_settings import BaseSettings
from pydantic import Field, validator
from pathlib import Path
from typing import Optional, Dict, Any
import os
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Configuración centralizada de la aplicación"""
    
    # API Configuration
    api_key: str = Field(..., env="API_KEY", description="Clave secreta para la API")
    host: str = Field(default="0.0.0.0", env="HOST", description="Host del servidor")
    port: int = Field(default=8000, env="PORT", description="Puerto del servidor")
    workers: int = Field(default=1, env="WORKERS", description="Número de workers")
    
    # Hugging Face Configuration
    hf_token: str = Field(..., env="HF_TOKEN", description="Token de Hugging Face")
    hf_model: str = Field(..., env="HF_MODEL", description="Modelo de HF a usar")
    hf_api_url: str = Field(..., env="HF_API_URL", description="URL de la API de HF")
    hf_timeout: int = Field(default=30, env="HF_TIMEOUT", description="Timeout para HF")
    hf_max_retries: int = Field(default=3, env="HF_MAX_RETRIES", description="Reintentos máximos")
    
    # Storage Configuration
    hf_home: str = Field(
        default_factory=lambda: str(Path.home() / ".cache" / "huggingface"),
        env="HF_HOME",
        description="Directorio cache de HF"
    )
    model_cache_dir: str = Field(
        default_factory=lambda: str(Path.home() / ".cache" / "models"),
        env="MODEL_CACHE_DIR",
        description="Directorio cache de modelos"
    )
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL", description="Nivel de logging")
    log_file: Optional[str] = Field(default=None, env="LOG_FILE", description="Archivo de log")
    
    # Business Logic Configuration
    max_ingredients: int = Field(default=10, env="MAX_INGREDIENTS", description="Máximo ingredientes")
    max_prompt_length: int = Field(default=500, env="MAX_PROMPT_LENGTH", description="Máximo prompt")
    
    # Generation Parameters
    generation_params: Dict[str, Any] = Field(
        default={
            "max_tokens": 500,
            "temperature": 0.7,
            "top_p": 0.9,
        },
        description="Parámetros de generación por defecto"
    )
    
    @validator('hf_token')
    def validate_hf_token(cls, v):
        if not v.startswith('hf_'):
            raise ValueError('HF Token debe empezar con "hf_"')
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level debe ser uno de: {valid_levels}')
        return v.upper()
    
    @validator('max_ingredients')
    def validate_max_ingredients(cls, v):
        if v < 2 or v > 20:
            raise ValueError('max_ingredients debe estar entre 2 y 20')
        return v
    
    @property
    def is_hf_api_configured(self) -> bool:
        """Verifica si la API de HF está correctamente configurada"""
        return bool(self.hf_token and self.hf_token.startswith('hf_'))
    
    def get_model_config(self) -> Dict[str, Any]:
        """Retorna configuración del modelo"""
        return {
            "model": self.hf_model,
            "api_url": self.hf_api_url,
            "timeout": self.hf_timeout,
            "max_retries": self.hf_max_retries,
            "generation_params": self.generation_params.copy()
        }
    
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = False
        extra = "ignore"
        protected_namespaces = ()


def setup_environment(settings: Settings) -> None:
    """Configura el entorno basado en settings"""
    # Crear directorios necesarios
    Path(settings.model_cache_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.hf_home).mkdir(parents=True, exist_ok=True)
    
    # Configurar variables de entorno
    os.environ['HF_HOME'] = settings.hf_home


def setup_logging(settings: Settings) -> None:
    """Configura el sistema de logging"""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Handler de consola
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)
    
    # Handler de archivo si está configurado
    if settings.log_file:
        file_handler = logging.FileHandler(settings.log_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)


def validate_configuration(settings: Settings) -> bool:
    """Valida la configuración del sistema"""
    issues = []
    
    if not settings.is_hf_api_configured:
        issues.append("Token de Hugging Face no configurado")
    
    if not Path(settings.model_cache_dir).exists():
        issues.append(f"Directorio de cache no existe: {settings.model_cache_dir}")
    
    if issues:
        logger.warning("Problemas de configuración encontrados:")
        for issue in issues:
            logger.warning(f"   - {issue}")
        return False
    
    logger.info("✅ Configuración verificada correctamente")
    return True


# Inicialización
try:
    settings = Settings()
    setup_environment(settings)
    setup_logging(settings)
    
    logger.info("Configuración cargada exitosamente")
    logger.info(f"Servidor: {settings.host}:{settings.port}")
    logger.info(f"Modelo HF: {settings.hf_model}")
    
    # Validar configuración
    validate_configuration(settings)
    
except Exception as e:
    logger.error(f"Error cargando configuración: {str(e)}")
    logger.error("Verifica tu archivo .env y las variables de entorno")
    raise