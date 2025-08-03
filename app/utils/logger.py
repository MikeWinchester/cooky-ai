import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from app.core.config import settings

def configure_logging():
    """Configura el sistema de logging para la aplicación"""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Configurar el nivel básico
    logging.basicConfig(
        level=settings.log_level,
        format=log_format,
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    
    # Configurar archivo de log si está especificado
    if settings.log_file:
        log_path = Path(settings.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=1024 * 1024 * 5,  # 5MB
            backupCount=3
        )
        file_handler.setFormatter(logging.Formatter(log_format))
        logging.getLogger().addHandler(file_handler)
    
    # Reducir verbosidad de librerías específicas
    logging.getLogger("transformers").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)