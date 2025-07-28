"""
Motor de recomendaciones personalizado con explicabilidad
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import logging
from pathlib import Path
import pickle
from datetime import datetime, timedelta
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from config.settings import settings
from data_management.data_processor import DataProcessor

logger = logging.getLogger(__name__)

class IntelligentTravelRecommender:
    """Motor de recomendaciones inteligente para experiencias tursticas"""
    
    def __init__(self):
        self.data_processor = DataProcessor()
        
        # Modelos y datos
        self.experiences_df = None
        self.bookings_df = None
        self.reviews_sentiment_df = None
        self.availability_df = None
        
        # Modelos ML
        self.content_based_model = None  # TF-IDF + Cosine Similarity
        self.collaborative_model = None  # Nearest Neighbors
        self.feature_scaler = None
        
        # Matrices de interaccin
        self.user_item_matrix = None
        self.item_features_matrix = None
        
        # Configuracin
        self.n_recommendations = 5
        self.min_reviews_for_collab = 10
        
        # Cache de recomendaciones
        self.recommendation_cache = {}
    
    def load_data(self) -> bool:
        """Carga y preprocesa todos los datasets necesarios"""
        try:
            logger.info("Cargando datos para motor de recomendaciones...")
            
            # Cargar datos principales
            if not self.data_processor.load_all_datasets():
                return False
            
            # Procesar datasets
            self.experiences_df = self.data_processor.preprocess_experiences()
            self.bookings_df = self.data_processor.preprocess_bookings_for_forecasting()
            
            logger.info(f"Experiencias cargadas: {len(self.experiences_df):,}")
            logger.info(f"Bookings procesados: {len(self.bookings_df):,}")
            
            # Cargar datos de sentiment si estn disponibles
            sentiment_path = settings.DATA_PROCESSED_DIR / "reviews_with_sentiment.parquet"
            if sentiment_path.exists():
                self.reviews_sentiment_df = pd.read_parquet(sentiment_path)
                logger.info(f"Reviews con sentiment cargadas: {len(self.reviews_sentiment_df):,}")
            else:
                logger.warning("Datos de sentiment no disponibles")
                self.reviews_sentiment_df = self.data_processor.reviews_df
            
            return True
            
        except Exception as e:
            logger.error(f"Error cargando datos: {e}")
            return False
    
    def prepare_content_based_features(self) -> bool:
        """Prepara features para recomendaciones basadas en contenido"""
        try:
            logger.info("Preparando features para content-based filtering...")
            
            if self.experiences_df is None or self.experiences_df.empty:
                return False
            
            # Combinar caractersticas textuales
            text_features = []
            
            for _, experience in self.experiences_df.iterrows():
                # Combinar informacin textual
                text_parts = []
                
                # Actividad y categora
                text_parts.append(str(experience.get('Activity Name', '')))
                text_parts.append(str(experience.get('Category', '')))
                text_parts.append(str(experience.get('Destination', '')))
                
                # Caractersticas principales
                main_features = experience.get('Main Features', [])
                if isinstance(main_features, list):
                    text_parts.extend(main_features)
                
                # Crear texto combinado
                combined_text = ' '.join(text_parts).lower()
                text_features.append(combined_text)
            
            # Crear vectores TF-IDF
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2)
            )
            
            self.item_features_matrix = self.tfidf_vectorizer.fit_transform(text_features)
            
            # Preparar features numricas
            numeric_features = []
            
            for _, experience in self.experiences_df.iterrows():
                features = [
                    float(experience.get('Price (EUR)', 0) or 0),
                    float(experience.get('Rating', 0) or 0),
                    float(experience.get('Duration (hrs)', 0) or 0),
                    float(experience.get('Review Count', 0) or 0)
                ]
                numeric_features.append(features)
            
            # Normalizar features numricas
            numeric_features = np.array(numeric_features)
            self.feature_scaler = StandardScaler()
            normalized_numeric = self.feature_scaler.fit_transform(numeric_features)
            
            # Combinar features textuales y numricas
            text_dense = self.item_features_matrix.toarray()
            self.combined_features = np.hstack([text_dense, normalized_numeric])
            
            logger.info(f"Features preparadas: {self.combined_features.shape}")
            return True
            
        except Exception as e:
            logger.error(f"Error preparando content-based features: {e}")
            return False
    
    def prepare_collaborative_filtering(self) -> bool:
        """Prepara modelo de filtrado colaborativo"""
        try:
            logger.info("Preparando collaborative filtering...")
            
            if self.bookings_df is None or self.bookings_df.empty:
                return False
            
            # Crear matriz user-item
            user_item_data = self.bookings_df.groupby(['Customer ID', 'Experience ID']).agg({
                'Price Paid (EUR)': 'sum',
                'Booking ID': 'count'
            }).reset_index()
            
            # Crear matriz pivote
            self.user_item_matrix = user_item_data.pivot_table(
                index='Customer ID',
                columns='Experience ID',
                values='Booking ID',
                fill_value=0
            )
            
            # Filtrar experiencias con suficientes interacciones
            experience_counts = (self.user_item_matrix > 0).sum(axis=0)
            popular_experiences = experience_counts[experience_counts >= self.min_reviews_for_collab].index
            
            self.user_item_matrix_filtered = self.user_item_matrix[popular_experiences]
            
            # Entrenar modelo k-NN
            self.collaborative_model = NearestNeighbors(
                n_neighbors=min(20, len(popular_experiences)),
                metric='cosine',
                algorithm='brute'
            )
            
            # Transponer para encontrar experiencias similares
            item_matrix = self.user_item_matrix_filtered.T
            self.collaborative_model.fit(item_matrix)
            
            logger.info(f"Collaborative filtering preparado: {item_matrix.shape} experiencias")
            return True
            
        except Exception as e:
            logger.error(f"Error preparando collaborative filtering: {e}")
            # Inicializar atributos con None para evitar errores de guardado
            self.user_item_matrix_filtered = None
            self.collaborative_model = None
            return False
    
    def get_content_based_recommendations(self, 
                                        experience_id: Optional[str] = None,
                                        preferences: Optional[Dict] = None,
                                        n_recs: int = 5) -> List[Dict]:
        """Obtiene recomendaciones basadas en contenido"""
        try:
            if self.combined_features is None:
                return []
            
            # Si se proporciona una experiencia especfica
            if experience_id:
                exp_idx = self.experiences_df[self.experiences_df['Experience ID'] == experience_id].index
                if len(exp_idx) == 0:
                    return []
                
                exp_idx = exp_idx[0]
                target_features = self.combined_features[exp_idx].reshape(1, -1)
                
            # Si se proporcionan preferencias del usuario
            elif preferences:
                target_features = self._create_preference_vector(preferences)
                
            else:
                # Recomendaciones generales (experiencias top-rated)
                return self._get_top_rated_experiences(n_recs)
            
            # Calcular similaridades
            similarities = cosine_similarity(target_features, self.combined_features)[0]
            
            # Obtener ndices de experiencias ms similares
            similar_indices = np.argsort(similarities)[::-1]
            
            # Filtrar la experiencia original si existe
            if experience_id:
                similar_indices = similar_indices[1:]  # Excluir la misma experiencia
            
            # Obtener top N recomendaciones
            recommendations = []
            for idx in similar_indices[:n_recs]:
                exp_row = self.experiences_df.iloc[idx]
                
                rec = {
                    'experience_id': exp_row['Experience ID'],
                    'name': exp_row['Activity Name'],
                    'category': exp_row['Category'],
                    'destination': exp_row['Destination'],
                    'price': float(exp_row['Price (EUR)']),
                    'rating': float(exp_row['Rating']),
                    'similarity_score': float(similarities[idx]),
                    'recommendation_type': 'content_based'
                }
                
                recommendations.append(rec)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error en recomendaciones content-based: {e}")
            return []
    
    def get_collaborative_recommendations(self, experience_id: str, n_recs: int = 5) -> List[Dict]:
        """Obtiene recomendaciones colaborativas"""
        try:
            if self.collaborative_model is None or self.user_item_matrix_filtered is None:
                return []
            
            # Verificar si la experiencia existe en la matriz filtrada
            if experience_id not in self.user_item_matrix_filtered.columns:
                return []
            
            # Obtener el vector de la experiencia
            exp_vector = self.user_item_matrix_filtered[experience_id].values.reshape(1, -1)
            
            # Encontrar experiencias similares
            distances, indices = self.collaborative_model.kneighbors(exp_vector.T, n_neighbors=n_recs+1)
            
            # Procesar resultados
            recommendations = []
            experience_ids = self.user_item_matrix_filtered.columns
            
            for i, (distance, idx) in enumerate(zip(distances[0][1:], indices[0][1:])):  # Skip first (same item)
                similar_exp_id = experience_ids[idx]
                
                # Buscar informacin de la experiencia
                exp_info = self.experiences_df[self.experiences_df['Experience ID'] == similar_exp_id]
                if exp_info.empty:
                    continue
                
                exp_row = exp_info.iloc[0]
                
                rec = {
                    'experience_id': similar_exp_id,
                    'name': exp_row['Activity Name'],
                    'category': exp_row['Category'],
                    'destination': exp_row['Destination'],
                    'price': float(exp_row['Price (EUR)']),
                    'rating': float(exp_row['Rating']),
                    'similarity_score': float(1 - distance),  # Convert distance to similarity
                    'recommendation_type': 'collaborative'
                }
                
                recommendations.append(rec)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error en recomendaciones colaborativas: {e}")
            return []
    
    def get_hybrid_recommendations(self, 
                                 user_preferences: Dict,
                                 experience_id: Optional[str] = None,
                                 n_recs: int = 5) -> List[Dict]:
        """Combina recomendaciones content-based y colaborativas"""
        try:
            # Obtener recomendaciones de ambos mtodos
            content_recs = self.get_content_based_recommendations(
                experience_id=experience_id,
                preferences=user_preferences,
                n_recs=n_recs * 2
            )
            
            collab_recs = []
            if experience_id:
                collab_recs = self.get_collaborative_recommendations(
                    experience_id=experience_id,
                    n_recs=n_recs
                )
            
            # Combinar y rankear
            all_recs = {}
            
            # Aadir recomendaciones content-based (peso 0.6)
            for rec in content_recs:
                exp_id = rec['experience_id']
                rec['hybrid_score'] = rec['similarity_score'] * 0.6
                all_recs[exp_id] = rec
            
            # Aadir recomendaciones colaborativas (peso 0.4)
            for rec in collab_recs:
                exp_id = rec['experience_id']
                if exp_id in all_recs:
                    all_recs[exp_id]['hybrid_score'] += rec['similarity_score'] * 0.4
                    all_recs[exp_id]['recommendation_type'] = 'hybrid'
                else:
                    rec['hybrid_score'] = rec['similarity_score'] * 0.4
                    all_recs[exp_id] = rec
            
            # Aadir informacin adicional
            for exp_id, rec in all_recs.items():
                rec = self._enrich_recommendation(rec, user_preferences)
                all_recs[exp_id] = rec
            
            # Ordenar por score hbrido
            final_recs = sorted(
                all_recs.values(),
                key=lambda x: x['hybrid_score'],
                reverse=True
            )
            
            return final_recs[:n_recs]
            
        except Exception as e:
            logger.error(f"Error en recomendaciones hbridas: {e}")
            return []
    
    def _create_preference_vector(self, preferences: Dict) -> np.ndarray:
        """Crea vector de caractersticas basado en preferencias del usuario"""
        # Crear texto de preferencias
        pref_text_parts = []
        
        if 'categories' in preferences:
            pref_text_parts.extend(preferences['categories'])
        
        if 'destinations' in preferences:
            pref_text_parts.extend(preferences['destinations'])
        
        if 'keywords' in preferences:
            pref_text_parts.extend(preferences['keywords'])
        
        # Vectorizar texto
        pref_text = ' '.join(pref_text_parts).lower()
        text_vector = self.tfidf_vectorizer.transform([pref_text]).toarray()
        
        # Crear vector numrico basado en preferencias
        numeric_prefs = [
            preferences.get('max_price', 200.0),
            preferences.get('min_rating', 4.0),
            preferences.get('max_duration', 8.0),
            preferences.get('min_reviews', 100)
        ]
        
        numeric_vector = self.feature_scaler.transform([numeric_prefs])
        
        # Combinar
        preference_vector = np.hstack([text_vector, numeric_vector])
        
        return preference_vector
    
    def _get_top_rated_experiences(self, n_recs: int) -> List[Dict]:
        """Obtiene experiencias mejor valoradas"""
        top_experiences = self.experiences_df.nlargest(n_recs, 'Rating')
        
        recommendations = []
        for _, exp_row in top_experiences.iterrows():
            rec = {
                'experience_id': exp_row['Experience ID'],
                'name': exp_row['Activity Name'],
                'category': exp_row['Category'],
                'destination': exp_row['Destination'],
                'price': float(exp_row['Price (EUR)']),
                'rating': float(exp_row['Rating']),
                'similarity_score': 1.0,  # Max score for top-rated
                'recommendation_type': 'top_rated'
            }
            recommendations.append(rec)
        
        return recommendations
    
    def _enrich_recommendation(self, recommendation: Dict, user_preferences: Dict) -> Dict:
        """Enriquece una recomendacin con informacin adicional"""
        exp_id = recommendation['experience_id']
        
        # Aadir informacin de sentiment si est disponible
        if self.reviews_sentiment_df is not None:
            exp_reviews = self.reviews_sentiment_df[
                self.reviews_sentiment_df['Experience ID'] == exp_id
            ]
            
            if not exp_reviews.empty:
                sentiment_dist = exp_reviews['sentiment'].value_counts(normalize=True).to_dict()
                recommendation['sentiment_analysis'] = sentiment_dist
                recommendation['overall_sentiment'] = exp_reviews['sentiment'].mode().iloc[0] if not exp_reviews['sentiment'].mode().empty else 'NEUTRAL'
        
        # Aadir razn de recomendacin
        recommendation['explanation'] = self._generate_explanation(recommendation, user_preferences)
        
        return recommendation
    
    def _generate_explanation(self, recommendation: Dict, preferences: Dict) -> str:
        """Genera explicacin de por qu se recomienda esta experiencia"""
        reasons = []
        
        # Razones basadas en rating
        if recommendation['rating'] >= 4.5:
            reasons.append("experiencia altamente valorada")
        
        # Razones basadas en categora
        if 'categories' in preferences:
            if recommendation['category'].lower() in [cat.lower() for cat in preferences['categories']]:
                reasons.append(f"coincide con tu inters en {recommendation['category'].lower()}")
        
        # Razones basadas en precio
        if 'max_price' in preferences:
            if recommendation['price'] <= preferences['max_price']:
                reasons.append("se ajusta a tu presupuesto")
        
        # Razones basadas en destino
        if 'destinations' in preferences:
            if recommendation['destination'].lower() in [dest.lower() for dest in preferences['destinations']]:
                reasons.append(f"est en {recommendation['destination']}, tu destino preferido")
        
        # Razones basadas en tipo de recomendacin
        if recommendation['recommendation_type'] == 'collaborative':
            reasons.append("otros usuarios con gustos similares tambin la eligieron")
        elif recommendation['recommendation_type'] == 'hybrid':
            reasons.append("combina tus preferencias con experiencias populares similares")
        
        # Razones basadas en sentiment
        if 'overall_sentiment' in recommendation:
            if recommendation['overall_sentiment'] == 'POSITIVE':
                reasons.append("tiene excelentes reseas de otros viajeros")
        
        if not reasons:
            reasons.append("es una experiencia popular y bien valorada")
        
        return f"Te recomendamos esta experiencia porque {', '.join(reasons[:3])}."
    
    def train_models(self) -> bool:
        """Entrena todos los modelos de recomendacin"""
        try:
            logger.info("Entrenando modelos de recomendacin...")
            
            # Preparar features content-based
            if not self.prepare_content_based_features():
                logger.error("Error preparando content-based features")
                return False
            
            # Preparar collaborative filtering
            if not self.prepare_collaborative_filtering():
                logger.warning("No se pudo preparar collaborative filtering - continuando solo con content-based")
            
            logger.info("Modelos de recomendacin entrenados exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error entrenando modelos: {e}")
            return False
    
    def save_models(self) -> bool:
        """Guarda los modelos entrenados"""
        try:
            models_dir = settings.MODELS_DIR
            models_dir.mkdir(parents=True, exist_ok=True)
            
            # Guardar modelos y datos
            model_data = {
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'feature_scaler': self.feature_scaler,
                'collaborative_model': self.collaborative_model,
                'combined_features': self.combined_features,
                'user_item_matrix_filtered': self.user_item_matrix_filtered,
                'recommendation_cache': self.recommendation_cache
            }
            
            with open(models_dir / "recommendation_models.pkl", 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info("Modelos de recomendacin guardados")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando modelos: {e}")
            return False
    
    def load_models(self) -> bool:
        """Carga modelos previamente entrenados"""
        try:
            models_path = settings.MODELS_DIR / "recommendation_models.pkl"
            
            if not models_path.exists():
                return False
            
            with open(models_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.tfidf_vectorizer = model_data.get('tfidf_vectorizer')
            self.feature_scaler = model_data.get('feature_scaler')
            self.collaborative_model = model_data.get('collaborative_model')
            self.combined_features = model_data.get('combined_features')
            self.user_item_matrix_filtered = model_data.get('user_item_matrix_filtered')
            self.recommendation_cache = model_data.get('recommendation_cache', {})
            
            logger.info("Modelos de recomendacin cargados")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando modelos: {e}")
            return False