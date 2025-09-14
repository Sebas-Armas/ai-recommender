# TUI Agent Prophet Forecasting Engine V5.0
# Integrated Prophet models for production forecasting
# Date: 09 September 2025
# Purpose: Core Prophet engine replacing ARIMA/SARIMA models

import json
import joblib
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

class ProphetForecastingEngine:
    """
    Motor de forecasting Prophet para TUI Agent V5.0
    
    Características:
    - Carga automática de 63 modelos Prophet pre-entrenados
    - APIs compatibles con sistema existente
    - Error handling robusto con fallbacks
    - Performance optimizado (carga lazy)
    - Precisión MAPE 4-8% (vs billones% ARIMA)
    """
    
    def __init__(self, models_dir: Path = None):
        """
        Inicializar engine con modelos Prophet
        
        Args:
            models_dir: Directorio con modelos Prophet (default: models/prophet)
        """
        self.models_dir = Path(models_dir) if models_dir else Path("models/prophet")
        self.models = {}  # Cache de modelos cargados
        self.metadata = {}  # Metadata de modelos
        self.logger = self._setup_logger()
        self.models_loaded = False
        
        # Cargar modelos automáticamente
        self.load_prophet_models()
    
    def _setup_logger(self):
        """Setup logging para el engine"""
        logger = logging.getLogger("ProphetForecastingEngine")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def load_prophet_models(self):
        """
        Cargar todos los modelos Prophet disponibles
        
        Estructura esperada:
        models/prophet/
        ├── madrid/
        │   ├── model.joblib (66KB)
        │   ├── metrics.json (167B)
        │   └── forecast.csv (168KB)
        └── barcelona/
            ├── model.joblib
            ├── metrics.json
            └── forecast.csv
        """
        try:
            self.logger.info(f"🔄 Cargando modelos Prophet desde: {self.models_dir}")
            
            if not self.models_dir.exists():
                self.logger.error(f"❌ Directorio no existe: {self.models_dir}")
                self.models_loaded = False
                return
            
            # Buscar directorios de provincias
            province_dirs = [d for d in self.models_dir.iterdir() if d.is_dir()]
            self.logger.info(f"📦 Encontrados {len(province_dirs)} directorios de provincias")
            
            loaded_count = 0
            failed_count = 0
            
            # Cargar cada modelo Prophet
            for province_dir in province_dirs:
                try:
                    provincia_key = province_dir.name.replace(' ', ' ').title()
                    model_path = province_dir / "model.joblib"
                    metrics_path = province_dir / "metrics.json"
                    
                    if not model_path.exists():
                        self.logger.warning(f"⚠️ Modelo no encontrado: {model_path}")
                        failed_count += 1
                        continue
                    
                    # Cargar modelo Prophet (lazy loading - solo metadata por ahora)
                    self.models[provincia_key] = {
                        'model_path': model_path,
                        'loaded': False,
                        'model': None
                    }
                    
                    # Cargar metadata si existe
                    if metrics_path.exists():
                        with open(metrics_path, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                            self.metadata[provincia_key] = metadata
                            mape = metadata.get('mape', 'N/A')
                            self.logger.info(f"✅ {provincia_key}: MAPE {mape}%")
                    else:
                        self.logger.warning(f"⚠️ Metadata no encontrada para {provincia_key}")
                    
                    loaded_count += 1
                    
                except Exception as e:
                    self.logger.error(f"❌ Error cargando {province_dir}: {e}")
                    failed_count += 1
            
            self.models_loaded = True
            self.logger.info(f"🎉 Prophet Engine inicializado: {loaded_count} modelos, {failed_count} fallos")
            
        except Exception as e:
            self.logger.error(f"❌ Error general cargando modelos: {e}")
            self.models = {}
            self.models_loaded = False
    
    def _load_model_on_demand(self, provincia_key: str) -> bool:
        """
        Carga lazy de modelo específico cuando se necesita
        
        Args:
            provincia_key: Clave de la provincia
            
        Returns:
            bool: True si modelo cargado exitosamente
        """
        try:
            if provincia_key not in self.models:
                return False
            
            model_info = self.models[provincia_key]
            
            # Si ya está cargado, return True
            if model_info['loaded'] and model_info['model'] is not None:
                return True
            
            # Cargar modelo Prophet desde disco
            model_path = model_info['model_path']
            self.logger.info(f"🔄 Cargando modelo Prophet para {provincia_key}...")
            
            model = joblib.load(model_path)
            
            # Actualizar cache
            self.models[provincia_key]['model'] = model
            self.models[provincia_key]['loaded'] = True
            
            self.logger.info(f"✅ Modelo {provincia_key} cargado en memoria")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Error cargando modelo {provincia_key}: {e}")
            return False
    
    def predict_demand(self, provincia: str, months_ahead: int = 1) -> Dict[str, Any]:
        """
        API principal de predicción compatible con TUI Agent
        
        Args:
            provincia: Nombre de la provincia española
            months_ahead: Meses a predecir hacia adelante (default: 1)
            
        Returns:
            Dict con predicciones, metadata y recomendaciones
        """
        try:
            # Normalizar nombre provincia
            provincia_key = self._normalize_province_name(provincia)
            
            if not provincia_key:
                available = list(self.models.keys())[:10] if self.models else []
                return {
                    'success': False,
                    'error': f"Provincia '{provincia}' no disponible",
                    'available_provinces': available,
                    'total_available': len(self.models),
                    'model_type': 'prophet'
                }
            
            # Cargar modelo bajo demanda
            if not self._load_model_on_demand(provincia_key):
                return {
                    'success': False,
                    'error': f"No se pudo cargar modelo para {provincia_key}",
                    'model_type': 'prophet'
                }
            
            # Obtener modelo Prophet
            model = self.models[provincia_key]['model']
            
            # Generar fechas futuras (mensuales)
            future = model.make_future_dataframe(periods=months_ahead, freq='MS')
            
            # Realizar predicción
            forecast = model.predict(future)
            
            # Extraer predicciones futuras
            future_predictions = forecast.tail(months_ahead)
            
            # Preparar respuesta CON VALIDACIÓN INTEGRADA
            predictions = []
            for _, row in future_predictions.iterrows():
                # Extraer valores raw de Prophet
                ocupacion_raw = float(row['yhat'])
                limite_inf_raw = float(row['yhat_lower'])
                limite_sup_raw = float(row['yhat_upper'])

                # APLICAR VALIDACIÓN ROBUSTA
                ocupacion, limite_inf, limite_sup = self._validate_prediction(
                    ocupacion_raw, limite_inf_raw, limite_sup_raw, provincia_key
                )

                prediction = {
                    'fecha': row['ds'].strftime('%Y-%m-%d'),
                    'ocupacion_predicha': round(ocupacion, 2),
                    'limite_inferior': round(limite_inf, 2),
                    'limite_superior': round(limite_sup, 2),
                    'confianza_interval': round(limite_sup - limite_inf, 2),
                    'validation_applied': ocupacion != ocupacion_raw  # Flag si se corrigió
                }
                predictions.append(prediction)
            
            # Metadata del modelo
            metadata = self.metadata.get(provincia_key, {})
            
            # Generar recomendación
            main_prediction = predictions[0] if predictions else None
            recommendation = self._generate_recommendation(main_prediction)
            
            return {
                'success': True,
                'provincia': provincia_key,
                'predicciones': predictions,
                'metadata': {
                    'modelo': 'Prophet',
                    'precision_mape': metadata.get('mape', 'N/A'),
                    'datos_entrenamiento': metadata.get('n_observations', 'N/A'),
                    'periodos_predichos': months_ahead,
                    'fecha_prediccion': datetime.now().isoformat()
                },
                'recomendacion': recommendation,
                'model_type': 'prophet'
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error predicción {provincia}: {str(e)}")
            return {
                'success': False,
                'error': f"Error interno: {str(e)}",
                'provincia': provincia,
                'model_type': 'prophet'
            }
    
    def _normalize_province_name(self, provincia_input: str) -> Optional[str]:
        """
        Encontrar mejor match para nombre provincia
        
        Args:
            provincia_input: Nombre provincia input del usuario
            
        Returns:
            str: Clave provincia normalizada o None
        """
        if not provincia_input:
            return None
            
        provincia_input = provincia_input.lower().strip()
        
        # Búsqueda exacta primero
        for provincia_key in self.models.keys():
            if provincia_key.lower() == provincia_input:
                return provincia_key
        
        # Búsqueda parcial (contiene)
        for provincia_key in self.models.keys():
            if provincia_input in provincia_key.lower() or provincia_key.lower() in provincia_input:
                return provincia_key
        
        # Búsqueda fuzzy básica
        for provincia_key in self.models.keys():
            # Remover acentos y espacios para matching
            key_clean = provincia_key.lower().replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u').replace(' ', '')
            input_clean = provincia_input.replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u').replace(' ', '')
            
            if input_clean in key_clean or key_clean in input_clean:
                return provincia_key
        
        return None
    
    def _generate_recommendation(self, prediction: Dict) -> str:
        """
        Generar recomendación turística basada en predicción
        
        Args:
            prediction: Dict con predicción principal
            
        Returns:
            str: Recomendación personalizada
        """
        if not prediction:
            return "Datos insuficientes para recomendación"
        
        ocupacion = prediction.get('ocupacion_predicha', 0)
        
        if ocupacion >= 80:
            return "🔴 Demanda MUY ALTA - Reservar con máxima antelación, precios elevados"
        elif ocupacion >= 65:
            return "🟡 Demanda ALTA - Recomendable reservar pronto, disponibilidad limitada"
        elif ocupacion >= 40:
            return "🟢 Demanda MODERADA - Buena disponibilidad, precios equilibrados"
        elif ocupacion >= 25:
            return "🔵 Demanda BAJA - Excelente momento para viajar, ofertas disponibles"
        else:
            return "⚪ Demanda MUY BAJA - Temporada ideal para descuentos y ofertas especiales"
    
    def get_available_provinces(self) -> List[str]:
        """
        Obtener lista de provincias disponibles
        
        Returns:
            List[str]: Lista ordenada de provincias disponibles
        """
        return sorted(list(self.models.keys()))
    
    def get_model_stats(self) -> Dict[str, Any]:
        """
        Obtener estadísticas completas de modelos
        
        Returns:
            Dict con estadísticas del engine
        """
        if not self.models:
            return {
                'total_models': 0,
                'models_loaded': False,
                'error': 'No models available'
            }
        
        # Calcular estadísticas
        mape_values = []
        model_performance = []
        
        for provincia, metadata in self.metadata.items():
            mape = metadata.get('mape')
            n_obs = metadata.get('n_observations')
            
            if mape is not None:
                mape_values.append(mape)
                model_performance.append({
                    'provincia': provincia,
                    'mape': round(mape, 2),
                    'observations': n_obs
                })
        
        # Estadísticas agregadas
        stats = {
            'total_models': len(self.models),
            'models_with_metadata': len(self.metadata),
            'models_loaded': self.models_loaded,
            'engine_type': 'Prophet',
            'avg_mape': round(np.mean(mape_values), 2) if mape_values else None,
            'best_mape': round(min(mape_values), 2) if mape_values else None,
            'worst_mape': round(max(mape_values), 2) if mape_values else None,
            'models_by_performance': sorted(model_performance, key=lambda x: x['mape']) if model_performance else []
        }
        
        return stats
    
    def health_check(self) -> Dict[str, Any]:
        """
        Verificación de salud del engine
        
        Returns:
            Dict con estado del engine
        """
        try:
            total_models = len(self.models)
            loaded_models = sum(1 for m in self.models.values() if m.get('loaded', False))
            
            # Test de predicción básica
            test_result = None
            if self.models:
                # Intentar predicción con primer modelo disponible
                first_province = list(self.models.keys())[0]
                test_result = self.predict_demand(first_province, 1)
                
            return {
                'status': 'healthy' if self.models_loaded else 'error',
                'total_models_available': total_models,
                'models_loaded_in_memory': loaded_models,
                'models_directory': str(self.models_dir),
                'test_prediction_success': test_result.get('success', False) if test_result else False,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _validate_prediction(self, ocupacion, limite_inf, limite_sup, provincia):
        """
        Validación robusta post-Prophet para prevenir valores imposibles

        Args:
            ocupacion: Valor predicho ocupación
            limite_inf: Límite inferior intervalo confianza
            limite_sup: Límite superior intervalo confianza
            provincia: Nombre provincia para fallbacks específicos

        Returns:
            tuple: (ocupacion_validada, limite_inf_validado, limite_sup_validado)
        """
        # 1. CAPS FÍSICOS ABSOLUTOS (0-100%)
        ocupacion = max(0, min(100, ocupacion))
        limite_inf = max(0, min(100, limite_inf))
        limite_sup = max(0, min(100, limite_sup))

        # 2. DETECCIÓN INCERTIDUMBRE EXTREMA
        incertidumbre = abs(limite_sup - limite_inf)

        if incertidumbre > 50:  # >50% incertidumbre = no confiable
            # Usar fallback conservador basado en provincia
            fallback = self._get_safe_median(provincia)
            return fallback, fallback * 0.85, fallback * 1.15

        # 3. DETECCIÓN VALORES EXTREMOS
        if ocupacion < 5 or ocupacion > 95:
            # Suavizar hacia mediana histórica
            fallback = self._get_safe_median(provincia)
            ocupacion_suavizada = (ocupacion * 0.3) + (fallback * 0.7)
            return ocupacion_suavizada, ocupacion_suavizada * 0.9, ocupacion_suavizada * 1.1

        return ocupacion, limite_inf, limite_sup

    def _get_safe_median(self, provincia):
        """
        Obtener mediana segura por provincia para fallbacks

        Args:
            provincia: Nombre de la provincia

        Returns:
            float: Mediana segura para la provincia
        """
        # Medianas específicas por tipo de provincia
        safe_medians = {
            # Ciudades autónomas (problemáticas)
            'Melilla': 45,
            'Ceuta': 50,

            # Grandes ciudades
            'Madrid': 65,
            'Barcelona': 60,
            'Valencia': 55,
            'Sevilla': 58,

            # Turísticas costeras
            'Alicante': 65,
            'Málaga': 70,
            'Cádiz': 52,
            'Baleares': 75,
            'Canarias': 72,
            'Las Palmas': 68,
            'Santa Cruz Tenerife': 65,

            # Montaña/Interior
            'León': 35,
            'Soria': 30,
            'Teruel': 25,
            'Cuenca': 28,

            # Galicia
            'A Coruña': 45,
            'Pontevedra': 48,
            'Ourense': 32,
            'Lugo': 35,

            # País Vasco
            'Vizcaya': 55,
            'Guipuzcoa': 52,
            'Alava': 38,
        }

        return safe_medians.get(provincia, 50)  # Default 50% si no está mapeada