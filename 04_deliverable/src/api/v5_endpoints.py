"""
TUI Agent V5 - Unified API Endpoints
Integration of all V5 components: ABSA + Forecasting + Events + Weather + Pipeline
"""
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Path, Depends
from pydantic import BaseModel

# V5 Components imports
from src.absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer
from src.forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
from src.external_data_v5.pipeline.data_pipeline import TUIDataPipeline, PipelineConfig
from src.external_data_v5.pipeline.coordinator import DataCoordinator
from src.external_data_v5.external_connector import TUIExternalDataManager
from src.external_data_v5.weather.weather_connector import WeatherConnector

logger = logging.getLogger(__name__)

# Pydantic Models for V5 API
class V5HealthResponse(BaseModel):
    status: str
    version: str = "5.0.0"
    components: Dict[str, bool]
    message: str

class V5ForecastRequest(BaseModel):
    province: str
    days: int = 7
    model: Optional[str] = "hybrid"  # hybrid, arima, sarima

class V5ForecastResponse(BaseModel):
    province: str
    predictions: List[Dict[str, Any]]
    model_used: str
    accuracy_metrics: Dict[str, float]
    processing_time: float

class V5ABSARequest(BaseModel):
    texts: List[str]
    language: str = "es"
    aspects: Optional[List[str]] = None

class V5ABSAResponse(BaseModel):
    results: List[Dict[str, Any]]
    processing_time: float
    model_used: str
    total_aspects_detected: int

class V5ProvinceDataRequest(BaseModel):
    province: str
    include_weather: bool = True
    include_events: bool = True
    include_forecasting: bool = True

class V5ProvinceDataResponse(BaseModel):
    province: str
    weather_data: List[Dict[str, Any]]
    events_data: List[Dict[str, Any]]
    forecasting_data: List[Dict[str, Any]]
    data_quality_score: float
    last_updated: datetime

class V5PipelineStatusResponse(BaseModel):
    pipeline_status: str
    active_jobs: int
    performance_metrics: Dict[str, Any]
    data_sources: Dict[str, bool]

# Create router
router = APIRouter(prefix="/v5", tags=["TUI Agent V5"])

# Global V5 system instances (lazy initialization)
absa_analyzer = None
forecasting_engine = None
data_pipeline = None
data_coordinator = None
external_data_manager = None
weather_connector = None

def get_absa_analyzer():
    """Lazy initialization of ABSA analyzer"""
    global absa_analyzer
    if absa_analyzer is None:
        try:
            absa_analyzer = HybridABSAAnalyzer()
            absa_analyzer.initialize()
            logger.info("✅ ABSA Analyzer initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing ABSA: {e}")
            absa_analyzer = None
    return absa_analyzer

def get_forecasting_engine():
    """Lazy initialization of forecasting engine"""
    global forecasting_engine
    if forecasting_engine is None:
        try:
            forecasting_engine = TUIAgentForecastingEngine()
            logger.info("✅ Forecasting Engine initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing Forecasting: {e}")
            forecasting_engine = None
    return forecasting_engine

def get_data_pipeline():
    """Lazy initialization of data pipeline"""
    global data_pipeline
    if data_pipeline is None:
        try:
            config = PipelineConfig(
                mongodb_uri="mongodb://TFM_TUI:C0ntr%40s3%C3%B1%40_TFM2025@161.132.53.129:27017/admin",
                database_name="tui_agent",
                enable_scheduling=False,  # Disable for API mode
                enable_monitoring=False   # Disable for API mode
            )
            data_pipeline = TUIDataPipeline(config)
            logger.info("✅ Data Pipeline initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing Pipeline: {e}")
            data_pipeline = None
    return data_pipeline

def get_data_coordinator():
    """Lazy initialization of data coordinator"""
    global data_coordinator
    if data_coordinator is None:
        try:
            data_coordinator = DataCoordinator()
            logger.info("✅ Data Coordinator initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing Coordinator: {e}")
            data_coordinator = None
    return data_coordinator

def get_external_data_manager():
    """Lazy initialization of external data manager"""
    global external_data_manager
    if external_data_manager is None:
        try:
            external_data_manager = TUIExternalDataManager()
            logger.info("✅ External Data Manager initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing External Data: {e}")
            external_data_manager = None
    return external_data_manager

def get_weather_connector():
    """Lazy initialization of weather connector"""
    global weather_connector
    if weather_connector is None:
        try:
            weather_connector = WeatherConnector()
            logger.info("✅ Weather Connector initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing Weather: {e}")
            weather_connector = None
    return weather_connector

@router.get("/health", response_model=V5HealthResponse)
async def v5_health_check():
    """V5 System Health Check - All components status"""
    try:
        # Test all V5 components
        components_status = {
            "absa_analyzer": get_absa_analyzer() is not None,
            "forecasting_engine": get_forecasting_engine() is not None,
            "data_pipeline": get_data_pipeline() is not None,
            "data_coordinator": get_data_coordinator() is not None,
            "external_data_manager": get_external_data_manager() is not None,
            "weather_connector": get_weather_connector() is not None
        }
        
        # Calculate overall health
        healthy_components = sum(components_status.values())
        total_components = len(components_status)
        
        if healthy_components == total_components:
            status = "healthy"
            message = f"All {total_components} V5 components operational"
        elif healthy_components >= total_components * 0.7:
            status = "degraded"
            message = f"{healthy_components}/{total_components} components operational"
        else:
            status = "unhealthy"
            message = f"Only {healthy_components}/{total_components} components operational"
        
        return V5HealthResponse(
            status=status,
            components=components_status,
            message=message
        )
        
    except Exception as e:
        logger.error(f"V5 Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"V5 system error: {str(e)}")

@router.post("/absa/analyze", response_model=V5ABSAResponse)
async def analyze_absa_v5(request: V5ABSARequest):
    """V5 ABSA Analysis - DeBERTa-v3-ABSA + fallback"""
    start_time = datetime.now()
    
    try:
        analyzer = get_absa_analyzer()
        if analyzer is None:
            raise HTTPException(status_code=503, detail="ABSA Analyzer not available")
        
        # Process texts with ABSA
        results = []
        total_aspects = 0
        
        for text in request.texts:
            try:
                # Use the hybrid analyzer
                result = analyzer.analyze_text(text, request.language)
                results.append(result)
                
                # Count aspects detected
                if "aspects" in result:
                    total_aspects += len(result["aspects"])
                    
            except Exception as text_error:
                logger.warning(f"Error processing text: {text_error}")
                results.append({
                    "text": text,
                    "error": str(text_error),
                    "processed": False
                })
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return V5ABSAResponse(
            results=results,
            processing_time=processing_time,
            model_used=analyzer.get_model_info() if hasattr(analyzer, 'get_model_info') else "HybridABSA",
            total_aspects_detected=total_aspects
        )
        
    except Exception as e:
        logger.error(f"V5 ABSA analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"ABSA analysis error: {str(e)}")

@router.post("/forecasting/predict", response_model=V5ForecastResponse)
async def forecast_v5(request: V5ForecastRequest):
    """V5 Forecasting - ARIMA/SARIMA + Prophet hybrid system"""
    start_time = datetime.now()
    
    try:
        engine = get_forecasting_engine()
        if engine is None:
            raise HTTPException(status_code=503, detail="Forecasting Engine not available")
        
        # Generate forecast
        predictions = engine.forecast(
            province=request.province,
            periods=request.days,
            model=request.model
        )
        
        # Get model metadata
        model_info = engine.get_model_metadata(request.province)
        model_used = model_info.get("model_type", request.model)
        accuracy_metrics = model_info.get("metrics", {})
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return V5ForecastResponse(
            province=request.province,
            predictions=predictions,
            model_used=model_used,
            accuracy_metrics=accuracy_metrics,
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"V5 Forecasting failed: {e}")
        raise HTTPException(status_code=500, detail=f"Forecasting error: {str(e)}")

@router.get("/province/{province}/data", response_model=V5ProvinceDataResponse)
async def get_province_data_v5(
    province: str = Path(..., description="Province name"),
    include_weather: bool = Query(True, description="Include weather data"),
    include_events: bool = Query(True, description="Include events data"),
    include_forecasting: bool = Query(True, description="Include forecasting data")
):
    """V5 Unified Province Data - Weather + Events + Forecasting integration"""
    try:
        coordinator = get_data_coordinator()
        if coordinator is None:
            raise HTTPException(status_code=503, detail="Data Coordinator not available")
        
        # Get integrated data from coordinator
        province_data = coordinator.get_complete_data(province)
        
        # Extract components based on request flags
        weather_data = province_data.get("weather", []) if include_weather else []
        events_data = province_data.get("events", []) if include_events else []
        forecasting_data = province_data.get("forecasting", []) if include_forecasting else []
        
        # Calculate data quality score
        data_sources = [weather_data, events_data, forecasting_data]
        available_sources = sum(1 for source in data_sources if source)
        data_quality_score = available_sources / 3.0  # Max 3 sources
        
        return V5ProvinceDataResponse(
            province=province,
            weather_data=weather_data,
            events_data=events_data,
            forecasting_data=forecasting_data,
            data_quality_score=data_quality_score,
            last_updated=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"V5 Province data failed for {province}: {e}")
        raise HTTPException(status_code=500, detail=f"Province data error: {str(e)}")

@router.get("/pipeline/status", response_model=V5PipelineStatusResponse)
async def get_pipeline_status_v5():
    """V5 Pipeline Status - Real-time monitoring and metrics"""
    try:
        pipeline = get_data_pipeline()
        if pipeline is None:
            raise HTTPException(status_code=503, detail="Data Pipeline not available")
        
        # Get pipeline status
        status = "running" if pipeline.is_running else "stopped"
        
        # Get performance metrics (mock for now)
        performance_metrics = {
            "uptime_minutes": 0.0,
            "total_requests": 0,
            "average_response_time": 0.0,
            "error_rate": 0.0
        }
        
        # Check data sources availability
        data_sources = {
            "mongodb": True,  # Assume available if pipeline exists
            "weather_api": get_weather_connector() is not None,
            "events_scraper": get_external_data_manager() is not None,
            "forecasting_data": get_forecasting_engine() is not None
        }
        
        return V5PipelineStatusResponse(
            pipeline_status=status,
            active_jobs=0,  # Would be from scheduler if enabled
            performance_metrics=performance_metrics,
            data_sources=data_sources
        )
        
    except Exception as e:
        logger.error(f"V5 Pipeline status failed: {e}")
        raise HTTPException(status_code=500, detail=f"Pipeline status error: {str(e)}")

# Additional utility endpoints
@router.get("/components/info")
async def get_v5_components_info():
    """Get detailed information about all V5 components"""
    components_info = {}
    
    # ABSA Info
    analyzer = get_absa_analyzer()
    components_info["absa"] = {
        "available": analyzer is not None,
        "model": "DeBERTa-v3-ABSA" if analyzer else None,
        "fallback": "Rule-based system" if analyzer else None
    }
    
    # Forecasting Info
    engine = get_forecasting_engine()
    components_info["forecasting"] = {
        "available": engine is not None,
        "models": ["ARIMA", "SARIMA", "Prophet"] if engine else None,
        "data_source": "INE Official Data" if engine else None
    }
    
    # External Data Info
    external_mgr = get_external_data_manager()
    components_info["external_data"] = {
        "available": external_mgr is not None,
        "events_source": "Wikipedia API" if external_mgr else None,
        "coverage": "67 Spanish provinces" if external_mgr else None
    }
    
    # Weather Info
    weather = get_weather_connector()
    components_info["weather"] = {
        "available": weather is not None,
        "source": "AEMET + Fallback" if weather else None,
        "processing": "Dask/Pandas hybrid" if weather else None
    }
    
    return {
        "tui_agent_version": "5.0",
        "components": components_info,
        "total_components": len(components_info),
        "operational_components": sum(1 for comp in components_info.values() if comp["available"])
    }