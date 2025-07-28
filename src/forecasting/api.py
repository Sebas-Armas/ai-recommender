"""
API REST para el servicio de Forecasting
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
import pandas as pd
import logging
import asyncio

from .prophet_model import TourismDemandForecaster
from config.settings import settings

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Instancia global del forecaster
forecaster = TourismDemandForecaster()

# Crear aplicacin FastAPI
app = FastAPI(
    title="TUI Forecasting API",
    description="API de prediccin de demanda turstica usando Prophet",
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
class ForecastRequest(BaseModel):
    """Request para prediccin de demanda"""
    destination: Optional[str] = Field(None, description="Destino especfico (opcional)")
    date: Optional[str] = Field(None, description="Fecha especfica (opcional)")
    days_ahead: int = Field(30, ge=1, le=365, description="Das a predecir")
    include_history: bool = Field(False, description="Incluir datos histricos")

class ForecastResponse(BaseModel):
    """Response con prediccin de demanda"""
    destination: str
    model_type: str
    predictions: List[Dict[str, Any]]
    summary: Dict[str, Any]
    metadata: Dict[str, Any]

class DemandLevelRequest(BaseModel):
    """Request para nivel de demanda en fecha especfica"""
    destination: Optional[str] = None
    date: date

class DemandLevelResponse(BaseModel):
    """Response con nivel de demanda"""
    destination: str
    date: str
    demand_level: str  # Alto, Medio, Bajo
    predicted_value: float
    confidence_interval: Dict[str, float]
    alternative_dates: List[Dict[str, Any]]

class ModelStatusResponse(BaseModel):
    """Response con estado de los modelos"""
    general_model_trained: bool
    destination_models_count: int
    available_destinations: List[str]
    last_training_date: Optional[str]
    model_metrics: Dict[str, Any]

# Variables globales para estado
model_trained = False
training_in_progress = False
last_training_date = None
model_metrics = {}

@app.on_event("startup")
async def startup_event():
    """Inicializacin al arrancar la API"""
    logger.info("Iniciando Forecasting API...")
    
    # Intentar cargar modelos existentes
    if forecaster.load_models():
        global model_trained
        model_trained = True
        logger.info("Modelos cargados desde disco")
    else:
        logger.info("No se encontraron modelos. Entrenamiento requerido.")

@app.get("/")
async def root():
    """Endpoint raz"""
    return {
        "message": "TUI Forecasting API",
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
        "model_trained": model_trained,
        "training_in_progress": training_in_progress
    }

@app.post("/train", response_model=Dict[str, str])
async def train_models(background_tasks: BackgroundTasks):
    """Entrena los modelos de forecasting"""
    global training_in_progress
    
    if training_in_progress:
        raise HTTPException(status_code=409, detail="Training already in progress")
    
    training_in_progress = True
    background_tasks.add_task(background_training_task)
    
    return {
        "message": "Training started",
        "status": "in_progress",
        "estimated_time": "10-15 minutes"
    }

async def background_training_task():
    """Tarea de entrenamiento en background"""
    global model_trained, training_in_progress, last_training_date, model_metrics
    
    try:
        logger.info("Iniciando entrenamiento de modelos...")
        
        # Preparar datos
        if not forecaster.prepare_data():
            logger.error("Error preparando datos")
            return
        
        # Entrenar modelo general
        if not forecaster.train_general_model():
            logger.error("Error entrenando modelo general")
            return
        
        # Entrenar modelos por destino
        if not forecaster.train_destination_models():
            logger.error("Error entrenando modelos por destino")
            return
        
        # Evaluar modelos
        general_metrics = forecaster.evaluate_model()
        model_metrics = {"general": general_metrics}
        
        for dest in forecaster.destination_models.keys():
            dest_metrics = forecaster.evaluate_model(dest)
            model_metrics[dest] = dest_metrics
        
        # Guardar modelos
        forecaster.save_models()
        
        model_trained = True
        last_training_date = datetime.now().isoformat()
        logger.info("Entrenamiento completado exitosamente")
        
    except Exception as e:
        logger.error(f"Error en entrenamiento: {e}")
    finally:
        training_in_progress = False

@app.post("/predict", response_model=ForecastResponse)
async def predict_demand(request: ForecastRequest):
    """Predice demanda futura"""
    if not model_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    try:
        # Hacer prediccin
        forecast_df = forecaster.predict_demand(
            destination=request.destination,
            days_ahead=request.days_ahead,
            include_history=request.include_history
        )
        
        if forecast_df.empty:
            raise HTTPException(status_code=500, detail="Prediction failed")
        
        # Convertir a formato de respuesta
        predictions = []
        for _, row in forecast_df.iterrows():
            predictions.append({
                "date": row['ds'].isoformat(),
                "predicted_demand": float(row['yhat']),
                "lower_bound": float(row['yhat_lower']),
                "upper_bound": float(row['yhat_upper']),
                "trend": float(row.get('trend', 0))
            })
        
        # Calcular resumen
        summary = {
            "avg_predicted_demand": float(forecast_df['yhat'].mean()),
            "max_demand_date": forecast_df.loc[forecast_df['yhat'].idxmax(), 'ds'].isoformat(),
            "min_demand_date": forecast_df.loc[forecast_df['yhat'].idxmin(), 'ds'].isoformat(),
            "total_predicted_bookings": float(forecast_df['yhat'].sum())
        }
        
        # Metadatos
        metadata = {
            "model_version": "1.0.0",
            "prediction_timestamp": datetime.now().isoformat(),
            "data_points": len(predictions),
            "confidence_level": 80
        }
        
        return ForecastResponse(
            destination=request.destination or "General",
            model_type=forecast_df['model_type'].iloc[0],
            predictions=predictions,
            summary=summary,
            metadata=metadata
        )
        
    except Exception as e:
        logger.error(f"Error in prediction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/demand-level", response_model=DemandLevelResponse)
async def get_demand_level(request: DemandLevelRequest):
    """Obtiene nivel de demanda para una fecha especfica"""
    if not model_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    try:
        # Predecir para la fecha especfica
        target_date = pd.to_datetime(request.date)
        days_ahead = max(1, (target_date - pd.Timestamp.now()).days)
        
        forecast_df = forecaster.predict_demand(
            destination=request.destination,
            days_ahead=days_ahead + 5  # Un poco ms de buffer
        )
        
        if forecast_df.empty:
            raise HTTPException(status_code=500, detail="Prediction failed")
        
        # Encontrar la fecha ms cercana
        target_prediction = forecast_df[
            forecast_df['ds'].dt.date == request.date
        ]
        
        if target_prediction.empty:
            # Usar la fecha ms cercana
            forecast_df['date_diff'] = abs((forecast_df['ds'].dt.date - request.date).dt.days)
            target_prediction = forecast_df.loc[[forecast_df['date_diff'].idxmin()]]
        
        predicted_value = float(target_prediction['yhat'].iloc[0])
        
        # Obtener datos histricos para clasificar nivel
        if request.destination and request.destination in forecaster.destination_data:
            historical_data = forecaster.destination_data[request.destination]
        else:
            historical_data = forecaster.demand_data
        
        demand_level = forecaster.get_demand_level(predicted_value, historical_data)
        
        # Generar fechas alternativas con menor demanda
        alternative_dates = []
        if demand_level == "Alto":
            # Buscar fechas con demanda menor
            lower_demand = forecast_df[forecast_df['yhat'] < predicted_value * 0.7]
            for _, row in lower_demand.head(3).iterrows():
                alternative_dates.append({
                    "date": row['ds'].date().isoformat(),
                    "predicted_demand": float(row['yhat']),
                    "demand_level": forecaster.get_demand_level(row['yhat'], historical_data)
                })
        
        return DemandLevelResponse(
            destination=request.destination or "General",
            date=request.date.isoformat(),
            demand_level=demand_level,
            predicted_value=predicted_value,
            confidence_interval={
                "lower": float(target_prediction['yhat_lower'].iloc[0]),
                "upper": float(target_prediction['yhat_upper'].iloc[0])
            },
            alternative_dates=alternative_dates
        )
        
    except Exception as e:
        logger.error(f"Error getting demand level: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/destinations")
async def get_available_destinations():
    """Lista destinos disponibles para prediccin"""
    if not model_trained:
        return {"destinations": [], "message": "Models not trained yet"}
    
    return {
        "destinations": list(forecaster.destination_models.keys()),
        "count": len(forecaster.destination_models)
    }

@app.get("/status", response_model=ModelStatusResponse)
async def get_model_status():
    """Estado actual de los modelos"""
    return ModelStatusResponse(
        general_model_trained=forecaster.model is not None,
        destination_models_count=len(forecaster.destination_models),
        available_destinations=list(forecaster.destination_models.keys()),
        last_training_date=last_training_date,
        model_metrics=model_metrics
    )

@app.get("/metrics")
async def get_model_metrics():
    """Mtricas de rendimiento de los modelos"""
    if not model_trained:
        raise HTTPException(status_code=424, detail="Models not trained yet")
    
    return {
        "metrics": model_metrics,
        "timestamp": datetime.now().isoformat()
    }

def main():
    """Funcin principal para ejecutar la API"""
    import uvicorn
    
    uvicorn.run(
        "forecasting.api:app",
        host=settings.API_HOST,
        port=8001,  # Puerto especfico para forecasting
        reload=settings.DEBUG,
        workers=1
    )

if __name__ == "__main__":
    main()