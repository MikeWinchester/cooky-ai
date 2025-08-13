from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.api.endpoints import router as api_router
from app.core.config import settings
from app.core.exceptions import (
    CookyBaseException, 
    RecipeGenerationError, 
    APIError, 
    ValidationError,
    ConfigurationError
)
from app.schemas.health import HealthCheck
import logging
import time

logger = logging.getLogger(__name__)

# Crear aplicación FastAPI
app = FastAPI(
    title="Cooky AI Service",
    description="Microservicio de generación de recetas con IA",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuración CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios exactos
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Middleware de logging para requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware para logging de requests"""
    start_time = time.time()
    
    # Log del request entrante
    logger.info(
        f"Request iniciado: {request.method} {request.url.path}",
        extra={
            "method": request.method,
            "path": request.url.path,
            "client_ip": request.client.host
        }
    )
    
    # Procesar request
    response = await call_next(request)
    
    # Log del response
    process_time = time.time() - start_time
    logger.info(
        f"Request completado: {response.status_code} en {process_time:.3f}s",
        extra={
            "status_code": response.status_code,
            "process_time": process_time
        }
    )
    
    # Añadir header de tiempo de procesamiento
    response.headers["X-Process-Time"] = str(process_time)
    
    return response

# Exception handlers personalizados
@app.exception_handler(RecipeGenerationError)
async def recipe_generation_exception_handler(request: Request, exc: RecipeGenerationError):
    """Handler para errores de generación de recetas"""
    logger.error(f"RecipeGenerationError: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": str(exc),
            "type": "recipe_generation_error",
            "suggestion": "Intente con ingredientes diferentes o simplifique el prompt"
        }
    )

@app.exception_handler(APIError)
async def api_error_exception_handler(request: Request, exc: APIError):
    """Handler para errores de APIs externas"""
    logger.error(f"APIError: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": "Servicio temporalmente no disponible",
            "type": "api_error",
            "suggestion": "Intente nuevamente en unos minutos"
        }
    )

@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    """Handler para errores de validación"""
    logger.warning(f"ValidationError: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": str(exc),
            "type": "validation_error"
        }
    )

@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handler para errores de validación de Pydantic"""
    logger.warning(f"Pydantic ValidationError: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Datos de entrada inválidos",
            "type": "request_validation_error",
            "errors": exc.errors()
        }
    )

@app.exception_handler(CookyBaseException)
async def cooky_exception_handler(request: Request, exc: CookyBaseException):
    """Handler genérico para excepciones de Cooky"""
    logger.error(f"CookyBaseException: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": str(exc),
            "type": "cooky_error"
        }
    )

# Event handlers
@app.on_event("startup")
async def startup_event():
    """Inicialización de la aplicación"""
    logger.info("🚀 Iniciando Cooky AI Service")
    
    try:
        # Verificar configuración
        from app.core.config import validate_configuration
        if not validate_configuration(settings):
            raise ConfigurationError("Configuración inválida")
        
        # Test de conexión con HF API
        from app.services.hf_api_service import get_hf_api
        hf_api = get_hf_api()
        if not hf_api.test_connection():
            logger.warning("Advertencia: No se pudo conectar con Hugging Face API")
        
        logger.info("✅ Cooky AI Service iniciado correctamente")
        
    except Exception as e:
        logger.error(f"❌ Error durante el startup: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Limpieza al cerrar la aplicación"""
    logger.info("🔄 Cerrando Cooky AI Service")
    logger.info("✅ Cooky AI Service cerrado correctamente")

# Incluir rutas
app.include_router(api_router, prefix="/api/v1", tags=["recipes"])

# Rutas básicas
@app.get("/", tags=["health"])
async def root():
    """Endpoint raíz de la aplicación"""
    return {
        "message": "Cooky AI Service is running",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthCheck, tags=["health"])
async def health_check():
    """Endpoint de health check"""
    try:
        # Verificar estado del modelo
        from app.services.hf_api_service import get_hf_api
        hf_api = get_hf_api()
        model_status = "OK" if hf_api.test_connection() else "ERROR"
        
        return HealthCheck(
            status="OK",
            model_status=model_status,
            db_status="N/A",
            version="1.0.0"
        )
    except Exception as e:
        logger.error(f"Error en health check: {str(e)}")
        return HealthCheck(
            status="ERROR",
            model_status="ERROR",
            db_status="N/A",
            version="1.0.0"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        log_level=settings.log_level.lower(),
        reload=False  # En producción siempre False
    )