"""
Anlisis de sentimientos con BERT multilinge
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path
import pickle
import re
from datetime import datetime

try:
    from transformers import (
        AutoTokenizer, 
        AutoModelForSequenceClassification,
        pipeline,
        TextClassificationPipeline
    )
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("Transformers no disponible. Instalar con: pip install transformers torch")

from config.settings import settings
from data_management.data_processor import DataProcessor

logger = logging.getLogger(__name__)

class MultilingualSentimentAnalyzer:
    """Analizador de sentimientos multilinge con BERT"""
    
    def __init__(self):
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers y torch no estn instalados")
        
        self.data_processor = DataProcessor()
        self.model_cache_dir = settings.MODEL_CACHE_DIR
        
        # Modelos disponibles por idioma
        self.models_config = {
            'spanish': {
                'model_name': 'dccuchile/bert-base-spanish-wwm-uncased',
                'pipeline': None,
                'tokenizer': None,
                'model': None
            },
            'multilingual': {
                'model_name': 'cardiffnlp/twitter-roberta-base-sentiment-latest',
                'pipeline': None,
                'tokenizer': None,
                'model': None
            },
            'english': {
                'model_name': 'nlptown/bert-base-multilingual-uncased-sentiment',
                'pipeline': None,
                'tokenizer': None,
                'model': None
            }
        }
        
        # Pipeline principal (ser el multilinge)
        self.sentiment_pipeline = None
        self.current_model = None
        
        # Cache para resultados
        self.sentiment_cache = {}
    
    def load_model(self, model_key: str = 'multilingual') -> bool:
        """Carga un modelo especfico"""
        try:
            if model_key not in self.models_config:
                logger.error(f"Modelo no disponible: {model_key}")
                return False
            
            logger.info(f"Cargando modelo {model_key}...")
            
            model_info = self.models_config[model_key]
            model_name = model_info['model_name']
            
            # Crear directorio de cache si no existe
            self.model_cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Cargar tokenizer y model
            tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                cache_dir=self.model_cache_dir
            )
            
            model = AutoModelForSequenceClassification.from_pretrained(
                model_name,
                cache_dir=self.model_cache_dir
            )
            
            # Crear pipeline
            sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model=model,
                tokenizer=tokenizer,
                return_all_scores=True,
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Guardar en configuracin
            model_info['tokenizer'] = tokenizer
            model_info['model'] = model
            model_info['pipeline'] = sentiment_pipeline
            
            # Establecer como modelo principal
            self.sentiment_pipeline = sentiment_pipeline
            self.current_model = model_key
            
            logger.info(f"Modelo {model_key} cargado exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando modelo {model_key}: {e}")
            return False
    
    def preprocess_text(self, text: str) -> str:
        """Preprocesa texto para anlisis"""
        if pd.isna(text) or not isinstance(text, str):
            return ""
        
        # Limpiar texto
        text = str(text).strip()
        
        # Eliminar caracteres especiales excesivos
        text = re.sub(r'[^\w\s\.\!\?\,\:\;\-]', ' ', text)
        
        # Normalizar espacios
        text = re.sub(r'\s+', ' ', text)
        
        # Limitar longitud (BERT tiene lmite de tokens)
        if len(text) > 500:
            text = text[:500]
        
        return text
    
    def analyze_single_text(self, text: str) -> Dict:
        """Analiza sentimiento de un texto individual"""
        if not self.sentiment_pipeline:
            logger.error("Modelo no cargado")
            return {}
        
        try:
            # Preprocesar
            clean_text = self.preprocess_text(text)
            
            if not clean_text:
                return {
                    'sentiment': 'NEUTRAL',
                    'confidence': 0.0,
                    'scores': {'positive': 0.33, 'neutral': 0.34, 'negative': 0.33}
                }
            
            # Verificar cache
            cache_key = hash(clean_text)
            if cache_key in self.sentiment_cache:
                return self.sentiment_cache[cache_key]
            
            # Analizar sentimiento
            results = self.sentiment_pipeline(clean_text)
            
            # Procesar resultados segn el modelo
            if self.current_model == 'multilingual':
                # Modelo cardiffnlp devuelve LABEL_0, LABEL_1, LABEL_2
                label_mapping = {
                    'LABEL_0': 'negative',
                    'LABEL_1': 'neutral', 
                    'LABEL_2': 'positive'
                }
                
                scores = {}
                max_score = 0
                predicted_sentiment = 'neutral'
                
                for result in results[0]:
                    label = label_mapping.get(result['label'], result['label']).lower()
                    score = result['score']
                    scores[label] = score
                    
                    if score > max_score:
                        max_score = score
                        predicted_sentiment = label
                
            else:
                # Otros modelos
                scores = {result['label'].lower(): result['score'] for result in results[0]}
                max_result = max(results[0], key=lambda x: x['score'])
                predicted_sentiment = max_result['label'].lower()
                max_score = max_result['score']
            
            # Normalizar resultado
            result = {
                'sentiment': predicted_sentiment.upper(),
                'confidence': max_score,
                'scores': scores,
                'text_length': len(clean_text)
            }
            
            # Guardar en cache
            self.sentiment_cache[cache_key] = result
            
            return result
            
        except Exception as e:
            logger.error(f"Error analizando texto: {e}")
            return {
                'sentiment': 'NEUTRAL',
                'confidence': 0.0,
                'scores': {'positive': 0.33, 'neutral': 0.34, 'negative': 0.33}
            }
    
    def analyze_batch(self, texts: List[str], batch_size: int = 8) -> List[Dict]:
        """Analiza sentimiento de mltiples textos en lotes"""
        if not self.sentiment_pipeline:
            logger.error("Modelo no cargado")
            return []
        
        logger.info(f"Analizando {len(texts)} textos en lotes de {batch_size}...")
        
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i+batch_size]
            batch_results = []
            
            for text in batch_texts:
                result = self.analyze_single_text(text)
                batch_results.append(result)
            
            results.extend(batch_results)
            
            # OPTIMIZACIÓN MEMORIA: Limpiar cache cada 50 lotes
            if (i // batch_size + 1) % 50 == 0:
                logger.info(f"Procesados {i + len(batch_texts)}/{len(texts)} textos - Liberando memoria...")
                import gc
                gc.collect()
                # Limpiar cache si crece mucho
                if len(self.sentiment_cache) > 1000:
                    self.sentiment_cache.clear()
                    logger.info("Cache de sentimientos limpiado")
            elif (i // batch_size + 1) % 10 == 0:
                logger.info(f"Procesados {i + len(batch_texts)}/{len(texts)} textos")
        
        logger.info(f"Anlisis completado: {len(results)} resultados")
        return results
    
    def process_reviews_dataset(self) -> pd.DataFrame:
        """Procesa el dataset de reviews completo"""
        try:
            logger.info("Procesando dataset de reviews...")
            
            # Cargar datos
            if not self.data_processor.load_all_datasets():
                return pd.DataFrame()
            
            reviews_df = self.data_processor.reviews_df.copy()
            
            # Identificar columna de texto de review
            text_columns = [col for col in reviews_df.columns 
                          if any(word in col.lower() for word in ['review', 'text', 'comment', 'content'])]
            
            if not text_columns:
                logger.error("No se encontr columna de texto en reviews")
                return pd.DataFrame()
            
            text_column = text_columns[0]
            logger.info(f"Usando columna: {text_column}")
            
            # Filtrar reviews vlidas
            valid_reviews = reviews_df[reviews_df[text_column].notna()]
            logger.info(f"Reviews vlidas: {len(valid_reviews):,}")
            
            # OPTIMIZACIÓN MEMORIA: Limitar máximo de reviews para evitar pantalla azul
            max_reviews = min(5000, len(valid_reviews))  # Máximo 5K reviews
            if len(valid_reviews) > max_reviews:
                logger.info(f"Dataset grande, tomando muestra de {max_reviews:,} reviews para evitar problemas de memoria")
                valid_reviews = valid_reviews.sample(n=max_reviews, random_state=42)
                
            # Liberar memoria explícitamente
            import gc
            gc.collect()
            
            # Analizar sentimientos
            texts = valid_reviews[text_column].tolist()
            sentiment_results = self.analyze_batch(texts)
            
            # Crear DataFrame de resultados
            results_df = pd.DataFrame(sentiment_results)
            
            # Combinar con datos originales
            final_df = valid_reviews.reset_index(drop=True)
            final_df = pd.concat([final_df, results_df], axis=1)
            
            # Estadsticas
            sentiment_counts = final_df['sentiment'].value_counts()
            logger.info(f"Distribucin de sentimientos:")
            for sentiment, count in sentiment_counts.items():
                logger.info(f"  {sentiment}: {count:,} ({count/len(final_df)*100:.1f}%)")
            
            return final_df
            
        except Exception as e:
            logger.error(f"Error procesando reviews: {e}")
            return pd.DataFrame()
    
    def get_destination_sentiment_summary(self, processed_reviews: pd.DataFrame) -> Dict:
        """Genera resumen de sentimientos por destino"""
        if processed_reviews.empty:
            return {}
        
        try:
            # Unir con informacin de experiencias para obtener destinos
            experiences_df = self.data_processor.preprocess_experiences()
            
            # Buscar columna de Experience ID
            exp_id_cols = [col for col in processed_reviews.columns if 'experience' in col.lower() and 'id' in col.lower()]
            
            if not exp_id_cols:
                logger.warning("No se encontr columna Experience ID en reviews")
                return {}
            
            exp_id_col = exp_id_cols[0]
            
            # Unir con experiencias
            reviews_with_dest = processed_reviews.merge(
                experiences_df[['Experience ID', 'Destination']],
                left_on=exp_id_col,
                right_on='Experience ID',
                how='left'
            )
            
            # Agrupar por destino
            destination_summary = {}
            
            for destination in reviews_with_dest['Destination'].dropna().unique():
                dest_reviews = reviews_with_dest[reviews_with_dest['Destination'] == destination]
                
                sentiment_dist = dest_reviews['sentiment'].value_counts(normalize=True)
                avg_confidence = dest_reviews['confidence'].mean()
                total_reviews = len(dest_reviews)
                
                # Calcular score ponderado
                sentiment_score = 0
                if 'POSITIVE' in sentiment_dist:
                    sentiment_score += sentiment_dist['POSITIVE'] * 1
                if 'NEUTRAL' in sentiment_dist:
                    sentiment_score += sentiment_dist['NEUTRAL'] * 0.5
                if 'NEGATIVE' in sentiment_dist:
                    sentiment_score += sentiment_dist['NEGATIVE'] * 0
                
                destination_summary[destination] = {
                    'total_reviews': total_reviews,
                    'sentiment_distribution': sentiment_dist.to_dict(),
                    'sentiment_score': sentiment_score,
                    'avg_confidence': avg_confidence,
                    'predominant_sentiment': sentiment_dist.index[0] if len(sentiment_dist) > 0 else 'NEUTRAL'
                }
            
            return destination_summary
            
        except Exception as e:
            logger.error(f"Error generando resumen por destino: {e}")
            return {}
    
    def save_results(self, processed_reviews: pd.DataFrame, destination_summary: Dict) -> bool:
        """Guarda los resultados del anlisis"""
        try:
            output_dir = settings.DATA_PROCESSED_DIR
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Guardar reviews procesadas
            if not processed_reviews.empty:
                processed_reviews.to_parquet(output_dir / "reviews_with_sentiment.parquet")
                logger.info("Reviews con sentiment guardadas")
            
            # Guardar resumen por destinos
            if destination_summary:
                with open(output_dir / "destination_sentiment_summary.pkl", 'wb') as f:
                    pickle.dump(destination_summary, f)
                logger.info("Resumen por destinos guardado")
            
            # Guardar cache de sentiments
            if self.sentiment_cache:
                with open(output_dir / "sentiment_cache.pkl", 'wb') as f:
                    pickle.dump(self.sentiment_cache, f)
                logger.info("Cache de sentiments guardado")
            
            return True
            
        except Exception as e:
            logger.error(f"Error guardando resultados: {e}")
            return False
    
    def load_cached_results(self) -> Tuple[Optional[pd.DataFrame], Optional[Dict]]:
        """Carga resultados previamente procesados"""
        try:
            output_dir = settings.DATA_PROCESSED_DIR
            
            # Cargar reviews procesadas
            processed_reviews = None
            reviews_path = output_dir / "reviews_with_sentiment.parquet"
            if reviews_path.exists():
                processed_reviews = pd.read_parquet(reviews_path)
                logger.info(f"Reviews cargadas: {len(processed_reviews):,}")
            
            # Cargar resumen por destinos
            destination_summary = None
            summary_path = output_dir / "destination_sentiment_summary.pkl"
            if summary_path.exists():
                with open(summary_path, 'rb') as f:
                    destination_summary = pickle.load(f)
                logger.info(f"Resumen por destinos cargado: {len(destination_summary)} destinos")
            
            # Cargar cache
            cache_path = output_dir / "sentiment_cache.pkl"
            if cache_path.exists():
                with open(cache_path, 'rb') as f:
                    self.sentiment_cache = pickle.load(f)
                logger.info(f"Cache cargado: {len(self.sentiment_cache)} entradas")
            
            return processed_reviews, destination_summary
            
        except Exception as e:
            logger.error(f"Error cargando resultados: {e}")
            return None, None