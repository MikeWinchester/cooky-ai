from fastapi import Header, HTTPException, Depends, status
from fastapi.security import APIKeyHeader
from app.core.config import settings
from app.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)

# Configuración del header de API Key
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Depends(api_key_header)) -> str:
    """
    Verifica la validez de la API Key proporcionada
    
    Args:
        api_key: API Key desde el header X-API-Key
        
    Returns:
        str: API Key validada
        
    Raises:
        HTTPException: Si la API Key es inválida o no se proporciona
    """
    if not api_key:
        logger.warning("Intento de acceso sin API Key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key required",
            headers={"WWW-Authenticate": "APIKey"},
        )
    
    if api_key != settings.api_key:
        logger.warning(f"Intento de acceso con API Key inválida: {api_key[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key",
            headers={"WWW-Authenticate": "APIKey"},
        )
    
    logger.debug("API Key validada correctamente")
    return api_key


async def get_settings():
    """Dependency para obtener settings en endpoints"""
    return settings


async def validate_request_size(content_length: int = Header(default=0, alias="content-length")):
    """
    Valida el tamaño de la petición
    
    Args:
        content_length: Tamaño del contenido en bytes
        
    Raises:
        HTTPException: Si el contenido es demasiado grande
    """
    max_size = 1024 * 1024  # 1MB
    if content_length > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Request too large. Maximum size: {max_size} bytes"
        )


# Dependency para autenticación completa
async def verify_authenticated_request(
    api_key: str = Depends(verify_api_key),
    _: None = Depends(validate_request_size)
) -> str:
    """Dependency combinada para autenticación y validación completa"""
    return api_key