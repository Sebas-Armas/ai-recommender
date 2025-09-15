"""
Modelos Pydantic para la API de Experiencias TUI
Basado estrictamente en DataModel.md v2.0
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId class for Pydantic v2 compatibility"""
    
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        
        def validate_object_id(v: Any, handler=None) -> ObjectId:
            if isinstance(v, ObjectId):
                return v
            if isinstance(v, str):
                if not ObjectId.is_valid(v):
                    raise ValueError("Invalid ObjectId")
                return ObjectId(v) 
            raise ValueError("Invalid ObjectId")
        
        return core_schema.no_info_plain_validator_function(
            validate_object_id,
            serialization=core_schema.to_string_ser_schema()
        )


class Experience(BaseModel):
    """
    Modelo principal de experiencia turística según DataModel.md
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    experience_id: str = Field(..., description="Identificador único de la experiencia")
    name: str = Field(..., description="Nombre comercial completo de la experiencia")
    city: str = Field(..., description="Ciudad principal donde se realiza la experiencia")
    description: str = Field(..., description="Descripción detallada de la experiencia")
    price: float = Field(..., description="Precio base por persona en Euros")
    tags: List[str] = Field(..., description="Lista de etiquetas normalizadas en minúsculas")
    duration_hours: Optional[int] = Field(None, description="Duración aproximada en horas")
    sentiment_score: float = Field(..., description="Puntuación de sentimiento promedio (1.0-5.0)")
    sentiment_summary: str = Field(..., description="Resumen de 2-3 frases generado por IA")
    demand_forecast: Dict[str, str] = Field(..., description="Mapeo de fechas a nivel de demanda")
    similar_experiences: List[str] = Field(..., description="Lista de experience_id similares")
    last_updated: datetime = Field(..., description="Timestamp de última actualización")

    model_config = {
        "validate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "experience_id": "exp12345",
                "name": "Tour del Prado y el Madrid de los Austrias",
                "city": "Madrid",
                "description": "Descubre las obras maestras del Museo del Prado de la mano de un guía experto...",
                "price": 25.50,
                "tags": ["cultura", "arte", "historia", "museo", "caminata"],
                "duration_hours": 3,
                "sentiment_score": 4.82,
                "sentiment_summary": "Los usuarios elogian el profundo conocimiento de los guías...",
                "demand_forecast": {
                    "2025-10-15": "media",
                    "2025-10-16": "media-baja"
                },
                "similar_experiences": ["exp45612", "exp78901"],
                "last_updated": "2025-07-23T02:00:00Z"
            }
        }
    }


class ExperienceSearchParams(BaseModel):
    """
    Parámetros de búsqueda para experiencias
    """
    city: Optional[str] = None
    tags: Optional[List[str]] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    min_sentiment_score: Optional[float] = None
    limit: int = Field(default=10, ge=1, le=100)


class Conversation(BaseModel):
    """
    Modelo para persistencia de conversaciones de bot en MongoDB
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: str = Field(..., description="ID único del usuario")
    history: List[Dict[str, str]] = Field(..., description="Historial de mensajes")
    last_updated: datetime = Field(..., description="Timestamp de última actualización")

    model_config = {
        "validate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "user_id": "12345",
                "history": [
                    {"role": "user", "content": "Busco experiencias en Madrid"},
                    {"role": "assistant", "content": "Te puedo ayudar con eso..."}
                ],
                "last_updated": "2025-07-23T02:00:00Z"
            }
        }
    }


class AspectSentiment(BaseModel):
    """
    Sentimiento para un aspecto específico (ABSA)
    """
    sentiment: float = Field(..., description="Sentiment score (-1 to 1)")
    confidence: float = Field(..., description="Confidence score (0 to 1)")
    mentions_count: int = Field(..., description="Number of mentions")


class ReviewSentiment(BaseModel):
    """
    Análisis completo de sentimiento para una review
    """
    overall: float = Field(..., description="Overall sentiment (-1 to 1)")
    confidence: float = Field(..., description="Analysis confidence (0 to 1)")
    processing_time: float = Field(..., description="Processing time in seconds")


class Review(BaseModel):
    """
    Review individual de Google Maps
    """
    originalText: str = Field(..., description="Original review text")
    cleanText: Optional[str] = Field(None, description="Preprocessed clean text")
    lang: str = Field(..., description="Language code (es, en, fr, etc)")
    rating: int = Field(..., ge=1, le=5, description="Review rating (1-5)")
    publish_time: Optional[str] = Field(None, description="Publication timestamp")
    processed: bool = Field(default=False, description="Whether processed by ML")
    sentiment: Optional[ReviewSentiment] = Field(None, description="Sentiment analysis results")
    aspects: Optional[Dict[str, AspectSentiment]] = Field(None, description="ABSA results")


class GooglePlace(BaseModel):
    """
    Lugar de Google Maps con análisis ABSA integrado
    """
    id: str = Field(..., alias="_id", description="Google Place ID")
    name: str = Field(..., description="Place name from Google Maps")
    address: Optional[str] = Field(None, description="Full address")
    category_key: str = Field(..., description="Primary category classification")
    primaryType: Optional[str] = Field(None, description="Primary type from Google Maps")
    all_types: Optional[List[str]] = Field(None, description="All types from Google Maps")
    province_id: str = Field(..., description="ISO province code (ES-XX)")
    country_id: str = Field(default="ES", description="Country code")
    rating: float = Field(..., ge=1.0, le=5.0, description="Google Maps rating")
    review_count: int = Field(..., ge=0, description="Number of reviews")
    phone: Optional[str] = Field(None, description="Phone number")
    gmap_uri: Optional[str] = Field(None, description="Google Maps URI")
    place_uri: Optional[str] = Field(None, description="Google Places URI")
    place_summary: Optional[str] = Field(None, description="Place description")
    place_type: Optional[str] = Field(None, description="General place type")
    price_level: Optional[int] = Field(None, ge=1, le=4, description="Price level (1-4)")
    open_hours: Optional[List[str]] = Field(None, description="Operating hours")
    reviews: Optional[List[Review]] = Field(None, description="Google Maps reviews")
    ml_processed: bool = Field(default=False, description="ML processing status")
    overall_sentiment: Optional[Dict[str, float]] = Field(None, description="Aggregated ABSA sentiment")
    recommendation_features: Optional[List[float]] = Field(None, description="ML feature vector")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    model_config = {
        "validate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "ChIJN1t_tDeuEmsRUsoyG83frY4",
                "name": "Restaurante Casa Pepe",
                "address": "Calle Gran Vía 23, Madrid, España",
                "category_key": "restaurant",
                "primaryType": "spanish_restaurant", 
                "province_id": "ES-M",
                "rating": 4.2,
                "review_count": 847,
                "reviews": [
                    {
                        "originalText": "La paella estaba increíble pero el servicio lento",
                        "lang": "es",
                        "rating": 4,
                        "processed": True,
                        "sentiment": {
                            "overall": 0.3,
                            "confidence": 0.85
                        },
                        "aspects": {
                            "food": {"sentiment": 0.9, "confidence": 0.95, "mentions_count": 1},
                            "service": {"sentiment": -0.4, "confidence": 0.88, "mentions_count": 1}
                        }
                    }
                ],
                "overall_sentiment": {
                    "food": 0.7,
                    "service": 0.1,
                    "ambiance": 0.4,
                    "price": 0.0,
                    "location": 0.3
                },
                "ml_processed": True
            }
        }
    }


class GooglePlaceSearchParams(BaseModel):
    """
    Parámetros de búsqueda para Google Places
    """
    province_id: Optional[str] = Field(None, description="Filter by province (ES-XX)")
    category_key: Optional[str] = Field(None, description="Filter by category")
    min_rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    min_review_count: Optional[int] = Field(None, ge=0)
    has_reviews: Optional[bool] = Field(None, description="Only places with reviews")
    ml_processed: Optional[bool] = Field(None, description="Filter by ML processing status")
    search_text: Optional[str] = Field(None, description="Text search in name/address")
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    # ABSA sentiment filters
    min_food_sentiment: Optional[float] = Field(None, ge=-1.0, le=1.0)
    min_service_sentiment: Optional[float] = Field(None, ge=-1.0, le=1.0)
    min_ambiance_sentiment: Optional[float] = Field(None, ge=-1.0, le=1.0)


class ABSAAnalysisRequest(BaseModel):
    """
    Request para análisis ABSA de reviews
    """
    place_id: str = Field(..., description="Google Place ID")
    force_reprocess: bool = Field(default=False, description="Force reprocessing of reviews")


class ABSAAnalysisResponse(BaseModel):
    """
    Response con resultados de análisis ABSA
    """
    place_id: str
    processed_reviews: int
    overall_sentiment: Dict[str, float]
    processing_time: float
    confidence: float


class RecommendationRequest(BaseModel):
    """
    Request para recomendaciones basadas en datos reales
    """
    user_preferences: Dict[str, Any] = Field(..., description="User preferences")
    province_id: Optional[str] = Field(None, description="Preferred province")
    categories: Optional[List[str]] = Field(None, description="Preferred categories")
    sentiment_weights: Optional[Dict[str, float]] = Field(None, description="ABSA weights")
    limit: int = Field(default=5, ge=1, le=20)


class RecommendationResponse(BaseModel):
    """
    Response con recomendaciones personalizadas
    """
    recommendations: List[GooglePlace]
    confidence: float
    explanation: str
    processing_time: float


class ErrorResponse(BaseModel):
    """
    Modelo de respuesta de error
    """
    detail: str
    error_code: Optional[str] = None