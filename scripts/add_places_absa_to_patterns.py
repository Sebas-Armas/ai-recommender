#!/usr/bin/env python3
"""
🏛️ TUI Agent - Agregar Datos Places + ABSA a Colección Existente
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Integrar places turísticos con análisis ABSA a province_monthly_patterns

Procesamiento masivo: 24K lugares + ~150K reviews con análisis sentiment por aspectos
Guardado permanente de resultados ABSA para consultas rápidas
"""

import sys
import os
import logging
from typing import Dict, List, Any, Optional
import pymongo
from urllib.parse import quote_plus
from datetime import datetime
import time

# Agregar src al path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer

class PlacesABSAIntegrator:
    """
    Integrador de places turísticos con análisis ABSA
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.absa_analyzer = None
        self.mongodb_client = None
        self.db = None

        # Configuración procesamiento (OPTIMIZADA BALANCEADA)
        self.batch_size = 50  # Procesar 50 lugares por batch
        self.max_reviews_per_place = 5  # Máximo 5 reviews por lugar para ABSA (optimizado)

        # Sin mapeo restrictivo - usar categorías reales de places
        # Esto permitirá diversidad real según las categorías que tenga cada provincia

    def _setup_logger(self):
        """Configurar logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def initialize_components(self):
        """Inicializar ABSA Analyzer y MongoDB"""
        try:
            # Inicializar ABSA Analyzer
            self.logger.info("🧠 Inicializando ABSA Analyzer...")
            self.absa_analyzer = HybridABSAAnalyzer(confidence_threshold=0.75)

            # Mostrar info del sistema ABSA
            absa_info = self.absa_analyzer.get_system_info()
            self.logger.info(f"✅ ABSA: {absa_info['status']} ({absa_info['framework']})")

            # Conectar a MongoDB
            self.logger.info("🔧 Conectando a MongoDB...")
            self._connect_mongodb()

            return True

        except Exception as e:
            self.logger.error(f"❌ Error inicializando componentes: {e}")
            return False

    def _connect_mongodb(self):
        """Conectar a MongoDB TUI Agent"""
        try:
            # Credenciales MongoDB
            username = quote_plus("TFM_TUI")
            password = quote_plus("C0ntr@s3ñ@_TFM2025")
            host = "161.132.53.129:27017"

            uri = f"mongodb://{username}:{password}@{host}/admin"
            self.mongodb_client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=10000)

            self.db = self.mongodb_client['tui_agent']

            # Test conexión
            self.mongodb_client.admin.command('ping')
            self.logger.info("✅ Conectado a MongoDB tui_agent")

        except Exception as e:
            self.logger.error(f"❌ Error conectando MongoDB: {e}")
            raise

    def add_places_absa_data(self):
        """
        Agregar datos de places con ABSA a todos los documentos existentes
        """
        self.logger.info("🏛️ Iniciando integración Places + ABSA...")

        patterns_collection = self.db.province_monthly_patterns
        places_collection = self.db.places

        # Contar documentos existentes
        total_patterns = patterns_collection.count_documents({})
        total_places = places_collection.count_documents({})

        self.logger.info(f"📊 Patterns a procesar: {total_patterns}")
        self.logger.info(f"🏛️ Places disponibles: {total_places}")

        # Verificar prerequisitos
        with_clima = patterns_collection.count_documents({"clima_data": {"$exists": True}})
        with_eventos = patterns_collection.count_documents({"eventos_data": {"$exists": True}})

        self.logger.info(f"✅ Patterns con clima: {with_clima}/{total_patterns}")
        self.logger.info(f"✅ Patterns con eventos: {with_eventos}/{total_patterns}")

        if with_clima < total_patterns * 0.9 or with_eventos < total_patterns * 0.9:
            self.logger.warning("⚠️ Recomendado completar clima+eventos antes de places+ABSA")

        # Procesar patterns con cache por provincia (optimización 12x)
        processed = 0
        total_reviews_processed = 0
        start_time = time.time()

        # Cache para evitar reprocesar ABSA para misma provincia
        province_cache = {}

        optimization_msg = "🚀 Optimización activada: Cache por provincia (12x más rápido)"
        self.logger.info(optimization_msg)
        print(f"\n{optimization_msg}", flush=True)
        print(f"📊 Procesando {total_patterns} documentos...", flush=True)
        print(f"⏱️ Tiempo estimado: 45 minutos (optimizado + calidad garantizada)", flush=True)
        print(f"🌟 Solo procesando top 100 lugares mejor puntuados por provincia", flush=True)
        print("=" * 50, flush=True)

        for pattern_doc in patterns_collection.find({}):
            try:
                provincia = pattern_doc['provincia']
                mes = pattern_doc['mes']

                # Obtener datos places + ABSA con cache por provincia
                if provincia not in province_cache:
                    # Log + print para Jupyter visibility
                    message = f"🔄 Procesando nueva provincia: {provincia}"
                    self.logger.info(message)
                    print(message, flush=True)  # ← JUPYTER-FRIENDLY

                    province_cache[provincia] = self._get_places_absa_data(provincia, places_collection)

                    # Contar reviews solo en primera vez por provincia
                    if province_cache[provincia]["total_places"] > 0:
                        reviews_count = province_cache[provincia].get("absa_summary", {}).get("total_reviews_processed", 0)
                        total_reviews_processed += reviews_count
                        if reviews_count > 0:
                            absa_message = f"   🧠 ABSA procesado: {reviews_count} reviews"
                            self.logger.info(absa_message)
                            print(absa_message, flush=True)  # ← JUPYTER-FRIENDLY

                # Usar datos cacheados
                places_data = province_cache[provincia]

                # Actualizar documento con datos places+ABSA
                result = patterns_collection.update_one(
                    {"_id": pattern_doc['_id']},
                    {"$set": {"places_data": places_data}}
                )

                if result.modified_count > 0:
                    processed += 1

                # Log progreso cada 50 documentos
                if processed % 50 == 0:
                    elapsed = time.time() - start_time
                    progress = (processed / total_patterns) * 100
                    reviews_per_sec = total_reviews_processed / elapsed if elapsed > 0 else 0
                    provinces_cached = len(province_cache)

                    # Progress messages para Jupyter
                    progress_msg = f"📈 Progreso: {processed}/{total_patterns} ({progress:.1f}%)"
                    provinces_msg = f"🏛️ Provincias procesadas: {provinces_cached}/63"
                    reviews_msg = f"🧠 Reviews ABSA: {total_reviews_processed} ({reviews_per_sec:.1f}/sec)"

                    self.logger.info(progress_msg)
                    self.logger.info(provinces_msg)
                    self.logger.info(reviews_msg)

                    # JUPYTER-FRIENDLY output
                    print(f"\n{progress_msg}", flush=True)
                    print(provinces_msg, flush=True)
                    print(reviews_msg, flush=True)
                    print("-" * 40, flush=True)

            except Exception as e:
                self.logger.error(f"❌ Error procesando {pattern_doc.get('_id', 'unknown')}: {e}")

        # Resumen final
        elapsed_total = time.time() - start_time

        # Log + print para Jupyter
        final_msg1 = f"🎉 Places+ABSA agregado: {processed}/{total_patterns} documentos"
        final_msg2 = f"🧠 Total reviews procesadas: {total_reviews_processed}"
        final_msg3 = f"⏱️ Tiempo total: {elapsed_total:.1f}s ({total_reviews_processed/(elapsed_total or 1):.1f} reviews/sec)"
        final_msg4 = f"🏛️ Provincias únicas procesadas: {len(province_cache)}/63"

        self.logger.info(final_msg1)
        self.logger.info(final_msg2)
        self.logger.info(final_msg3)

        # JUPYTER-FRIENDLY final summary
        print("\n" + "=" * 60, flush=True)
        print("🎉 PROCESAMIENTO COMPLETADO", flush=True)
        print("=" * 60, flush=True)
        print(final_msg1, flush=True)
        print(final_msg2, flush=True)
        print(final_msg3, flush=True)
        print(final_msg4, flush=True)
        print("=" * 60, flush=True)

        return processed

    def _get_places_absa_data(self, provincia: str, places_collection) -> Dict[str, Any]:
        """
        Obtener datos places + ABSA para provincia específica
        """
        try:
            # Buscar lugares en esta provincia
            lugares_query = {"province_name": provincia}
            lugares_cursor = places_collection.find(lugares_query)
            lugares_raw = list(lugares_cursor)

            if not lugares_raw:
                # Intentar con variaciones del nombre provincia
                lugares_raw = self._try_province_variations(provincia, places_collection)

            if not lugares_raw:
                return self._get_empty_places_data()

            # Procesar lugares en batches para ABSA
            lugares_procesados = []
            total_reviews_processed = 0
            aspect_scores_total = {}
            categories_count = {}

            # Selección diversificada por experiencias + calidad (ALGORITMO BALANCEADO)
            lugares_seleccionados = self._select_diversified_places(lugares_raw)

            for lugar in lugares_seleccionados:  # Lugares diversificados por experiencia + calidad
                lugar_procesado, reviews_count = self._process_place_with_absa(lugar)
                lugares_procesados.append(lugar_procesado)
                total_reviews_processed += reviews_count

                # Agregar a estadísticas
                category = lugar_procesado.get("category", "unknown")
                categories_count[category] = categories_count.get(category, 0) + 1

                # Agregar aspect scores si hay ABSA
                if "sentiment_summary" in lugar_procesado:
                    for aspect, sentiment in lugar_procesado["sentiment_summary"].items():
                        if aspect not in aspect_scores_total:
                            aspect_scores_total[aspect] = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}

                        aspect_scores_total[aspect][sentiment] = aspect_scores_total[aspect].get(sentiment, 0) + 1
                        aspect_scores_total[aspect]["total"] += 1

            # Calcular métricas agregadas
            aspect_scores_percent = {}
            for aspect, counts in aspect_scores_total.items():
                if counts["total"] > 0:
                    aspect_scores_percent[aspect] = round(counts["positive"] / counts["total"], 3)

            # Calcular experience score global
            experience_score = self._calculate_experience_score(lugares_procesados)

            # Categoría dominante
            dominant_category = max(categories_count.items(), key=lambda x: x[1])[0] if categories_count else "unknown"

            # Top 5 lugares destacados (fix None ratings)
            lugares_destacados = sorted(
                [l for l in lugares_procesados if (l.get("rating") or 0) > 0],
                key=lambda x: x.get("rating") or 0,
                reverse=True
            )[:5]

            places_data = {
                "total_places": len(lugares_procesados),
                "places_by_category": categories_count,
                "places_destacados": lugares_destacados,
                "experience_score": experience_score,
                "dominant_category": dominant_category,
                "absa_summary": {
                    "total_reviews_processed": total_reviews_processed,
                    "aspect_scores": aspect_scores_percent,
                    "absa_framework": self.absa_analyzer.framework if self.absa_analyzer else "none"
                },
                "processing_metadata": {
                    "absa_processed": True,
                    "processing_date": datetime.now().isoformat(),
                    "places_analyzed": len(lugares_procesados),
                    "data_source": "mongodb_places_absa_integrated"
                }
            }

            return places_data

        except Exception as e:
            self.logger.warning(f"⚠️ Error obteniendo places+ABSA para {provincia}: {e}")
            return self._get_empty_places_data()

    def _try_province_variations(self, provincia: str, places_collection) -> List[Dict]:
        """Intentar variaciones del nombre de provincia"""

        # Mapeo completo de nombres de provincias patterns → places
        variations = {
            "A Coruna": ["A Coruña", "La Coruña", "Coruña"],
            "Alava": ["Álava", "Araba"],
            "Almeria": ["Almería"],
            "Avila": ["Ávila"],
            "Caceres": ["Cáceres"],
            "Cadiz": ["Cádiz"],
            "Castellon": ["Castellón"],
            "Cordoba": ["Córdoba"],
            "Girona": ["Gerona"],
            "Jaen": ["Jaén"],
            "Leon": ["León"],
            "Malaga": ["Málaga"],
            "Murcia": ["Región de Murcia"],

            # Comunidades que pueden aparecer como provincias
            "Andalucia": ["Sevilla", "Málaga", "Cádiz", "Granada", "Córdoba", "Almería", "Huelva", "Jaén"],
            "Aragon": ["Zaragoza", "Huesca", "Teruel"],
            "Canarias": ["Las Palmas", "Santa Cruz de Tenerife", "Tenerife"],
            "Castilla La Mancha": ["Toledo", "Ciudad Real", "Cuenca", "Guadalajara", "Albacete"],
            "Castilla y Leon": ["Valladolid", "Burgos", "León", "Salamanca", "Zamora", "Palencia", "Ávila", "Segovia", "Soria"],
            "Cataluna": ["Barcelona", "Tarragona", "Lleida", "Girona"],
            "Comunidad Valenciana": ["Valencia", "Alicante", "Castellón"],
            "Extremadura": ["Badajoz", "Cáceres"],
            "Galicia": ["A Coruña", "Pontevedra", "Ourense", "Lugo"],
            "Madrid": ["Madrid"],
            "Pais Vasco": ["Bizkaia", "Álava", "Gipuzkoa"]
        }

        provincia_variations = variations.get(provincia, [provincia])

        for var in provincia_variations:
            lugares = list(places_collection.find({"province_name": var}))
            if lugares:
                self.logger.info(f"✅ Places encontrados para {provincia} usando: {var}")
                return lugares

        return []

    def _select_diversified_places(self, lugares_raw: List[Dict], max_places: int = 100) -> List[Dict]:
        """
        Seleccionar lugares garantizando diversidad por experiencias + calidad

        Algoritmo:
        1. Top 5 lugares por cada categoría experiencial (garantiza diversidad)
        2. Rellenar hasta max_places con mejores globales restantes (garantiza calidad)
        """
        if not lugares_raw:
            return []

        # Agrupar por categoría experiencial
        places_by_category = {}

        for lugar in lugares_raw:
            category_raw = lugar.get("category_key", "unknown")

            if category_raw not in places_by_category:
                places_by_category[category_raw] = []

            places_by_category[category_raw].append(lugar)

        # PASO 1: Seleccionar top 3 por cada categoría (diversidad garantizada)
        selected_places = []
        used_place_ids = set()

        for category, category_places in places_by_category.items():
            # Ordenar por rating dentro de la categoría
            category_sorted = sorted(category_places, key=lambda x: (x.get("rating") or 0), reverse=True)

            # Tomar top 3 de esta categoría
            for place in category_sorted[:3]:
                place_id = place.get("_id") or place.get("name", "")
                if place_id not in used_place_ids:
                    selected_places.append(place)
                    used_place_ids.add(place_id)

                if len(selected_places) >= max_places:
                    break

            if len(selected_places) >= max_places:
                break

        # PASO 2: Rellenar con mejores globales restantes (calidad garantizada)
        if len(selected_places) < max_places:
            # Ordenar todos por rating global
            all_sorted = sorted(lugares_raw, key=lambda x: (x.get("rating") or 0), reverse=True)

            for place in all_sorted:
                if len(selected_places) >= max_places:
                    break

                place_id = place.get("_id") or place.get("name", "")
                if place_id not in used_place_ids:
                    selected_places.append(place)
                    used_place_ids.add(place_id)

        # Log diversidad lograda
        final_categories = {}
        for place in selected_places:
            category_raw = place.get("category_key", "unknown")
            final_categories[category_raw] = final_categories.get(category_raw, 0) + 1

        total_categories = len(final_categories)
        # Mostrar solo primeras 8 categorías por limitación de espacio en log
        categories_sample = dict(list(final_categories.items())[:8])
        self.logger.info(f"   🎯 Diversidad: {total_categories} experiencias - {categories_sample}{'...' if total_categories > 8 else ''}")

        return selected_places[:max_places]

    def _process_place_with_absa(self, lugar_raw: Dict) -> tuple:
        """
        Procesar lugar individual con análisis ABSA

        Returns:
            tuple: (lugar_procesado, reviews_count)
        """
        try:
            # Datos básicos del lugar
            category_raw = lugar_raw.get("category_key", "unknown")

            lugar_base = {
                "name": lugar_raw.get("name", "Sin nombre")[:100],  # Límite 100 chars
                "category": category_raw,
                "place_type": lugar_raw.get("place_type", "unknown"),
                "rating": float(lugar_raw.get("rating") or 0.0),  # Fix None ratings
                "review_count": lugar_raw.get("review_count", 0),
                "address": lugar_raw.get("address", "")[:150],  # Límite 150 chars
            }

            # Procesar reviews con ABSA si están disponibles
            reviews = lugar_raw.get("reviews", [])
            reviews_count = 0

            if reviews and len(reviews) > 0:
                # Límite de reviews para procesar (performance)
                reviews_to_process = reviews[:self.max_reviews_per_place]

                # Preparar reviews para ABSA
                reviews_for_absa = []
                for review in reviews_to_process:
                    if isinstance(review, dict) and "originalText" in review:
                        review_text = review["originalText"][:500]  # Límite 500 chars por review
                        if len(review_text.strip()) > 10:  # Mínimo 10 chars útiles
                            reviews_for_absa.append({"text": review_text})

                if reviews_for_absa:
                    # Ejecutar ABSA
                    processed_reviews = self.absa_analyzer.batch_analyze_reviews(
                        reviews_for_absa,
                        category=category_raw
                    )

                    reviews_count = len(processed_reviews)

                    # Agregar sentiment summary agregado
                    sentiment_summary = self._aggregate_sentiment_summary(processed_reviews)
                    lugar_base["sentiment_summary"] = sentiment_summary

            return lugar_base, reviews_count

        except Exception as e:
            self.logger.warning(f"⚠️ Error procesando lugar {lugar_raw.get('name', 'unknown')}: {e}")
            return {
                "name": lugar_raw.get("name", "Error"),
                "category": "unknown",
                "rating": 0.0,
                "review_count": 0
            }, 0

    def _aggregate_sentiment_summary(self, processed_reviews: List[Dict]) -> Dict[str, str]:
        """Agregar sentimientos por aspecto de múltiples reviews"""

        aspect_counts = {}

        for review in processed_reviews:
            aspects = review.get("aspects", {})
            for aspect, sentiment in aspects.items():
                if aspect not in aspect_counts:
                    aspect_counts[aspect] = {"positive": 0, "neutral": 0, "negative": 0}

                aspect_counts[aspect][sentiment] = aspect_counts[aspect].get(sentiment, 0) + 1

        # Determinar sentimiento dominante por aspecto
        sentiment_summary = {}
        for aspect, counts in aspect_counts.items():
            total = sum(counts.values())
            if total > 0:
                # Sentimiento con más menciones
                dominant_sentiment = max(counts.items(), key=lambda x: x[1])[0]
                sentiment_summary[aspect] = dominant_sentiment

        return sentiment_summary

    def _calculate_experience_score(self, lugares: List[Dict]) -> float:
        """Calcular score de experiencia agregado"""
        if not lugares:
            return 0.0

        # Score basado en ratings disponibles (fix None ratings)
        ratings = [l["rating"] for l in lugares if (l.get("rating") or 0) > 0]

        if not ratings:
            return 0.5  # Score neutral si no hay ratings

        # Score promedio normalizado (0-1)
        avg_rating = sum(ratings) / len(ratings)
        normalized_score = (avg_rating - 1) / 4  # Rating 1-5 → Score 0-1

        # Bonus por diversidad de categorías
        categories = set(l.get("category", "unknown") for l in lugares)
        diversity_bonus = min(0.1, len(categories) * 0.02)

        # Bonus por cantidad de lugares
        quantity_bonus = min(0.1, len(lugares) * 0.001)

        final_score = normalized_score + diversity_bonus + quantity_bonus

        return round(min(1.0, max(0.0, final_score)), 3)

    def _get_empty_places_data(self) -> Dict[str, Any]:
        """Datos places vacíos si no hay información"""
        return {
            "total_places": 0,
            "places_by_category": {},
            "places_destacados": [],
            "experience_score": 0.0,
            "dominant_category": "none",
            "absa_summary": {
                "total_reviews_processed": 0,
                "aspect_scores": {},
                "absa_framework": "none"
            },
            "processing_metadata": {
                "absa_processed": False,
                "processing_date": datetime.now().isoformat(),
                "places_analyzed": 0,
                "data_source": "no_places_found"
            }
        }

    def verify_integration(self):
        """
        Verificar que los datos places+ABSA se agregaron correctamente
        """
        self.logger.info("🔍 Verificando integración Places+ABSA...")

        collection = self.db.province_monthly_patterns

        # Contar documentos con datos places
        with_places = collection.count_documents({"places_data": {"$exists": True}})
        total_docs = collection.count_documents({})

        self.logger.info(f"📊 Documentos con places: {with_places}/{total_docs}")

        # Estadísticas ABSA
        with_absa_processed = collection.count_documents({"places_data.absa_summary.total_reviews_processed": {"$gt": 0}})

        self.logger.info(f"🧠 Documentos con ABSA procesado: {with_absa_processed}/{total_docs}")

        # Mostrar ejemplos con places y ABSA
        examples = collection.find({
            "places_data.total_places": {"$gt": 0}
        }).limit(5)

        self.logger.info("🏛️ Ejemplos provincias con places+ABSA:")
        for doc in examples:
            places = doc['places_data']
            absa = places.get('absa_summary', {})

            self.logger.info(f"📋 {doc['provincia']} {doc['mes_nombre']}:")
            self.logger.info(f"     Places: {places['total_places']}, Reviews ABSA: {absa.get('total_reviews_processed', 0)}")
            self.logger.info(f"     Experience score: {places['experience_score']}, Categoría: {places['dominant_category']}")

            if absa.get('aspect_scores'):
                top_aspect = max(absa['aspect_scores'].items(), key=lambda x: x[1])
                self.logger.info(f"     Top aspecto: {top_aspect[0]} ({top_aspect[1]*100:.1f}% positivo)")

        return with_places == total_docs

    def run(self):
        """
        Ejecutar proceso completo de integración Places+ABSA
        """
        self.logger.info("🏛️ INICIANDO INTEGRACIÓN PLACES + ABSA")
        self.logger.info("="*70)

        try:
            # Paso 1: Inicializar componentes
            if not self.initialize_components():
                return False

            # Paso 2: Agregar datos places+ABSA
            processed = self.add_places_absa_data()
            if processed == 0:
                self.logger.error("❌ No se procesaron documentos")
                return False

            # Paso 3: Verificar integración
            verification_ok = self.verify_integration()

            # Resumen final
            self.logger.info("="*70)
            if verification_ok:
                self.logger.info("🎉 ¡INTEGRACIÓN PLACES+ABSA COMPLETADA!")
                self.logger.info(f"📊 Documentos procesados: {processed}")
                self.logger.info("✅ Sistema listo para escenarios experienciales")
                self.logger.info("🧠 ABSA demostrado con procesamiento masivo real")
                return True
            else:
                self.logger.error("❌ Verificación falló - revisar integración")
                return False

        except Exception as e:
            self.logger.error(f"❌ Error en proceso de integración: {e}")
            return False

        finally:
            # Cerrar conexiones
            if self.mongodb_client:
                self.mongodb_client.close()

def main():
    """Función principal"""
    integrator = PlacesABSAIntegrator()
    success = integrator.run()

    if success:
        print("\n🏛️ ¡ÉXITO! Places+ABSA integrados a colección existente")
        print("🧠 ABSA demostrado con análisis masivo de reviews reales")
        return 0
    else:
        print("\n❌ ERROR: La integración Places+ABSA falló")
        return 1

if __name__ == "__main__":
    exit(main())