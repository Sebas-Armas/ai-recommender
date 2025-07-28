"""
Modelo Prophet para prediccin de demanda turstica
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path
import pickle
from datetime import datetime, timedelta

try:
    from prophet import Prophet
    from prophet.diagnostics import cross_validation, performance_metrics
except ImportError:
    Prophet = None
    logger.warning("Prophet no disponible. Instalar con: pip install prophet")

from config.settings import settings
from data_management.data_processor import DataProcessor

logger = logging.getLogger(__name__)

class TourismDemandForecaster:
    """Modelo Prophet para prediccin de demanda turstica"""
    
    def __init__(self):
        if Prophet is None:
            raise ImportError("Prophet no est instalado. Instalar con: pip install prophet")
        
        self.model = None
        self.destination_models = {}
        self.data_processor = DataProcessor()
        self.model_path = settings.MODELS_DIR
        
        # Configuracin del modelo Prophet
        self.prophet_config = {
            'daily_seasonality': True,
            'weekly_seasonality': True,
            'yearly_seasonality': True,
            'seasonality_mode': 'multiplicative',  # Para turismo, efectos multiplicativos
            'interval_width': 0.8,  # Intervalo de confianza al 80%
            'changepoint_prior_scale': 0.05,  # Sensibilidad a cambios de tendencia
        }
    
    def prepare_data(self) -> bool:
        """Prepara los datos para entrenamiento"""
        try:
            logger.info("Preparando datos para forecasting...")
            
            # Cargar datasets
            if not self.data_processor.load_all_datasets():
                return False
            
            # Crear series temporales
            self.demand_data = self.data_processor.create_demand_timeseries()
            self.destination_data = self.data_processor.create_destination_demand()
            
            logger.info(f"Datos preparados: {len(self.demand_data)} puntos temporales generales")
            logger.info(f"Destinos disponibles: {list(self.destination_data.keys())}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error preparando datos: {e}")
            return False
    
    def add_custom_seasonality(self, model: Prophet, name: str, period: float, fourier_order: int = 3):
        """Aade estacionalidades personalizadas para turismo"""
        model.add_seasonality(name=name, period=period, fourier_order=fourier_order)
    
    def add_holiday_effects(self, model: Prophet):
        """Aade efectos de das festivos espaoles"""
        # Crear dataframe de holidays espaoles (simplificado)
        holidays = pd.DataFrame({
            'holiday': [
                'Navidad', 'Ao Nuevo', 'Reyes', 'Semana Santa',
                'Da del Trabajo', 'Asuncin', 'Da de la Hispanidad',
                'Todos los Santos', 'Constitucin', 'Inmaculada'
            ],
            'ds': [
                '2022-12-25', '2023-01-01', '2023-01-06', '2023-04-09',
                '2023-05-01', '2023-08-15', '2023-10-12',
                '2023-11-01', '2023-12-06', '2023-12-08'
            ]
        })
        
        holidays['ds'] = pd.to_datetime(holidays['ds'])
        
        # Aadir holidays de mltiples aos
        all_holidays = []
        for year in range(2022, 2026):
            year_holidays = holidays.copy()
            year_holidays['ds'] = year_holidays['ds'].apply(
                lambda x: x.replace(year=year)
            )
            all_holidays.append(year_holidays)
        
        final_holidays = pd.concat(all_holidays, ignore_index=True)
        return final_holidays
    
    def create_regressors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crea regresores adicionales para el modelo"""
        df = df.copy()
        
        # Regresores temporales
        df['month'] = df['ds'].dt.month
        df['quarter'] = df['ds'].dt.quarter
        df['is_weekend'] = df['ds'].dt.dayofweek.isin([5, 6]).astype(int)
        df['day_of_year'] = df['ds'].dt.dayofyear
        
        # Regresores estacionales especficos
        df['is_summer'] = df['month'].isin([6, 7, 8]).astype(int)
        df['is_winter'] = df['month'].isin([12, 1, 2]).astype(int)
        df['is_peak_season'] = df['month'].isin([7, 8, 12]).astype(int)
        
        # Regresores de vacaciones escolares (aproximadas)
        df['is_school_holidays'] = df['month'].isin([7, 8, 12]).astype(int)
        
        return df
    
    def train_general_model(self) -> bool:
        """Entrena el modelo general de demanda"""
        try:
            logger.info("Entrenando modelo general de demanda...")
            
            # Preparar datos
            train_data = self.demand_data.copy()
            train_data = self.create_regressors(train_data)
            
            # Configurar modelo
            self.model = Prophet(**self.prophet_config)
            
            # Aadir holidays
            holidays = self.add_holiday_effects(self.model)
            self.model.holidays = holidays
            
            # Aadir estacionalidades personalizadas
            self.add_custom_seasonality(self.model, 'monthly', 30.5, 5)
            self.add_custom_seasonality(self.model, 'quarterly', 91.25, 4)
            
            # Aadir regresores
            for col in ['is_weekend', 'is_summer', 'is_winter', 'is_peak_season', 'is_school_holidays']:
                self.model.add_regressor(col)
            
            # Entrenar
            self.model.fit(train_data)
            
            logger.info("Modelo general entrenado exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error entrenando modelo general: {e}")
            return False
    
    def train_destination_models(self) -> bool:
        """Entrena modelos especficos por destino"""
        try:
            logger.info("Entrenando modelos por destino...")
            
            for destination, data in self.destination_data.items():
                if len(data) < 30:  # Mnimo de datos para entrenar
                    logger.warning(f"Datos insuficientes para {destination}: {len(data)} puntos")
                    continue
                
                logger.info(f"Entrenando modelo para {destination}...")
                
                # Preparar datos especficos del destino
                dest_data = self.create_regressors(data)
                
                # Configurar modelo especfico
                dest_model = Prophet(**self.prophet_config)
                
                # Holidays
                holidays = self.add_holiday_effects(dest_model)
                dest_model.holidays = holidays
                
                # Estacionalidades
                self.add_custom_seasonality(dest_model, 'monthly', 30.5, 4)
                
                # Regresores
                for col in ['is_weekend', 'is_summer', 'is_peak_season']:
                    dest_model.add_regressor(col)
                
                # Entrenar
                dest_model.fit(dest_data)
                self.destination_models[destination] = dest_model
                
            logger.info(f"Modelos por destino entrenados: {len(self.destination_models)}")
            return True
            
        except Exception as e:
            logger.error(f"Error entrenando modelos por destino: {e}")
            return False
    
    def predict_demand(self, 
                      destination: Optional[str] = None, 
                      days_ahead: int = 30,
                      include_history: bool = False) -> pd.DataFrame:
        """Predice demanda futura"""
        try:
            # Seleccionar modelo
            if destination and destination in self.destination_models:
                model = self.destination_models[destination]
                logger.info(f"Usando modelo especfico para {destination}")
            else:
                model = self.model
                logger.info("Usando modelo general")
            
            if model is None:
                raise ValueError("Modelo no entrenado")
            
            # Crear fechas futuras
            future = model.make_future_dataframe(periods=days_ahead, freq='D', include_history=include_history)
            future = self.create_regressors(future)
            
            # Predecir
            forecast = model.predict(future)
            
            # Seleccionar columnas relevantes
            result_cols = ['ds', 'yhat', 'yhat_lower', 'yhat_upper', 'trend']
            
            # Aadir componentes si existen
            available_components = [col for col in forecast.columns if col in [
                'weekly', 'yearly', 'monthly', 'quarterly', 'holidays'
            ]]
            result_cols.extend(available_components)
            
            result = forecast[result_cols].copy()
            
            # Asegurar valores no negativos
            for col in ['yhat', 'yhat_lower', 'yhat_upper']:
                result[col] = result[col].clip(lower=0)
            
            # Aadir metadatos
            result['destination'] = destination or 'General'
            result['model_type'] = 'Specific' if destination else 'General'
            
            return result
            
        except Exception as e:
            logger.error(f"Error prediciendo demanda: {e}")
            return pd.DataFrame()
    
    def evaluate_model(self, destination: Optional[str] = None) -> Dict:
        """Evala el rendimiento del modelo"""
        try:
            model = self.destination_models.get(destination) or self.model
            if model is None:
                return {}
            
            logger.info(f"Evaluando modelo {'para ' + destination if destination else 'general'}...")
            
            # Cross validation
            df_cv = cross_validation(
                model, 
                initial='365 days', 
                period='90 days', 
                horizon='30 days',
                parallel='processes'
            )
            
            # Mtricas
            df_performance = performance_metrics(df_cv)
            
            # Resumir mtricas
            metrics = {
                'mape': df_performance['mape'].mean(),
                'mae': df_performance['mae'].mean(),
                'rmse': df_performance['rmse'].mean(),
                'coverage': df_performance['coverage'].mean(),
                'destination': destination or 'General'
            }
            
            logger.info(f"Mtricas {destination or 'generales'}: MAPE={metrics['mape']:.3f}, MAE={metrics['mae']:.2f}")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error evaluando modelo: {e}")
            return {}
    
    def get_demand_level(self, predicted_value: float, historical_data: pd.DataFrame) -> str:
        """Clasifica el nivel de demanda basado en histrico"""
        if len(historical_data) == 0:
            return "Medio"
        
        percentiles = historical_data['y'].quantile([0.33, 0.67])
        
        if predicted_value <= percentiles.iloc[0]:
            return "Bajo"
        elif predicted_value <= percentiles.iloc[1]:
            return "Medio"
        else:
            return "Alto"
    
    def save_models(self) -> bool:
        """Guarda los modelos entrenados"""
        try:
            self.model_path.mkdir(parents=True, exist_ok=True)
            
            # Guardar modelo general
            if self.model:
                with open(self.model_path / "prophet_general_model.pkl", 'wb') as f:
                    pickle.dump(self.model, f)
            
            # Guardar modelos por destino
            for dest, model in self.destination_models.items():
                safe_name = dest.replace(" ", "_").replace("/", "_")
                with open(self.model_path / f"prophet_{safe_name}_model.pkl", 'wb') as f:
                    pickle.dump(model, f)
            
            logger.info("Modelos guardados exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando modelos: {e}")
            return False
    
    def load_models(self) -> bool:
        """Carga los modelos guardados"""
        try:
            # Cargar modelo general
            general_path = self.model_path / "prophet_general_model.pkl"
            if general_path.exists():
                with open(general_path, 'rb') as f:
                    self.model = pickle.load(f)
                logger.info("Modelo general cargado")
            
            # Cargar modelos por destino
            for model_file in self.model_path.glob("prophet_*_model.pkl"):
                if "general" not in model_file.name:
                    dest_name = model_file.stem.replace("prophet_", "").replace("_model", "").replace("_", " ")
                    with open(model_file, 'rb') as f:
                        self.destination_models[dest_name] = pickle.load(f)
            
            logger.info(f"Modelos cargados: general + {len(self.destination_models)} destinos")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando modelos: {e}")
            return False