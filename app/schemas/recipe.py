from typing import List, Optional
from pydantic import BaseModel, Field, validator, ConfigDict
from enum import Enum


class DietaryRestriction(str, Enum):
    """Restricciones dietéticas disponibles"""
    VEGETARIAN = "vegetariano"
    VEGAN = "vegano" 
    GLUTEN_FREE = "sin_gluten"
    LACTOSE_FREE = "sin_lactosa"
    KETO = "keto"
    LOW_FAT = "bajo_en_grasa"


class CookingMethod(str, Enum):
    """Métodos de cocción disponibles"""
    FRIED = "frito"
    BAKED = "horneado"
    GRILLED = "a_la_plancha"
    BOILED = "hervido"
    STEAMED = "al_vapor"
    RAW = "crudo"


class RecipeRequest(BaseModel):
    """Esquema para solicitud de generación de receta"""
    
    ingredients: List[str] = Field(
        ..., 
        min_items=2, 
        max_items=10,
        description="Lista de ingredientes disponibles",
        example=["pan", "jamón", "queso", "tomate"]
    )
    dietary_restrictions: List[DietaryRestriction] = Field(
        default=[],
        description="Restricciones dietéticas a considerar"
    )
    banned_ingredients: List[str] = Field(
        default=[],
        description="Ingredientes que no se deben usar",
        example=["cebolla", "ajo"]
    )
    prompt: Optional[str] = Field(
        default=None, 
        max_length=500,
        description="Instrucciones adicionales para la receta",
        example="quiero algo rápido y fácil"
    )
    servings: Optional[int] = Field(
        default=2,
        ge=1,
        le=20,
        description="Número de porciones deseadas"
    )
    
    @validator('ingredients')
    def validate_ingredients(cls, v):
        """Valida y normaliza ingredientes"""
        if not v:
            raise ValueError("Debe proporcionar al menos 2 ingredientes")
        
        normalized = []
        for ingredient in v:
            cleaned = ingredient.strip().lower()
            if cleaned and len(cleaned) >= 2:
                normalized.append(cleaned)
        
        if len(normalized) < 2:
            raise ValueError("Debe proporcionar al menos 2 ingredientes válidos")
        
        return normalized
    
    @validator('banned_ingredients')
    def validate_banned_ingredients(cls, v):
        """Valida y normaliza ingredientes prohibidos"""
        return [ingredient.strip().lower() for ingredient in v if ingredient.strip()]
    
    @validator('prompt')
    def validate_prompt(cls, v):
        """Valida el prompt personalizado"""
        if v and len(v.strip()) < 3:
            raise ValueError("El prompt debe tener al menos 3 caracteres")
        return v.strip() if v else None


class RecipeIngredient(BaseModel):
    """Ingrediente de una receta con cantidad y unidad"""
    
    name: str = Field(..., min_length=1, max_length=100)
    quantity: float = Field(..., gt=0, description="Cantidad del ingrediente")
    unit: str = Field(..., min_length=1, description="Unidad de medida")
    is_optional: bool = Field(default=False, description="Si el ingrediente es opcional")
    
    @validator('name')
    def validate_name(cls, v):
        """Valida el nombre del ingrediente"""
        return v.strip().title()
    
    @validator('unit')
    def validate_unit(cls, v):
        """Valida y normaliza la unidad"""
        return v.strip().lower()


class RecipeStep(BaseModel):
    """Paso de preparación de una receta"""
    
    step: str = Field(..., min_length=5, max_length=500, description="Descripción del paso")
    time: Optional[int] = Field(
        default=None, 
        ge=0, 
        le=240, 
        description="Tiempo estimado en minutos"
    )
    order: Optional[int] = Field(default=None, description="Orden del paso")
    
    @validator('step')
    def validate_step(cls, v):
        """Valida la descripción del paso"""
        return v.strip().capitalize()


class RecipeResponse(BaseModel):
    """Respuesta completa de una receta generada"""
    model_config = ConfigDict(protected_namespaces=())

    
    name: str = Field(..., min_length=1, max_length=100, description="Nombre de la receta")
    description: str = Field(..., min_length=10, description="Descripción de la receta")
    ingredients: List[RecipeIngredient] = Field(
        ..., 
        min_items=1,
        description="Lista de ingredientes con cantidades"
    )
    steps: List[RecipeStep] = Field(
        ..., 
        min_items=1,
        description="Pasos de preparación"
    )
    cooking_time: int = Field(
        ..., 
        ge=1, 
        le=480, 
        description="Tiempo total de cocción en minutos"
    )
    servings: int = Field(
        default=2, 
        ge=1, 
        le=20, 
        description="Número de porciones"
    )
    dietary_info: List[str] = Field(
        default=[], 
        description="Información dietética y etiquetas"
    )
    model_version: str = Field(
        default="cooky-v1", 
        description="Versión del modelo usado"
    )
    difficulty: Optional[str] = Field(
        default="medio",
        description="Nivel de dificultad de la receta"
    )
    
    @validator('name')
    def validate_name(cls, v):
        """Valida el nombre de la receta"""
        return v.strip().title()
    
    @validator('steps')
    def validate_steps_order(cls, v):
        """Valida y ordena los pasos"""
        for i, step in enumerate(v, 1):
            if step.order is None:
                step.order = i
        return sorted(v, key=lambda x: x.order)
    
    @validator('dietary_info')
    def validate_dietary_info(cls, v):
        """Valida información dietética"""
        valid_tags = [
            'vegetariano', 'vegano', 'sin_gluten', 'sin_lactosa', 
            'keto', 'bajo_en_grasa', 'alto_en_proteina', 'saludable'
        ]
        return [tag for tag in v if tag.lower() in valid_tags]


class RecipeListResponse(BaseModel):
    """Respuesta para múltiples recetas"""
    
    recipes: List[RecipeResponse] = Field(..., description="Lista de recetas generadas")
    total: int = Field(..., description="Número total de recetas")
    generation_time: Optional[float] = Field(
        default=None, 
        description="Tiempo de generación en segundos"
    )