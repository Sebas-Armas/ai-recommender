"""
API REST para el servicio de Anlisis de Sentimientos
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from .bert_sentiment import MultilingualSentimentAnalyzer
from config.settings import settings

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Instancia global del analizador
sentiment_analyzer = MultilingualSentimentAnalyzer()

# Crear aplicacin FastAPI
app = FastAPI(
    title="TUI Sentiment Analysis API",
    description="API de anlisis de sentimientos multilinge con BERT",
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
class SentimentRequest(BaseModel):
    """Request para anlisis de sentimiento"""
    text: str = Field(..., min_length=1, max_length=1000, description="Texto a analizar")
    language: Optional[str] = Field("auto", description="Idioma del texto (auto, es, en)")

class BatchSentimentRequest(BaseModel):
    """Request para anlisis de mltiples textos"""
    texts: List[str] = Field(..., max_items=100, description="Lista de textos a analizar")
    language: Optional[str] = Field("auto", description="Idioma de los textos")

class SentimentResponse(BaseModel):
    """Response con anlisis de sentimiento"""
    text: str
    sentiment: str  # POSITIVE, NEGATIVE, NEUTRAL
    confidence: float
    scores: Dict[str, float]
    processing_time: float
    language_detected: Optional[str] = None

class BatchSentimentResponse(BaseModel):
    """Response para anlisis en lote"""
    results: List[SentimentResponse]
    summary: Dict[str, Any]
    total_processed: int
    processing_time: float

class DestinationSentimentRequest(BaseModel):
    """Request para sentimiento de un destino"""
    destination: str = Field(..., description="Nombre del destino")

class DestinationSentimentResponse(BaseModel):
    """Response con sentimiento de destino"""
    destination: str
    total_reviews: int
    sentiment_distribution: Dict[str, float]
    sentiment_score: float  # 0-1 donde 1 es muy positivo
    predominant_sentiment: str
    avg_confidence: float
    top_positive_aspects: List[str]
    top_negative_aspects: List[str]

class ModelStatusResponse(BaseModel):
    """Response con estado del modelo"""
    model_loaded: bool
    current_model: str
    available_models: List[str]
    cache_size: int
    last_training_date: Optional[str]

# Variables globales
model_loaded = False
processing_in_progress = False
cached_results_loaded = False
destination_sentiment_data = {}

@app.on_event("startup")
async def startup_event():
    """Inicializacin al arrancar la API"""
    logger.info("Iniciando Sentiment Analysis API...")
    
    global model_loaded, cached_results_loaded, destination_sentiment_data
    
    try:
        # Intentar cargar resultados cacheados
        processed_reviews, dest_summary = sentiment_analyzer.load_cached_results()
        if dest_summary:
            destination_sentiment_data = dest_summary
            cached_results_loaded = True
            logger.info("Resultados cacheados cargados")
        
        # Cargar modelo por defecto
        if sentiment_analyzer.load_model('multilingual'):
            model_loaded = True
            logger.info("Modelo multilinge cargado exitosamente")
        else:
            logger.warning("No se pudo cargar el modelo por defecto")
            
    except Exception as e:
        logger.error(f"Error en startup: {e}")

@app.get("/")
async def root():
    """Endpoint raz"""
    return {
        "message": "TUI Sentiment Analysis API",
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
        "model_loaded": model_loaded,
        "processing_in_progress": processing_in_progress,
        "cached_results_loaded": cached_results_loaded
    }

@app.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """Analiza el sentimiento de un texto"""
    if not model_loaded:
        raise HTTPException(status_code=424, detail="Model not loaded")
    
    start_time = datetime.now()
    
    try:
        # Analizar sentimiento
        result = sentiment_analyzer.analyze_single_text(request.text)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return SentimentResponse(
            text=request.text[:100] + "..." if len(request.text) > 100 else request.text,
            sentiment=result.get('sentiment', 'NEUTRAL'),
            confidence=result.get('confidence', 0.0),
            scores=result.get('scores', {}),
            processing_time=processing_time,
            language_detected=request.language if request.language != "auto" else None
        )
        
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze-batch", response_model=BatchSentimentResponse)
async def analyze_batch_sentiment(request: BatchSentimentRequest):
    """Analiza el sentimiento de mltiples textos"""
    if not model_loaded:
        raise HTTPException(status_code=424, detail="Model not loaded")
    
    if len(request.texts) == 0:
        raise HTTPException(status_code=400, detail="No texts provided")
    
    start_time = datetime.now()
    
    try:
        # Analizar lote
        results = sentiment_analyzer.analyze_batch(request.texts)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Convertir resultados
        sentiment_responses = []
        for i, (text, result) in enumerate(zip(request.texts, results)):
            sentiment_responses.append(SentimentResponse(
                text=text[:100] + "..." if len(text) > 100 else text,
                sentiment=result.get('sentiment', 'NEUTRAL'),
                confidence=result.get('confidence', 0.0),
                scores=result.get('scores', {}),
                processing_time=0,  # Individual time not calculated in batch
                language_detected=request.language if request.language != "auto" else None
            ))
        
        # Calcular resumen
        sentiments = [r.sentiment for r in sentiment_responses]
        sentiment_counts = {sentiment: sentiments.count(sentiment) for sentiment in set(sentiments)}
        avg_confidence = sum(r.confidence for r in sentiment_responses) / len(sentiment_responses)
        
        summary = {
            "sentiment_distribution": sentiment_counts,
            "avg_confidence": avg_confidence,
            "most_common_sentiment": max(sentiment_counts, key=sentiment_counts.get)
        }
        
        return BatchSentimentResponse(
            results=sentiment_responses,
            summary=summary,
            total_processed=len(sentiment_responses),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"Error analyzing batch sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/destination/{destination}", response_model=DestinationSentimentResponse)
async def get_destination_sentiment(destination: str):
    """Obtiene el sentimiento general de un destino"""
    if not cached_results_loaded or not destination_sentiment_data:
        raise HTTPException(
            status_code=424, 
            detail="Destination sentiment data not available. Process reviews first."
        )
    
    # Buscar destino (case insensitive)
    dest_key = None
    for key in destination_sentiment_data.keys():
        if key.lower() == destination.lower():
            dest_key = key
            break
    
    if not dest_key:
        raise HTTPException(status_code=404, detail=f"Destination '{destination}' not found")
    
    try:
        data = destination_sentiment_data[dest_key]
        
        return DestinationSentimentResponse(
            destination=dest_key,
            total_reviews=data['total_reviews'],
            sentiment_distribution=data['sentiment_distribution'],
            sentiment_score=data['sentiment_score'],
            predominant_sentiment=data['predominant_sentiment'],
            avg_confidence=data['avg_confidence'],
            top_positive_aspects=["Excelente ubicacin", "Personal amable", "Limpio"],  # Placeholder
            top_negative_aspects=["Precio alto", "Mucho ruido"]  # Placeholder
        )
        
    except Exception as e:
        logger.error(f"Error getting destination sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/destinations")
async def get_available_destinations():
    """Lista destinos disponibles para anlisis de sentimiento"""
    if not cached_results_loaded:
        return {"destinations": [], "message": "Sentiment data not processed yet"}
    
    destinations = list(destination_sentiment_data.keys()) if destination_sentiment_data else []
    
    return {
        "destinations": destinations,
        "count": len(destinations)
    }

@app.post("/process-reviews")
async def process_reviews(background_tasks: BackgroundTasks):
    """Procesa todas las reviews para anlisis de sentimiento"""
    global processing_in_progress
    
    if not model_loaded:
        raise HTTPException(status_code=424, detail="Model not loaded")
    
    if processing_in_progress:
        raise HTTPException(status_code=409, detail="Processing already in progress")
    
    processing_in_progress = True
    background_tasks.add_task(background_processing_task)
    
    return {
        "message": "Review processing started",
        "status": "in_progress",
        "estimated_time": "15-30 minutes"
    }

async def background_processing_task():
    """Tarea de procesamiento de reviews en background"""
    global processing_in_progress, cached_results_loaded, destination_sentiment_data
    
    try:
        logger.info("Iniciando procesamiento de reviews...")
        
        # Procesar reviews
        processed_reviews = sentiment_analyzer.process_reviews_dataset()
        
        if processed_reviews.empty:
            logger.error("No se pudieron procesar las reviews")
            return
        
        # Generar resumen por destinos
        dest_summary = sentiment_analyzer.get_destination_sentiment_summary(processed_reviews)
        
        # Guardar resultados
        if sentiment_analyzer.save_results(processed_reviews, dest_summary):
            destination_sentiment_data = dest_summary
            cached_results_loaded = True
            logger.info("Procesamiento de reviews completado exitosamente")
        else:
            logger.error("Error guardando resultados")
        
    except Exception as e:
        logger.error(f"Error en procesamiento de reviews: {e}")
    finally:
        processing_in_progress = False

@app.get("/status", response_model=ModelStatusResponse)
async def get_model_status():
    """Estado actual del modelo de sentimientos"""
    available_models = list(sentiment_analyzer.models_config.keys())
    
    return ModelStatusResponse(
        model_loaded=model_loaded,
        current_model=sentiment_analyzer.current_model or "none",
        available_models=available_models,
        cache_size=len(sentiment_analyzer.sentiment_cache),
        last_training_date=None  # No aplicable para modelos pre-entrenados
    )

@app.post("/load-model/{model_name}")
async def load_model(model_name: str):
    """Carga un modelo especfico"""
    global model_loaded
    
    if model_name not in sentiment_analyzer.models_config:
        raise HTTPException(
            status_code=400, 
            detail=f"Model not available. Available models: {list(sentiment_analyzer.models_config.keys())}"
        )
    
    try:
        if sentiment_analyzer.load_model(model_name):
            model_loaded = True
            return {
                "message": f"Model {model_name} loaded successfully",
                "current_model": sentiment_analyzer.current_model
            }
        else:
            raise HTTPException(status_code=500, detail=f"Failed to load model {model_name}")
            
    except Exception as e:
        logger.error(f"Error loading model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def main():
    """Funcin principal para ejecutar la API"""
    import uvicorn
    
    uvicorn.run(
        "sentiment_analysis.api:app",
        host=settings.API_HOST,
        port=8002,  # Puerto especfico para sentiment analysis
        reload=settings.DEBUG,
        workers=1
    )

if __name__ == "__main__":
    main()