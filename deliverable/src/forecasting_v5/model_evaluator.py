# Model Performance Evaluator V5.0
# Date: 04 September 2025
# Purpose: Academic-grade evaluation metrics for forecasting models

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple
from sklearn.metrics import mean_squared_error, mean_absolute_error
from datetime import datetime
import os

# Fix matplotlib backend issue - Clear problematic environment variable
if 'MPLBACKEND' in os.environ:
    del os.environ['MPLBACKEND']

import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

class ModelPerformanceEvaluator:
    """
    Evaluador académico de rendimiento para modelos de forecasting
    Incluye métricas estándar y visualizaciones profesionales
    """
    
    def __init__(self):
        self.evaluation_history = {}
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        """Setup logging for the evaluator"""
        logger = logging.getLogger("ModelPerformanceEvaluator")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def calculate_metrics(self, y_true: np.ndarray, y_pred: np.ndarray, model_name: str = "Model") -> Dict:
        """
        Calcular métricas de evaluación estándar
        
        Args:
            y_true: Valores reales
            y_pred: Valores predichos
            model_name: Nombre del modelo para logging
            
        Returns:
            Dict con todas las métricas
        """
        try:
            # Validar inputs
            y_true = np.array(y_true)
            y_pred = np.array(y_pred)
            
            if len(y_true) != len(y_pred):
                raise ValueError(f"Longitudes no coinciden: {len(y_true)} vs {len(y_pred)}")
            
            if len(y_true) == 0:
                raise ValueError("Arrays vacíos")
            
            # Métricas básicas
            mse = mean_squared_error(y_true, y_pred)
            rmse = np.sqrt(mse)
            mae = mean_absolute_error(y_true, y_pred)
            
            # MAPE (Mean Absolute Percentage Error)
            # Evitar división por cero
            mask = y_true != 0
            if mask.sum() > 0:
                mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
            else:
                mape = np.inf
            
            # sMAPE (symmetric Mean Absolute Percentage Error)
            smape = np.mean(2 * np.abs(y_pred - y_true) / (np.abs(y_true) + np.abs(y_pred))) * 100
            
            # WAPE (Weighted Absolute Percentage Error)
            if y_true.sum() != 0:
                wape = np.sum(np.abs(y_true - y_pred)) / np.sum(np.abs(y_true)) * 100
            else:
                wape = np.inf
            
            # R² Score
            ss_res = np.sum((y_true - y_pred) ** 2)
            ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
            
            if ss_tot != 0:
                r2_score = 1 - (ss_res / ss_tot)
            else:
                r2_score = 0.0
            
            # Métricas adicionales
            residuals = y_true - y_pred
            
            # Bias
            bias = np.mean(residuals)
            
            # Directional accuracy (qué % de cambios de dirección predice correctamente)
            if len(y_true) > 1:
                true_direction = np.sign(np.diff(y_true))
                pred_direction = np.sign(np.diff(y_pred))
                directional_accuracy = np.mean(true_direction == pred_direction) * 100
            else:
                directional_accuracy = 0.0
            
            # Métricas de distribución
            residual_std = np.std(residuals)
            residual_skewness = self._calculate_skewness(residuals)
            residual_kurtosis = self._calculate_kurtosis(residuals)
            
            # Percentiles de errores absolutos
            abs_errors = np.abs(residuals)
            error_percentiles = {
                'p50': float(np.percentile(abs_errors, 50)),
                'p75': float(np.percentile(abs_errors, 75)),
                'p90': float(np.percentile(abs_errors, 90)),
                'p95': float(np.percentile(abs_errors, 95))
            }
            
            metrics = {
                # Métricas principales
                'mse': float(mse),
                'rmse': float(rmse),
                'mae': float(mae),
                'mape': float(mape) if mape != np.inf else None,
                'smape': float(smape),
                'wape': float(wape) if wape != np.inf else None,
                'r2_score': float(r2_score),
                
                # Métricas de sesgo y dirección
                'bias': float(bias),
                'directional_accuracy': float(directional_accuracy),
                
                # Métricas de distribución
                'residual_std': float(residual_std),
                'residual_skewness': float(residual_skewness),
                'residual_kurtosis': float(residual_kurtosis),
                
                # Percentiles de error
                'error_percentiles': error_percentiles,
                
                # Metadata
                'n_samples': int(len(y_true)),
                'y_true_range': [float(y_true.min()), float(y_true.max())],
                'y_pred_range': [float(y_pred.min()), float(y_pred.max())],
                'evaluation_timestamp': datetime.now().isoformat()
            }
            
            self.logger.info(f"📊 {model_name} - MAPE: {mape:.2f}%, R²: {r2_score:.3f}")
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"❌ Error calculando métricas para {model_name}: {e}")
            return {'error': f'Error calculando métricas: {e}'}
    
    def _calculate_skewness(self, data: np.ndarray) -> float:
        """Calcular skewness (asimetría)"""
        n = len(data)
        if n < 3:
            return 0.0
        
        mean_val = np.mean(data)
        std_val = np.std(data, ddof=1)
        
        if std_val == 0:
            return 0.0
        
        skewness = (n / ((n - 1) * (n - 2))) * np.sum(((data - mean_val) / std_val) ** 3)
        return float(skewness)
    
    def _calculate_kurtosis(self, data: np.ndarray) -> float:
        """Calcular kurtosis (curtosis)"""
        n = len(data)
        if n < 4:
            return 0.0
        
        mean_val = np.mean(data)
        std_val = np.std(data, ddof=1)
        
        if std_val == 0:
            return 0.0
        
        kurtosis = ((n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3))) * np.sum(((data - mean_val) / std_val) ** 4) - (3 * (n - 1) ** 2) / ((n - 2) * (n - 3))
        return float(kurtosis)
    
    def compare_models(self, models_results: Dict[str, Dict]) -> Dict:
        """
        Comparar múltiples modelos usando sus métricas
        
        Args:
            models_results: Dict con nombre_modelo: metricas_dict
            
        Returns:
            Dict con comparación y ranking
        """
        try:
            if len(models_results) < 2:
                return {'error': 'Se necesitan al menos 2 modelos para comparar'}
            
            # Métricas para comparación
            comparison_metrics = ['mape', 'rmse', 'mae', 'r2_score']
            
            comparison_data = []
            
            for model_name, metrics in models_results.items():
                if 'error' in metrics:
                    continue
                
                model_data = {'model': model_name}
                for metric in comparison_metrics:
                    model_data[metric] = metrics.get(metric, np.inf)
                
                comparison_data.append(model_data)
            
            if not comparison_data:
                return {'error': 'No hay modelos válidos para comparar'}
            
            # Crear DataFrame para análisis
            df_comparison = pd.DataFrame(comparison_data)
            
            # Ranking por métricas (menor es mejor excepto R²)
            rankings = {}
            
            for metric in comparison_metrics:
                if metric == 'r2_score':
                    # Para R², mayor es mejor
                    df_comparison[f'{metric}_rank'] = df_comparison[metric].rank(ascending=False)
                else:
                    # Para MAPE, RMSE, MAE menor es mejor
                    df_comparison[f'{metric}_rank'] = df_comparison[metric].rank(ascending=True)
                
                rankings[metric] = df_comparison[['model', metric, f'{metric}_rank']].sort_values(f'{metric}_rank').to_dict('records')
            
            # Ranking promedio
            rank_columns = [f'{metric}_rank' for metric in comparison_metrics]
            df_comparison['avg_rank'] = df_comparison[rank_columns].mean(axis=1)
            df_comparison['overall_rank'] = df_comparison['avg_rank'].rank(ascending=True)
            
            # Mejor modelo general
            best_model_row = df_comparison.loc[df_comparison['overall_rank'].idxmin()]
            best_model = {
                'name': best_model_row['model'],
                'metrics': {
                    metric: best_model_row[metric] 
                    for metric in comparison_metrics
                },
                'avg_rank': float(best_model_row['avg_rank']),
                'overall_rank': int(best_model_row['overall_rank'])
            }
            
            # Estadísticas generales
            comparison_stats = {
                'n_models': len(comparison_data),
                'metrics_compared': comparison_metrics,
                'best_model': best_model,
                'rankings_by_metric': rankings,
                'full_comparison': df_comparison.to_dict('records')
            }
            
            self.logger.info(f"🏆 Mejor modelo: {best_model['name']} (ranking promedio: {best_model['avg_rank']:.2f})")
            
            return comparison_stats
            
        except Exception as e:
            self.logger.error(f"❌ Error comparando modelos: {e}")
            return {'error': f'Error comparando modelos: {e}'}
    
    def evaluate_forecast_quality(self, y_true: np.ndarray, y_pred: np.ndarray, model_name: str = "Model") -> Dict:
        """
        Evaluación integral de calidad de forecast
        """
        try:
            # Métricas básicas
            basic_metrics = self.calculate_metrics(y_true, y_pred, model_name)
            
            if 'error' in basic_metrics:
                return basic_metrics
            
            # Clasificación de calidad basada en MAPE
            mape = basic_metrics.get('mape')
            if mape is not None:
                if mape <= 10:
                    quality_level = "Excelente"
                    quality_score = 5
                elif mape <= 20:
                    quality_level = "Muy Bueno"
                    quality_score = 4
                elif mape <= 30:
                    quality_level = "Bueno"
                    quality_score = 3
                elif mape <= 50:
                    quality_level = "Aceptable"
                    quality_score = 2
                else:
                    quality_level = "Pobre"
                    quality_score = 1
            else:
                quality_level = "No evaluable"
                quality_score = 0
            
            # Análisis de residuos
            residuals = y_true - y_pred
            
            # Test de normalidad básico (Shapiro-Wilk para muestras pequeñas)
            if len(residuals) <= 5000:
                try:
                    from scipy import stats
                    shapiro_stat, shapiro_p = stats.shapiro(residuals)
                    normality_test = {
                        'test': 'Shapiro-Wilk',
                        'statistic': float(shapiro_stat),
                        'p_value': float(shapiro_p),
                        'is_normal': shapiro_p > 0.05
                    }
                except ImportError:
                    normality_test = {'test': 'Not available', 'error': 'scipy not installed'}
            else:
                normality_test = {'test': 'Skipped', 'reason': 'Sample too large for Shapiro-Wilk'}
            
            # Recomendaciones
            recommendations = []
            
            if basic_metrics.get('mape', 100) > 30:
                recommendations.append("Considerar modelos más complejos o features adicionales")
            
            if abs(basic_metrics.get('bias', 0)) > basic_metrics.get('mae', 0) * 0.5:
                recommendations.append("El modelo presenta sesgo sistemático - revisar calibración")
            
            if basic_metrics.get('directional_accuracy', 0) < 60:
                recommendations.append("Baja precisión direccional - considerar modelos de cambio de régimen")
            
            if basic_metrics.get('r2_score', 0) < 0.5:
                recommendations.append("Bajo poder explicativo - agregar variables exógenas")
            
            evaluation_result = {
                'basic_metrics': basic_metrics,
                'quality_assessment': {
                    'level': quality_level,
                    'score': quality_score,
                    'mape_threshold': mape if mape else 'N/A'
                },
                'residual_analysis': {
                    'normality_test': normality_test,
                    'autocorrelation': 'Not implemented',  # Requiere statsmodels avanzado
                    'heteroscedasticity': 'Not implemented'  # Requiere statsmodels avanzado
                },
                'recommendations': recommendations,
                'model_name': model_name,
                'evaluation_summary': f"{model_name}: {quality_level} (MAPE: {mape:.2f}%)" if mape else f"{model_name}: Quality not measurable"
            }
            
            self.logger.info(f"🎯 {model_name}: Calidad {quality_level} - Score {quality_score}/5")
            
            return evaluation_result
            
        except Exception as e:
            self.logger.error(f"❌ Error evaluando calidad de forecast: {e}")
            return {'error': f'Error evaluando calidad: {e}'}
    
    def save_evaluation(self, evaluation_id: str, evaluation_result: Dict):
        """Guardar evaluación en historia"""
        self.evaluation_history[evaluation_id] = evaluation_result
        self.logger.info(f"💾 Evaluación guardada: {evaluation_id}")
    
    def get_evaluation_history(self) -> Dict:
        """Obtener historial de evaluaciones"""
        return self.evaluation_history
    
    def generate_performance_report(self, evaluation_result: Dict) -> str:
        """
        Generar reporte de rendimiento en formato texto
        """
        try:
            if 'error' in evaluation_result:
                return f"Error en evaluación: {evaluation_result['error']}"
            
            basic_metrics = evaluation_result.get('basic_metrics', {})
            quality = evaluation_result.get('quality_assessment', {})
            recommendations = evaluation_result.get('recommendations', [])
            model_name = evaluation_result.get('model_name', 'Modelo')
            
            report = f"""
📊 REPORTE DE RENDIMIENTO - {model_name.upper()}
{'='*50}

🎯 CALIDAD GENERAL: {quality.get('level', 'N/A')} ({quality.get('score', 0)}/5)

📈 MÉTRICAS PRINCIPALES:
   • MAPE:  {basic_metrics.get('mape', 'N/A'):.2f}%
   • RMSE:  {basic_metrics.get('rmse', 'N/A'):.3f}
   • MAE:   {basic_metrics.get('mae', 'N/A'):.3f}
   • R²:    {basic_metrics.get('r2_score', 'N/A'):.3f}

📊 PRECISIÓN DIRECCIONAL: {basic_metrics.get('directional_accuracy', 'N/A'):.1f}%

🔍 ANÁLISIS DE SESGO:
   • Bias: {basic_metrics.get('bias', 'N/A'):.3f}
   • Desviación estándar residuos: {basic_metrics.get('residual_std', 'N/A'):.3f}

📋 DATOS DE ENTRENAMIENTO:
   • Muestras: {basic_metrics.get('n_samples', 'N/A')}
   • Rango real: {basic_metrics.get('y_true_range', ['N/A', 'N/A'])}
   • Rango predicho: {basic_metrics.get('y_pred_range', ['N/A', 'N/A'])}
"""
            
            if recommendations:
                report += f"\n💡 RECOMENDACIONES:\n"
                for i, rec in enumerate(recommendations, 1):
                    report += f"   {i}. {rec}\n"
            
            report += f"\n⏰ Evaluado: {basic_metrics.get('evaluation_timestamp', 'N/A')}\n"
            
            return report
            
        except Exception as e:
            self.logger.error(f"❌ Error generando reporte: {e}")
            return f"Error generando reporte: {e}"