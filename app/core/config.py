from pydantic import BaseSettings, Field
from pathlib import Path
from typing import Optional
import os
import logging

logger = logging.getLogger(__name__)

class Settings(BaseSettings):
    # 1. Configuración de Seguridad y Autenticación
    api_key: str = Field(
        env="API_KEY",
        description="Clave secreta para la API del servicio"
    )
    
    # 2. Configuración de Hugging Face (Nueva API OpenAI-compatible)
    hf_api_token: str = Field(
        env="HF_TOKEN",
        description="Token de acceso para Hugging Face Hub"
    )
    
    hf_model: str = Field(
        env="HF_MODEL",
        description="Modelo de Hugging Face a usar"
    )
    
    hf_api_url: str = Field(
        env="HF_API_URL",
        description="URL base para la API de Hugging Face (compatible con OpenAI)"
    )
    
    hf_timeout: int = Field(
        env="HF_TIMEOUT",
        description="Timeout para requests a Hugging Face"
    )
    
    hf_max_retries: int = Field(
        env="HF_MAX_RETRIES",
        description="Máximo número de reintentos para Hugging Face"
    )
    
    hf_home: str = Field(
        env="HF_HOME",
        description="Directorio para la cache de Hugging Face"
    )
    
    model_name: str = Field(
        env="MODEL_NAME",
        description="Nombre o path del modelo local a usar (si no se usa HF API)"
    )
    
    model_cache_dir: str = Field(
        env="MODEL_CACHE_DIR",
        description="Directorio para cache de modelos descargados"
    )
    
    enable_gpu: bool = Field(
        env="ENABLE_GPU",
        description="Habilitar uso de GPU si está disponible"
    )
    
    cuda_visible_devices: str = Field(
        env="CUDA_VISIBLE_DEVICES",
        description="Dispositivos CUDA visibles"
    )
    
    load_in_8bit: bool = Field(
        env="LOAD_IN_8BIT",
        description="Carga optimizada en 8-bit para GPU"
    )
    
    log_level: str = Field(
        env="LOG_LEVEL",
        description="Nivel de logging (DEBUG, INFO, WARNING, ERROR)"
    )
    
    log_file: Optional[str] = Field(
        env="LOG_FILE",
        description="Archivo para guardar logs (None para solo consola)"
    )
    
    host: str = Field(
        env="HOST",
        description="Host donde se ejecutará el servidor"
    )
    
    port: int = Field(
        env="PORT",
        description="Puerto para el servidor web"
    )
    
    workers: int = Field(
        env="WORKERS",
        description="Número de workers para el servidor"
    )
    
    max_ingredients: int = Field(
        env="MAX_INGREDIENTS",
        description="Máximo número de ingredientes permitidos"
    )
    
    max_prompt_length: int = Field(
        env="MAX_PROMPT_LENGTH",
        description="Longitud máxima del prompt de usuario"
    )
    
    generation_params: dict = Field(
        default={
            "max_tokens": 500,
            "temperature": 0.7,
            "top_p": 0.9,
        },
        description="Parámetros por defecto para generación de texto"
    )
    
    @property
    def device(self) -> str:
        try:
            import torch
            return "cuda" if self.enable_gpu and torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"
    
    @property
    def torch_dtype(self):
        try:
            import torch
            return torch.float16 if self.enable_gpu else torch.float32
        except ImportError:
            return None
    
    @property
    def is_hf_api_configured(self) -> bool:
        return bool(self.hf_api_token and self.hf_api_token.startswith('hf_'))
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        os.makedirs(self.model_cache_dir, exist_ok=True)
        os.makedirs(self.hf_home, exist_ok=True)
        
        os.environ['HF_HOME'] = self.hf_home
        
        if self.cuda_visible_devices:
            os.environ['CUDA_VISIBLE_DEVICES'] = self.cuda_visible_devices
        
        self._setup_logging()
        
        self._validate_config()
    
    def _setup_logging(self):
        log_level = getattr(logging, self.log_level.upper(), logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        root_logger.addHandler(console_handler)
        
        if self.log_file:
            file_handler = logging.FileHandler(self.log_file)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
    
    def _validate_config(self):
        if not self.is_hf_api_configured:
            logger.warning(
                "HF_TOKEN no está configurado o es inválido. "
                "Obtén tu token en: https://huggingface.co/settings/tokens"
            )
        else:
            logger.info(f"Hugging Face API configurada correctamente")
            logger.info(f"Modelo seleccionado: {self.hf_model}")
        
    def get_model_config(self) -> dict:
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

try:
    settings = Settings()
    logger.info(f"Configuración cargada exitosamente")
    logger.info(f"Modo: {'GPU habilitado' if settings.enable_gpu else 'CPU'}")
    logger.info(f"Servidor: {settings.host}:{settings.port}")
    
except Exception as e:
    logger.error(f"Error cargando configuración: {str(e)}")
    logger.error("Verifica tu archivo .env y las variables de entorno")
    raise

def verify_configuration():
    issues = []
    
    if not settings.is_hf_api_configured:
        issues.append("Token de Hugging Face no configurado")
    
    if not os.path.exists(settings.model_cache_dir):
        issues.append(f"Directorio de cache no existe: {settings.model_cache_dir}")
    
    if issues:
        logger.warning("Problemas de configuración encontrados:")
        for issue in issues:
            logger.warning(f"   - {issue}")
        return False
    
    logger.info("✅ Configuración verificada correctamente")
    return True