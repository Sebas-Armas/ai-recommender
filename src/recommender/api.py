"""
API REST para el Motor de Recomendaciones
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from .recommendation_engine import IntelligentTravelRecommender
from config.settings import settings

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Instancia global del recomendador
recommender = IntelligentTravelRecommender()

# Crear aplicacin FastAPI
app = FastAPI(
    title="TUI Recommendations API",
    description="API del motor de recomendaciones inteligente",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos Pydantic
class UserPreferences(BaseModel):
    """Preferencias del usuario"""
    categories: Optional[List[str]] = Field(None, description="Categoras de inters")
    destinations: Optional[List[str]] = Field(None, description="Destinos preferidos")
    keywords: Optional[List[str]] = Field(None, description="Palabras clave de inters")
    max_price: Optional[float] = Field(None, ge=0, description="Precio mximo")
    min_rating: Optional[float] = Field(None, ge=0, le=5, description="Rating mnimo")
    max_duration: Optional[float] = Field(None, ge=0, description="Duracin mxima (horas)")
    min_reviews: Optional[int] = Field(None, ge=0, description="Mnimo nmero de reviews")
    traveler_type: Optional[str] = Field(None, description="Tipo de viajero (solo, pareja, familia)")
    budget_category: Optional[str] = Field(None, description="Categora de presupuesto (budget, medium, premium)")

class RecommendationRequest(BaseModel):
    """Request para obtener recomendaciones"""
    preferences: UserPreferences
    experience_id: Optional[str] = Field(None, description="ID de experiencia base (opcional)")
    n_recommendations: int = Field(5, ge=1, le=20, description="Nmero de recomendaciones")
    recommendation_type: str = Field("hybrid", description="Tipo: content_based, collaborative, hybrid")

class RecommendationItem(BaseModel):
    """Item de recomendacin"""
    experience_id: str
    name: str
    category: str
    destination: str
    price: float
    rating: float
    similarity_score: float
    recommendation_type: str
    explanation: str
    sentiment_analysis: Optional[Dict[str, float]] = None
    overall_sentiment: Optional[str] = None
    hybrid_score: Optional[float] = None

class RecommendationResponse(BaseModel):
    """Response con recomendaciones"""
    recommendations: List[RecommendationItem]
    total_found: int
    preferences_used: UserPreferences
    processing_time: float
    recommendation_metadata: Dict[str, Any]

class SimilarExperiencesRequest(BaseModel):
    """Request para experiencias similares"""
    experience_id: str
    n_recommendations: int = Field(5, ge=1, le=10)

class ModelStatusResponse(BaseModel):
    """Response con estado de los modelos"""
    models_trained: bool
    content_based_ready: bool
    collaborative_ready: bool
    total_experiences: int
    total_users: int
    cache_size: int
    last_training_date: Optional[str]

# Variables globales
models_trained = False
training_in_progress = False
last_training_date = None

@app.on_event("startup")
async def startup_event():
    """Inicializacin al arrancar la API"""
    logger.info("Iniciando Recommendations API...")
    
    global models_trained
    
    try:
        # Cargar datos
        if recommender.load_data():
            logger.info("Datos cargados exitosamente")
            
            # Intentar cargar modelos existentes
            if recommender.load_models():
                models_trained = True
                logger.info("Modelos cargados desde disco")
            else:
                logger.info("No se encontraron modelos. Entrenamiento requerido.")
        else:
            logger.error("Error cargando datos")
            
    except Exception as e:
        logger.error(f"Error en startup: {e}")

@app.get("/")
async def root():
    """Endpoint raz"""
    return {
        "message": "TUI Recommendations API",
        "status": "active",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "models_trained": models_trained,
        "training_in_progress": training_in_progress
    }

@app.post("/train")
async def train_models(background_tasks: BackgroundTasks):
    """Entrena los modelos de recomendacin"""
    global training_in_progress
    
    if training_in_progress:
        raise HTTPException(status_code=409, detail="Training already in progress")
    
    training_in_progress = True
    background_tasks.add_task(background_training_task)
    
    return {
        "message": "Training started",
        "status": "in_progress",
        "estimated_time": "5-10 minutes"
    }

async def background_training_task():
    """Tarea de entrenamiento en background"""
    global models_trained, training_in_progress, last_training_date
    
    try:
        logger.info("Iniciando entrenamiento de modelos de recomendacin...")
        
        # Entrenar modelos
        if recommender.train_models():
            # Guardar modelos
            recommender.save_models()
            
            models_trained = True
            last_training_date = datetime.now().isoformat()
            logger.info("Entrenamiento completado exitosamente")
        else:
            logger.error("Error en entrenamiento")
        
    except Exception as e:
        logger.error(f"Error en entrenamiento: {e}")
    finally:
        training_in_progress = False

@app.post("/recommend", response_model=RecommendationResponse)
async def get_recommendations(request: RecommendationRequest):
    """Obtiene recomendaciones personalizadas"""
    if not models_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    start_time = datetime.now()
    
    try:
        # Convertir preferencias a diccionario
        preferences_dict = {
            k: v for k, v in request.preferences.dict().items() 
            if v is not None
        }
        
        # Obtener recomendaciones segn el tipo solicitado
        if request.recommendation_type == "content_based":
            recommendations = recommender.get_content_based_recommendations(
                experience_id=request.experience_id,
                preferences=preferences_dict,
                n_recs=request.n_recommendations
            )
        elif request.recommendation_type == "collaborative":
            if not request.experience_id:
                raise HTTPException(
                    status_code=400, 
                    detail="experience_id required for collaborative filtering"
                )
            recommendations = recommender.get_collaborative_recommendations(
                experience_id=request.experience_id,
                n_recs=request.n_recommendations
            )
        else:  # hybrid
            recommendations = recommender.get_hybrid_recommendations(
                user_preferences=preferences_dict,
                experience_id=request.experience_id,
                n_recs=request.n_recommendations
            )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Convertir a formato de respuesta
        recommendation_items = []
        for rec in recommendations:
            item = RecommendationItem(
                experience_id=rec['experience_id'],
                name=rec['name'],
                category=rec['category'],
                destination=rec['destination'],
                price=rec['price'],
                rating=rec['rating'],
                similarity_score=rec['similarity_score'],
                recommendation_type=rec['recommendation_type'],
                explanation=rec.get('explanation', 'Recomendacin basada en tus preferencias'),
                sentiment_analysis=rec.get('sentiment_analysis'),
                overall_sentiment=rec.get('overall_sentiment'),
                hybrid_score=rec.get('hybrid_score')
            )
            recommendation_items.append(item)
        
        # Metadatos
        metadata = {
            "algorithm_used": request.recommendation_type,
            "base_experience_id": request.experience_id,
            "total_experiences_considered": len(recommender.experiences_df) if recommender.experiences_df is not None else 0,
            "preferences_matched": len([k for k, v in preferences_dict.items() if v])
        }
        
        return RecommendationResponse(
            recommendations=recommendation_items,
            total_found=len(recommendations),
            preferences_used=request.preferences,
            processing_time=processing_time,
            recommendation_metadata=metadata
        )
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/similar/{experience_id}", response_model=List[RecommendationItem])
async def get_similar_experiences(experience_id: str, n_recommendations: int = 5):
    """Obtiene experiencias similares a una dada"""
    if not models_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    try:
        # Obtener recomendaciones content-based
        recommendations = recommender.get_content_based_recommendations(
            experience_id=experience_id,
            n_recs=n_recommendations
        )
        
        if not recommendations:
            raise HTTPException(status_code=404, detail="Experience not found or no similar experiences available")
        
        # Convertir a formato de respuesta
        recommendation_items = []
        for rec in recommendations:
            item = RecommendationItem(
                experience_id=rec['experience_id'],
                name=rec['name'],
                category=rec['category'],
                destination=rec['destination'],
                price=rec['price'],
                rating=rec['rating'],
                similarity_score=rec['similarity_score'],
                recommendation_type=rec['recommendation_type'],
                explanation=f"Similar a la experiencia que ests viendo",
                sentiment_analysis=rec.get('sentiment_analysis'),
                overall_sentiment=rec.get('overall_sentiment')
            )
            recommendation_items.append(item)
        
        return recommendation_items
        
    except Exception as e:
        logger.error(f"Error finding similar experiences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/popular")
async def get_popular_experiences(n_recommendations: int = 10):
    """Obtiene experiencias ms populares"""
    if not models_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    try:
        recommendations = recommender._get_top_rated_experiences(n_recommendations)
        
        return {
            "popular_experiences": recommendations,
            "total_found": len(recommendations),
            "criteria": "highest_rated"
        }
        
    except Exception as e:
        logger.error(f"Error getting popular experiences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/categories")
async def get_available_categories():
    """Lista categoras disponibles"""
    if not models_trained or recommender.experiences_df is None:
        return {"categories": [], "message": "Data not loaded yet"}
    
    try:
        categories = recommender.experiences_df['Category'].unique().tolist()
        category_counts = recommender.experiences_df['Category'].value_counts().to_dict()
        
        return {
            "categories": categories,
            "category_counts": category_counts,
            "total_categories": len(categories)
        }
        
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/destinations")
async def get_available_destinations():
    """Lista destinos disponibles"""
    if not models_trained or recommender.experiences_df is None:
        return {"destinations": [], "message": "Data not loaded yet"}
    
    try:
        destinations = recommender.experiences_df['Destination'].unique().tolist()
        destination_counts = recommender.experiences_df['Destination'].value_counts().to_dict()
        
        return {
            "destinations": destinations,
            "destination_counts": destination_counts,
            "total_destinations": len(destinations)
        }
        
    except Exception as e:
        logger.error(f"Error getting destinations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status", response_model=ModelStatusResponse)
async def get_model_status():
    """Estado actual de los modelos"""
    content_based_ready = (
        hasattr(recommender, 'combined_features') and 
        recommender.combined_features is not None
    )
    
    collaborative_ready = (
        hasattr(recommender, 'collaborative_model') and 
        recommender.collaborative_model is not None
    )
    
    total_experiences = len(recommender.experiences_df) if recommender.experiences_df is not None else 0
    total_users = len(recommender.user_item_matrix) if hasattr(recommender, 'user_item_matrix') and recommender.user_item_matrix is not None else 0
    cache_size = len(recommender.recommendation_cache)
    
    return ModelStatusResponse(
        models_trained=models_trained,
        content_based_ready=content_based_ready,
        collaborative_ready=collaborative_ready,
        total_experiences=total_experiences,
        total_users=total_users,
        cache_size=cache_size,
        last_training_date=last_training_date
    )

def main():
    """Funcin principal para ejecutar la API"""
    import uvicorn
    
    uvicorn.run(
        "recommender.api:app",
        host=settings.API_HOST,
        port=8003,  # Puerto especfico para recommender
        reload=settings.DEBUG,
        workers=1
    )

if __name__ == "__main__":
    main()