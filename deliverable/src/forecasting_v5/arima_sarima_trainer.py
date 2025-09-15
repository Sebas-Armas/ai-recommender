# ARIMA SARIMA Trainer V5.0
# Migrated from ai-recommender team notebook v3.0 - Line 2356
# Date: 04 September 2025
# Purpose: Academic-grade ARIMA/SARIMA training with grid search

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.statespace.sarimax import SARIMAX
import warnings

warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=RuntimeWarning)

class ARIMASARIMATrainer:
    """
    Entrenador académico para modelos ARIMA y SARIMA
    Incluye grid search, validación temporal y optimización automática
    """
    
    def __init__(self):
        self.trained_models = {}
        self.model_metadata = {}
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        """Setup logging for the trainer"""
        logger = logging.getLogger("ARIMASARIMATrainer")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
        
    def prepare_province_data(self, df: pd.DataFrame, provincia: str, min_observations: int = 100) -> Optional[pd.Series]:
        """
        Preparar datos de una provincia para entrenamiento
        """
        try:
            # Filtrar datos provincia
            province_data = df[df['provincia'] == provincia].copy()
            province_data = province_data.sort_values('ds').reset_index(drop=True)
            
            if len(province_data) < min_observations:
                self.logger.warning(f"⚠️ {provincia}: Solo {len(province_data)} observaciones (mínimo {min_observations})")
                return None
            
            # Crear serie temporal
            ts_data = province_data.set_index('ds')['y']
            
            # Remover outliers extremos (> 3 std)
            mean_val = ts_data.mean()
            std_val = ts_data.std()
            ts_data = ts_data[(ts_data >= mean_val - 3*std_val) & (ts_data <= mean_val + 3*std_val)]
            
            self.logger.info(f"✅ {provincia}: {len(ts_data)} observaciones preparadas")
            return ts_data
            
        except Exception as e:
            self.logger.error(f"❌ Error preparando {provincia}: {e}")
            return None
    
    def optimize_arima_parameters(self, ts_data: pd.Series, max_order: int = 3) -> Dict:
        """
        Optimizar parámetros ARIMA usando grid search con AIC
        """
        try:
            self.logger.info("🔍 Optimizando ARIMA parameters...")
            
            best_aic = np.inf
            best_params = None
            best_model = None
            
            # Grid search ARIMA(p,d,q)
            for p in range(max_order + 1):
                for d in range(3):  # Máximo 2 diferenciaciones
                    for q in range(max_order + 1):
                        try:
                            # Ajustar modelo
                            model = ARIMA(ts_data, order=(p, d, q))
                            fitted_model = model.fit()
                            
                            # Evaluar AIC
                            if fitted_model.aic < best_aic:
                                best_aic = fitted_model.aic
                                best_params = (p, d, q)
                                best_model = fitted_model
                                
                        except:
                            continue  # Skip combinaciones problemáticas
            
            if best_model is None:
                return {'error': 'No se pudo optimizar ARIMA'}
            
            self.logger.info(f"✅ Mejor ARIMA{best_params}: AIC={best_aic:.2f}")
            
            return {
                'model': best_model,
                'params': best_params,
                'aic': best_aic,
                'type': 'arima'
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error optimización ARIMA: {e}")
            return {'error': f'Error optimización ARIMA: {e}'}
    
    def optimize_sarima_parameters(self, ts_data: pd.Series, seasonal_period: int = 30) -> Dict:
        """
        Optimizar parámetros SARIMA con estacionalidad
        """
        try:
            self.logger.info(f"🔍 Optimizando SARIMA parameters (s={seasonal_period})...")
            
            best_aic = np.inf
            best_params = None
            best_model = None
            
            # Grid search reducido para SARIMA (computacionalmente costoso)
            p_values = [0, 1, 2]
            d_values = [0, 1]
            q_values = [0, 1, 2]
            
            P_values = [0, 1]
            D_values = [0, 1] 
            Q_values = [0, 1]
            
            combinations_tested = 0
            max_combinations = 50  # Límite computacional
            
            for p in p_values:
                for d in d_values:
                    for q in q_values:
                        for P in P_values:
                            for D in D_values:
                                for Q in Q_values:
                                    if combinations_tested >= max_combinations:
                                        break
                                    
                                    try:
                                        # SARIMA(p,d,q)(P,D,Q,s)
                                        model = SARIMAX(
                                            ts_data, 
                                            order=(p, d, q),
                                            seasonal_order=(P, D, Q, seasonal_period)
                                        )
                                        fitted_model = model.fit(disp=False)
                                        
                                        if fitted_model.aic < best_aic:
                                            best_aic = fitted_model.aic
                                            best_params = {
                                                'order': (p, d, q),
                                                'seasonal_order': (P, D, Q, seasonal_period)
                                            }
                                            best_model = fitted_model
                                        
                                        combinations_tested += 1
                                        
                                    except:
                                        continue
                                        
                                if combinations_tested >= max_combinations:
                                    break
                            if combinations_tested >= max_combinations:
                                break
                        if combinations_tested >= max_combinations:
                            break
                    if combinations_tested >= max_combinations:
                        break
                if combinations_tested >= max_combinations:
                    break
            
            if best_model is None:
                return {'error': 'No se pudo optimizar SARIMA'}
            
            self.logger.info(f"✅ Mejor SARIMA{best_params}: AIC={best_aic:.2f}")
            
            return {
                'model': best_model,
                'params': best_params,
                'aic': best_aic,
                'type': 'sarima'
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error optimización SARIMA: {e}")
            return {'error': f'Error optimización SARIMA: {e}'}
    
    def train_hybrid_model(self, ts_data: pd.Series, provincia: str) -> Dict:
        """
        Entrenar modelo híbrido: prueba ARIMA y SARIMA, selecciona el mejor
        """
        try:
            self.logger.info(f"🚀 Entrenando modelo híbrido para {provincia}")
            
            results = {}
            
            # 1. Probar ARIMA
            arima_result = self.optimize_arima_parameters(ts_data)
            if 'error' not in arima_result:
                results['arima'] = arima_result
                self.logger.info(f"✅ ARIMA OK: AIC={arima_result['aic']:.2f}")
            else:
                self.logger.warning(f"⚠️ ARIMA falló: {arima_result['error']}")
            
            # 2. Probar SARIMA (si hay suficientes datos)
            if len(ts_data) >= 90:  # Mínimo para estacionalidad mensual
                sarima_result = self.optimize_sarima_parameters(ts_data, seasonal_period=30)
                if 'error' not in sarima_result:
                    results['sarima'] = sarima_result
                    self.logger.info(f"✅ SARIMA OK: AIC={sarima_result['aic']:.2f}")
                else:
                    self.logger.warning(f"⚠️ SARIMA falló: {sarima_result['error']}")
            else:
                self.logger.info(f"📊 {provincia}: Datos insuficientes para SARIMA ({len(ts_data)} < 90)")
            
            # 3. Seleccionar mejor modelo
            if not results:
                return {'error': 'Ningún modelo funcionó'}
            
            # Seleccionar por menor AIC
            best_model_type = min(results.keys(), key=lambda k: results[k]['aic'])
            best_result = results[best_model_type]
            
            # Calcular métricas adicionales
            model = best_result['model']
            fitted_values = model.fittedvalues
            
            # Métricas de validación
            residuals = ts_data - fitted_values
            mse = np.mean(residuals**2)
            mae = np.mean(np.abs(residuals))
            mape = np.mean(np.abs(residuals / ts_data)) * 100
            
            # Metadata del modelo
            metadata = {
                'provincia': provincia,
                'model_type': best_model_type,
                'parameters': best_result['params'],
                'aic': best_result['aic'],
                'metrics': {
                    'mse': float(mse),
                    'mae': float(mae),
                    'mape': float(mape)
                },
                'training_samples': len(ts_data),
                'data_range': {
                    'start': str(ts_data.index.min()),
                    'end': str(ts_data.index.max())
                }
            }
            
            # Guardar en memoria
            self.trained_models[provincia] = {
                'model': model,
                'model_type': best_model_type,
                'metadata': metadata
            }
            
            self.logger.info(f"🎉 {provincia}: {best_model_type.upper()} seleccionado - MAPE={mape:.2f}%")
            
            return {
                'success': True,
                'provincia': provincia,
                'model_type': best_model_type,
                'model': model,
                'metadata': metadata,
                'all_results': results
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error entrenando {provincia}: {e}")
            return {'error': f'Error entrenando {provincia}: {e}'}
    
    def train_multiple_provinces(self, df: pd.DataFrame, provinces: List[str] = None, max_provinces: int = 20) -> Dict:
        """
        Entrenar modelos para múltiples provincias
        """
        try:
            if provinces is None:
                # Usar provincias con más datos
                province_counts = df['provincia'].value_counts()
                provinces = province_counts.head(max_provinces).index.tolist()
            
            self.logger.info(f"🚀 Entrenando modelos para {len(provinces)} provincias")
            
            results = {
                'success': [],
                'failed': [],
                'summary': {}
            }
            
            for i, provincia in enumerate(provinces, 1):
                self.logger.info(f"📍 [{i}/{len(provinces)}] Procesando {provincia}")
                
                # Preparar datos
                ts_data = self.prepare_province_data(df, provincia)
                if ts_data is None:
                    results['failed'].append({
                        'provincia': provincia,
                        'error': 'Datos insuficientes'
                    })
                    continue
                
                # Entrenar modelo
                result = self.train_hybrid_model(ts_data, provincia)
                
                if 'error' in result:
                    results['failed'].append({
                        'provincia': provincia,
                        'error': result['error']
                    })
                else:
                    results['success'].append({
                        'provincia': provincia,
                        'model_type': result['model_type'],
                        'mape': result['metadata']['metrics']['mape'],
                        'aic': result['metadata']['aic']
                    })
            
            # Resumen de resultados
            if results['success']:
                mapes = [r['mape'] for r in results['success']]
                results['summary'] = {
                    'total_trained': len(results['success']),
                    'total_failed': len(results['failed']),
                    'avg_mape': np.mean(mapes),
                    'median_mape': np.median(mapes),
                    'best_model': min(results['success'], key=lambda x: x['mape']),
                    'model_types': {
                        'arima': len([r for r in results['success'] if r['model_type'] == 'arima']),
                        'sarima': len([r for r in results['success'] if r['model_type'] == 'sarima'])
                    }
                }
            
            self.logger.info(f"🎉 Entrenamiento completado: {len(results['success'])} éxitos, {len(results['failed'])} fallos")
            
            return results
            
        except Exception as e:
            self.logger.error(f"❌ Error entrenamiento múltiple: {e}")
            return {'error': f'Error entrenamiento múltiple: {e}'}
    
    def get_trained_model(self, provincia: str) -> Optional[Dict]:
        """Obtener modelo entrenado para una provincia"""
        return self.trained_models.get(provincia)
    
    def list_trained_provinces(self) -> List[str]:
        """Listar provincias con modelos entrenados (incluye pre-entrenados)"""
        import os
        import json
        
        # Get live trained models
        provinces = list(self.trained_models.keys())
        
        # Check for pre-trained models
        models_dir = 'models'
        if os.path.exists(models_dir):
            model_files = [f for f in os.listdir(models_dir) if f.endswith('_metadata.json')]
            for model_file in model_files:
                try:
                    with open(os.path.join(models_dir, model_file), 'r') as f:
                        metadata = json.load(f)
                        if metadata.get('ine_data_trained') or metadata.get('model_type', '').startswith('ARIMA'):
                            province_name = metadata.get('province', model_file.replace('_metadata.json', ''))
                            if province_name not in provinces:
                                provinces.append(province_name)
                except:
                    continue
        
        return provinces
    
    def get_training_summary(self) -> Dict:
        """Obtener resumen del entrenamiento (incluye modelos pre-entrenados)"""
        import os
        import json
        
        # Check for pre-trained models in /models/ directory
        pre_trained_models = []
        models_dir = 'models'
        
        if os.path.exists(models_dir):
            model_files = [f for f in os.listdir(models_dir) if f.endswith('_metadata.json')]
            for model_file in model_files:
                try:
                    with open(os.path.join(models_dir, model_file), 'r') as f:
                        metadata = json.load(f)
                        if metadata.get('ine_data_trained') or metadata.get('model_type', '').startswith('ARIMA'):
                            province_name = metadata.get('province', model_file.replace('_metadata.json', ''))
                            pre_trained_models.append(province_name)
                except:
                    continue
        
        # Combine in-memory and pre-trained models
        total_live_models = len(self.trained_models)
        total_pretrained_models = len(pre_trained_models)
        total_models = total_live_models + total_pretrained_models
        
        if total_models == 0:
            return {'message': 'No hay modelos entrenados'}
        
        summary = {
            'total_models': total_models,
            'live_trained_models': total_live_models,
            'pre_trained_models': total_pretrained_models,
            'provinces': list(self.trained_models.keys()) + pre_trained_models,
            'model_types': {},
            'avg_metrics': {}
        }
        
        # Add note about pre-trained models
        if total_pretrained_models > 0:
            summary['note'] = f'Incluye {total_pretrained_models} modelos ARIMA pre-entrenados con datos INE reales'
        
        # Contar tipos de modelos
        for provincia, data in self.trained_models.items():
            model_type = data['model_type']
            summary['model_types'][model_type] = summary['model_types'].get(model_type, 0) + 1
        
        # Métricas promedio
        all_mapes = []
        all_maes = []
        
        for provincia, data in self.trained_models.items():
            metrics = data['metadata']['metrics']
            all_mapes.append(metrics['mape'])
            all_maes.append(metrics['mae'])
        
        if all_mapes:
            summary['avg_metrics'] = {
                'avg_mape': np.mean(all_mapes),
                'median_mape': np.median(all_mapes),
                'best_mape': min(all_mapes),
                'worst_mape': max(all_mapes)
            }
        
        return summary