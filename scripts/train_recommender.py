#!/usr/bin/env python3
"""
Script para entrenar el motor de recomendaciones
"""

import sys
import os
import logging
from pathlib import Path

# Añadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from recommender.recommendation_engine import IntelligentTravelRecommender
from config.settings import settings

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Script principal de entrenamiento del motor de recomendaciones"""
    
    print(" TUI Recommender - Entrenamiento del Motor de Recomendaciones")
    print("=" * 70)
    
    try:
        # Crear instancia del recomendador
        recommender = IntelligentTravelRecommender()
        
        # Paso 1: Cargar datos
        print(" Paso 1: Cargando datos...")
        if not recommender.load_data():
            print(" Error cargando datos")
            return False
        
        print(" Datos cargados exitosamente")
        print(f"   - Experiencias: {len(recommender.experiences_df):,}")
        print(f"   - Bookings: {len(recommender.bookings_df):,}")
        
        if recommender.reviews_sentiment_df is not None:
            print(f"   - Reviews con sentiment: {len(recommender.reviews_sentiment_df):,}")
        else:
            print("   - Reviews: datos bsicos cargados")
        
        # Paso 2: Entrenar modelos
        print("\n Paso 2: Entrenando modelos de recomendacin...")
        print(" Esto puede tomar 2-5 minutos...")
        
        if not recommender.train_models():
            print(" Error entrenando modelos")
            return False
        
        print(" Modelos entrenados exitosamente")
        
        # Verificar qu modelos estn disponibles
        content_based_ready = (
            hasattr(recommender, 'combined_features') and 
            recommender.combined_features is not None
        )
        
        collaborative_ready = (
            hasattr(recommender, 'collaborative_model') and 
            recommender.collaborative_model is not None
        )
        
        print(f"   - Content-based model: {' Listo' if content_based_ready else ' Error'}")
        print(f"   - Collaborative model: {' Listo' if collaborative_ready else ' Datos insuficientes'}")
        
        # Paso 3: Pruebas rpidas
        print("\n Paso 3: Pruebas del sistema...")
        
        # Prueba de recomendaciones content-based
        print("   Probando content-based recommendations...")
        content_recs = recommender.get_content_based_recommendations(n_recs=3)
        
        if content_recs:
            print("    Content-based funcionando:")
            for i, rec in enumerate(content_recs[:2], 1):
                print(f"     {i}. {rec['name']} ({rec['destination']}) - {rec['rating']}")
        
        # Prueba de recomendaciones hbridas
        print("   Probando recomendaciones hbridas...")
        test_preferences = {
            'categories': ['cultura'],
            'max_price': 100,
            'min_rating': 4.0
        }
        
        hybrid_recs = recommender.get_hybrid_recommendations(
            user_preferences=test_preferences,
            n_recs=3
        )
        
        if hybrid_recs:
            print("    Hbridas funcionando:")
            for i, rec in enumerate(hybrid_recs[:2], 1):
                explanation = rec.get('explanation', 'Sin explicacin')[:60] + "..."
                print(f"     {i}. {rec['name']} - {explanation}")
        
        # Paso 4: Guardar modelos
        print("\n Paso 4: Guardando modelos...")
        if not recommender.save_models():
            print(" Error guardando modelos")
            return False
        
        print(" Modelos guardados exitosamente")
        print(f"   - Ubicacin: {settings.MODELS_DIR}")
        
        # Paso 5: Estadsticas finales
        print("\n Paso 5: Estadsticas del sistema...")
        
        categories = recommender.experiences_df['Category'].nunique()
        destinations = recommender.experiences_df['Destination'].nunique()
        avg_rating = recommender.experiences_df['Rating'].mean()
        
        print(f"   - Categoras disponibles: {categories}")
        print(f"   - Destinos cubiertos: {destinations}")
        print(f"   - Rating promedio: {avg_rating:.2f}")
        
        if hasattr(recommender, 'combined_features') and recommender.combined_features is not None:
            print(f"   - Features extradas: {recommender.combined_features.shape[1]:,}")
        
        if hasattr(recommender, 'user_item_matrix_filtered') and recommender.user_item_matrix_filtered is not None:
            print(f"   - Experiencias en collaborative model: {recommender.user_item_matrix_filtered.shape[1]:,}")
        
        print("\n" + "=" * 70)
        print(" ENTRENAMIENTO COMPLETADO EXITOSAMENTE")
        print("=" * 70)
        print()
        print(" Resumen:")
        print(f"    Experiencias procesadas: {len(recommender.experiences_df):,}")
        print(f"    Modelos entrenados: Content-based + {'Collaborative' if collaborative_ready else 'Solo Content-based'}")
        print(f"    Algoritmos disponibles: Hbrido, Content-based, {'Collaborative' if collaborative_ready else 'N/A'}")
        print()
        print(" Siguiente paso: Ejecutar API con 'python run_recommender_api.py'")
        print(" Documentacin: http://localhost:8003/docs")
        
        return True
        
    except Exception as e:
        logger.error(f"Error en entrenamiento: {e}")
        print(f" Error crtico: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)