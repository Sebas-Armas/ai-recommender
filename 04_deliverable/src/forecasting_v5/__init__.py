# TUI Agent V5 Forecasting Module
# Migrated from ai-recommender team notebook v3.0
# Date: 04 September 2025

from .hybrid_engine import TUIAgentForecastingEngine
from .data_connector import MongoDataConnector

# Optional imports (require additional dependencies)
try:
    from .arima_sarima_trainer import ARIMASARIMATrainer
    _ARIMA_AVAILABLE = True
except ImportError:
    ARIMASARIMATrainer = None
    _ARIMA_AVAILABLE = False

try:
    from .model_evaluator import ModelPerformanceEvaluator
    _EVALUATOR_AVAILABLE = True
except ImportError:
    ModelPerformanceEvaluator = None
    _EVALUATOR_AVAILABLE = False

__version__ = "5.0.0"
__author__ = "TUI Agent Team"

__all__ = [
    "TUIAgentForecastingEngine",
    "MongoDataConnector"
]

# Add optional components to __all__ if available
if _ARIMA_AVAILABLE:
    __all__.append("ARIMASARIMATrainer")

if _EVALUATOR_AVAILABLE:
    __all__.append("ModelPerformanceEvaluator")