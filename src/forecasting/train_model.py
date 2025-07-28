"""
Script para entrenar el modelo de forecasting
"""

import sys
import os
import logging
from pathlib import Path

# Aadir el directorio src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from .prophet_model import TourismDemandForecaster
from config.settings import settings

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Script principal de entrenamiento"""
    
    print("TUI Forecasting - Entrenamiento de Modelos")
    print("=" * 50)
    
    try:
        # Crear instancia del forecaster
        forecaster = TourismDemandForecaster()
        
        # Paso 1: Preparar datos
        print(" Paso 1: Preparando datos...")
        if not forecaster.prepare_data():
            print(" Error preparando datos")
            return False
        
        print(f" Datos preparados:")
        print(f"   - Serie temporal general: {len(forecaster.demand_data)} puntos")
        print(f"   - Destinos disponibles: {len(forecaster.destination_data)}")
        
        # Mostrar informacin de destinos
        for dest, data in forecaster.destination_data.items():
            print(f"      {dest}: {len(data)} puntos temporales")
        
        # Paso 2: Entrenar modelo general
        print("\n Paso 2: Entrenando modelo general...")
        if not forecaster.train_general_model():
            print(" Error entrenando modelo general")
            return False
        
        print(" Modelo general entrenado")
        
        # Paso 3: Entrenar modelos por destino
        print("\n Paso 3: Entrenando modelos por destino...")
        if not forecaster.train_destination_models():
            print(" Error entrenando modelos por destino")
            return False
        
        print(f" Modelos por destino entrenados: {len(forecaster.destination_models)}")
        
        # Paso 4: Evaluar modelos
        print("\n Paso 4: Evaluando rendimiento...")
        
        # Evaluar modelo general
        general_metrics = forecaster.evaluate_model()
        if general_metrics:
            print(f" Modelo general - MAPE: {general_metrics['mape']:.3f}, MAE: {general_metrics['mae']:.2f}")
        
        # Evaluar modelos por destino (solo algunos para no tardar mucho)
        dest_metrics = {}
        sample_destinations = list(forecaster.destination_models.keys())[:3]
        
        for dest in sample_destinations:
            metrics = forecaster.evaluate_model(dest)
            if metrics:
                dest_metrics[dest] = metrics
                print(f" {dest} - MAPE: {metrics['mape']:.3f}, MAE: {metrics['mae']:.2f}")
        
        # Paso 5: Guardar modelos
        print("\n Paso 5: Guardando modelos...")
        if not forecaster.save_models():
            print(" Error guardando modelos")
            return False
        
        print(" Modelos guardados exitosamente")
        
        # Paso 6: Prueba rpida de prediccin
        print("\n Paso 6: Prueba de prediccin...")
        
        # Prediccin general
        general_forecast = forecaster.predict_demand(days_ahead=7)
        if not general_forecast.empty:
            avg_demand = general_forecast['yhat'].mean()
            max_demand_date = general_forecast.loc[general_forecast['yhat'].idxmax(), 'ds'].date()
            print(f" Prediccin general - Demanda promedio prximos 7 das: {avg_demand:.1f}")
            print(f"   - Da de mayor demanda: {max_demand_date}")
        
        # Prediccin por destino (primer destino disponible)
        if forecaster.destination_models:
            first_dest = list(forecaster.destination_models.keys())[0]
            dest_forecast = forecaster.predict_demand(destination=first_dest, days_ahead=7)
            if not dest_forecast.empty:
                avg_demand = dest_forecast['yhat'].mean()
                print(f" Prediccin {first_dest} - Demanda promedio: {avg_demand:.1f}")
        
        print("\n" + "=" * 50)
        print(" ENTRENAMIENTO COMPLETADO EXITOSAMENTE")
        print("=" * 50)
        print()
        print(" Resumen:")
        print(f"    Modelo general: {' Entrenado' if forecaster.model else ' Error'}")
        print(f"    Modelos destino: {len(forecaster.destination_models)} entrenados")
        print(f"    Ubicacin modelos: {settings.MODELS_DIR}")
        print()
        print(" Siguiente paso: Ejecutar API con 'python src/forecasting/api.py'")
        
        return True
        
    except Exception as e:
        logger.error(f"Error en entrenamiento: {e}")
        print(f" Error crtico: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)