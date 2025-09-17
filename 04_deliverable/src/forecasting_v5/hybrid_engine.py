# TUI Agent Forecasting Engine V5.0 - Prophet Integration
# Replaced ARIMA/SARIMA with Prophet models for production forecasting  
# Date: 09 September 2025
# Purpose: Prophet-powered forecasting engine for TUI Agent

import json
import joblib
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

# Import Prophet engine
from .prophet_engine import ProphetForecastingEngine

class TUIAgentForecastingEngine:
    """
    Motor de forecasting Prophet para TUI Agent V5.0
    
    Características:
    - Powered by 63 modelos Prophet pre-entrenados (MAPE 4-8%)
    - APIs compatibles con sistema existente
    - Lazy loading optimizado
    - Error handling robusto con fallbacks
    - Performance superior vs ARIMA/SARIMA legacy
    """
    
    def __init__(self, models_dir: Path = None):
        """Inicializar engine con modelos Prophet"""
        # Configurar directorio Prophet
        if models_dir is None:
            models_dir = Path("models/prophet")
        elif not str(models_dir).endswith("prophet"):
            models_dir = Path(models_dir) / "prophet"
        
        self.logger = self._setup_logger()
        
        # Inicializar Prophet engine como backend
        try:
            self.prophet_engine = ProphetForecastingEngine(models_dir)
            self.logger.info("🎉 TUI Agent Forecasting Engine inicializado con Prophet backend")
        except Exception as e:
            self.logger.error(f"❌ Error inicializando Prophet engine: {e}")
            self.prophet_engine = None
    
    def _setup_logger(self):
        """Setup logging for the engine"""
        logger = logging.getLogger("TUIAgentForecastingEngine")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def predict_demand(self, provincia: str, days_ahead: int = 30) -> Dict:
        """
        API principal de predicción compatible con TUI Agent (Prophet-powered)
        
        Args:
            provincia: Nombre de la provincia española
            days_ahead: Días a predecir (convertido a meses automáticamente)
            
        Returns:
            Dict con predicciones + metadatos en formato TUI Agent
        """
        try:
            if not self.prophet_engine:
                return {
                    'error': 'Prophet engine no disponible - fallback requerido',
                    'fallback': True,
                    'provincia': provincia
                }
            
            # Convertir días a meses para Prophet (datos mensuales)
            months_ahead = max(1, days_ahead // 30)
            
            self.logger.info(f"🔮 Predicción Prophet para {provincia}: {days_ahead} días ({months_ahead} meses)")
            
            # Llamar Prophet engine
            prophet_result = self.prophet_engine.predict_demand(provincia, months_ahead)
            
            if not prophet_result.get('success', False):
                self.logger.warning(f"⚠️ Prophet falló para {provincia}: {prophet_result.get('error')}")
                return self._fallback_prediction(provincia, days_ahead)
            
            # Adaptar respuesta Prophet → formato TUI Agent legacy
            predictions = prophet_result.get('predicciones', [])
            
            if not predictions:
                return self._fallback_prediction(provincia, days_ahead)
            
            # Convertir formato Prophet → TUI Agent
            formatted_predictions = []
            formatted_dates = []
            confidence_lower = []
            confidence_upper = []
            
            for pred in predictions:
                # FIXED: Apply bounds to predictions (0-100% occupancy)
                raw_prediction = pred.get('ocupacion_predicha', 0)
                bounded_prediction = max(0.0, min(100.0, raw_prediction))
                
                formatted_predictions.append(bounded_prediction)
                formatted_dates.append(pred.get('fecha', ''))
                
                # Also bound confidence intervals
                raw_lower = pred.get('limite_inferior', 0)
                raw_upper = pred.get('limite_superior', 0)
                bounded_lower = max(0.0, min(100.0, raw_lower))
                bounded_upper = max(0.0, min(100.0, raw_upper))
                
                confidence_lower.append(bounded_lower)
                confidence_upper.append(bounded_upper)
            
            # Respuesta compatible TUI Agent
            response = {
                'provincia': provincia,
                'model_type': 'prophet',
                'engine_version': 'v5.0_prophet',
                'days_ahead': days_ahead,
                'months_predicted': months_ahead,
                'predictions': formatted_predictions,
                'dates': formatted_dates,
                'confidence_intervals': {
                    'lower': confidence_lower,
                    'upper': confidence_upper
                },
                'summary': {
                    'avg_occupancy': max(0.0, min(100.0, np.mean(formatted_predictions))) if formatted_predictions else 0,  # FIXED: Bound average too
                    'trend': self._analyze_trend(formatted_predictions),
                    'recommendation': prophet_result.get('recomendacion', 'No disponible')
                },
                'metadata': prophet_result.get('metadata', {}),
                'prophet_native': prophet_result  # Incluir respuesta Prophet original
            }
            
            self.logger.info(f"✅ Predicción Prophet exitosa para {provincia}: {len(predictions)} períodos")
            return response
            
        except Exception as e:
            self.logger.error(f"❌ Error predicción {provincia}: {e}")
            return {
                'error': f"Error interno: {str(e)}",
                'provincia': provincia,
                'fallback': True,
                'model_type': 'prophet_error'
            }
    
    def _fallback_prediction(self, provincia: str, days_ahead: int) -> Dict:
        """
        Predicción de fallback si Prophet falla
        
        Args:
            provincia: Nombre provincia
            days_ahead: Días a predecir
            
        Returns:
            Dict con predicción mockup
        """
        self.logger.warning(f"🔄 Usando fallback para {provincia}")
        
        # Generar predicción mockup estacional básica
        base_occupancy = 45  # Base ocupación media España
        dates = [(datetime.now() + timedelta(days=i*30)).strftime('%Y-%m-%d') for i in range(max(1, days_ahead//30))]
        
        # Variación estacional simple
        predictions = []
        for i, date in enumerate(dates):
            month = int(date.split('-')[1])
            
            # Estacionalidad turística española
            if month in [7, 8]:  # Verano
                seasonal_factor = 1.4
            elif month in [6, 9]:  # Pre/post verano  
                seasonal_factor = 1.2
            elif month in [12, 1]:  # Navidad/Año nuevo
                seasonal_factor = 1.1
            elif month in [3, 4]:  # Primavera
                seasonal_factor = 1.0
            else:  # Resto del año
                seasonal_factor = 0.8
            
            occupancy = base_occupancy * seasonal_factor
            predictions.append(round(occupancy + np.random.normal(0, 3), 1))  # Ruido mínimo
        
        return {
            'provincia': provincia,
            'model_type': 'fallback_seasonal',
            'engine_version': 'v5.0_fallback',
            'days_ahead': days_ahead,
            'predictions': predictions,
            'dates': dates,
            'confidence_intervals': {
                'lower': [p * 0.9 for p in predictions],
                'upper': [p * 1.1 for p in predictions]
            },
            'summary': {
                'avg_occupancy': np.mean(predictions),
                'trend': 'seasonal_pattern',
                'recommendation': '🔄 Predicción de fallback - Datos estimados'
            },
            'metadata': {
                'fallback': True,
                'reason': 'Prophet model not available'
            },
            'fallback': True
        }
    
    def _analyze_trend(self, predictions: List[float]) -> str:
        """Analizar tendencia de las predicciones"""
        if not predictions or len(predictions) < 2:
            return 'stable'
        
        # Calcular tendencia simple
        trend_value = predictions[-1] - predictions[0]
        
        if trend_value > 5:
            return 'increasing'
        elif trend_value < -5:
            return 'decreasing' 
        else:
            return 'stable'
    
    def get_available_provinces(self) -> List[str]:
        """
        Obtener provincias disponibles en Prophet
        
        Returns:
            List[str]: Lista provincias disponibles
        """
        if self.prophet_engine:
            return self.prophet_engine.get_available_provinces()
        else:
            return []
    
    def get_model_stats(self) -> Dict[str, Any]:
        """
        Obtener estadísticas del engine Prophet
        
        Returns:
            Dict con estadísticas completas
        """
        if self.prophet_engine:
            prophet_stats = self.prophet_engine.get_model_stats()
            
            # Añadir información del wrapper
            prophet_stats.update({
                'engine_type': 'TUIAgent_Prophet_Wrapper',
                'engine_version': 'v5.0',
                'backend': 'Prophet',
                'compatibility': 'TUI Agent APIs',
                'migration_date': '2025-09-09'
            })
            
            return prophet_stats
        else:
            return {
                'engine_type': 'TUIAgent_Prophet_Wrapper',
                'engine_version': 'v5.0',
                'backend': 'Prophet_UNAVAILABLE',
                'total_models': 0,
                'status': 'error'
            }
    
    def health_check(self) -> Dict[str, Any]:
        """
        Verificación de salud completa del engine
        
        Returns:
            Dict con estado del sistema
        """
        try:
            # Verificar Prophet engine
            prophet_health = None
            if self.prophet_engine:
                prophet_health = self.prophet_engine.health_check()
            
            # Test de predicción
            test_province = 'Madrid'
            test_result = self.predict_demand(test_province, 30)
            
            return {
                'engine_status': 'healthy' if self.prophet_engine else 'degraded',
                'prophet_backend': prophet_health,
                'test_prediction': {
                    'province': test_province,
                    'success': 'error' not in test_result,
                    'model_type': test_result.get('model_type', 'unknown')
                },
                'available_provinces': len(self.get_available_provinces()),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'engine_status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

# Mantener alias para compatibilidad legacy
HybridEngine = TUIAgentForecastingEngine