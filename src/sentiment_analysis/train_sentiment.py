"""
Script para entrenar/procesar anlisis de sentimientos
"""

import sys
import os
import logging
from pathlib import Path

# Aadir el directorio src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from .bert_sentiment import MultilingualSentimentAnalyzer
from config.settings import settings

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Script principal de procesamiento de sentimientos"""
    
    print("TUI Sentiment Analysis - Procesamiento de Reviews")
    print("=" * 60)
    print("MODO OPTIMIZADO: Maximo 5K reviews para evitar problemas de memoria")
    print("=" * 60)
    
    try:
        # Crear instancia del analizador
        analyzer = MultilingualSentimentAnalyzer()
        
        # Paso 1: Cargar modelo
        print(" Paso 1: Cargando modelo BERT multilinge...")
        if not analyzer.load_model('multilingual'):
            print(" Error cargando modelo")
            return False
        
        print(" Modelo cargado exitosamente")
        print(f"   - Modelo actual: {analyzer.current_model}")
        print(f"   - Cache dir: {analyzer.model_cache_dir}")
        
        # Paso 2: Verificar si ya hay resultados procesados
        print("\n Paso 2: Verificando resultados existentes...")
        processed_reviews, dest_summary = analyzer.load_cached_results()
        
        if processed_reviews is not None and not processed_reviews.empty:
            print(" Encontrados resultados previamente procesados")
            print(f"   - Reviews procesadas: {len(processed_reviews):,}")
            
            if dest_summary:
                print(f"   - Destinos analizados: {len(dest_summary)}")
                
                # Mostrar resumen por destino
                print("\n Resumen de sentimientos por destino:")
                for dest, data in dest_summary.items():
                    sentiment_score = data['sentiment_score']
                    total_reviews = data['total_reviews']
                    predominant = data['predominant_sentiment']
                    
                    score_emoji = "" if sentiment_score > 0.7 else "" if sentiment_score > 0.5 else "" if sentiment_score > 0.3 else ""
                    
                    print(f"   {score_emoji} {dest}: {sentiment_score:.3f} ({predominant}) - {total_reviews} reviews")
            
            print("\nDatos previamente procesados encontrados.")
            print("Usando datos existentes para continuar pruebas rapidamente...")
            return True
        
        # Paso 3: Procesar reviews
        print("\nPaso 3: Procesando dataset de reviews...")
        print("OPTIMIZADO: Maximo 5K reviews, tiempo estimado 10-15 minutos...")
        print("Gestion inteligente de memoria para evitar pantalla azul...")
        
        processed_reviews = analyzer.process_reviews_dataset()
        
        if processed_reviews.empty:
            print(" Error procesando reviews")
            return False
        
        print(f" Reviews procesadas: {len(processed_reviews):,}")
        
        # Mostrar distribucin general
        sentiment_dist = processed_reviews['sentiment'].value_counts()
        print("\n Distribucin general de sentimientos:")
        for sentiment, count in sentiment_dist.items():
            percentage = (count / len(processed_reviews)) * 100
            emoji = "" if sentiment == "POSITIVE" else "" if sentiment == "NEGATIVE" else ""
            print(f"   {emoji} {sentiment}: {count:,} ({percentage:.1f}%)")
        
        # Paso 4: Generar resumen por destinos
        print("\n Paso 4: Generando resumen por destinos...")
        dest_summary = analyzer.get_destination_sentiment_summary(processed_reviews)
        
        if dest_summary:
            print(f" Resumen generado para {len(dest_summary)} destinos")
            
            # Mostrar top destinos por sentiment
            sorted_destinations = sorted(
                dest_summary.items(), 
                key=lambda x: x[1]['sentiment_score'], 
                reverse=True
            )
            
            print("\n Top 5 destinos mejor valorados:")
            for dest, data in sorted_destinations[:5]:
                score = data['sentiment_score']
                reviews = data['total_reviews']
                predominant = data['predominant_sentiment']
                
                print(f"   1. {dest}: {score:.3f} ({predominant}) - {reviews} reviews")
        
        # Paso 5: Guardar resultados
        print("\n Paso 5: Guardando resultados...")
        if not analyzer.save_results(processed_reviews, dest_summary):
            print(" Error guardando resultados")
            return False
        
        print(" Resultados guardados exitosamente")
        print(f"   - Ubicacin: {settings.DATA_PROCESSED_DIR}")
        
        # Paso 6: Prueba rpida del anlisis
        print("\n Paso 6: Prueba rpida del sistema...")
        
        test_texts = [
            "Me encant este lugar, el servicio fue excelente",
            "Muy caro y el personal no fue amable",
            "Est bien, nada especial pero tampoco malo"
        ]
        
        for i, text in enumerate(test_texts, 1):
            result = analyzer.analyze_single_text(text)
            sentiment = result.get('sentiment', 'UNKNOWN')
            confidence = result.get('confidence', 0.0)
            
            emoji = "" if sentiment == "POSITIVE" else "" if sentiment == "NEGATIVE" else ""
            print(f"   {i}. '{text}'  {emoji} {sentiment} ({confidence:.3f})")
        
        print("\n" + "=" * 60)
        print(" PROCESAMIENTO COMPLETADO EXITOSAMENTE")
        print("=" * 60)
        print()
        print(" Resumen:")
        print(f"📊    Reviews analizadas: {len(processed_reviews):,}")
        print(f"🎯    Destinos procesados: {len(dest_summary) if dest_summary else 0}")
        print(f"🤖    Modelo utilizado: {analyzer.current_model}")
        print(f"💾    Entradas en cache: {len(analyzer.sentiment_cache):,}")
        print(f"⚡    Memoria optimizada: Lotes de 8, máximo 5K reviews")
        print()
        print("✅ ENTRENAMIENTO COMPLETADO SIN PROBLEMAS DE MEMORIA")
        print("📋 Siguiente paso: Ejecutar API con 'python run_sentiment_api.py'")
        
        return True
        
    except Exception as e:
        logger.error(f"Error en procesamiento: {e}")
        print(f" Error crtico: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)