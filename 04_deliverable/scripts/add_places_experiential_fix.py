#!/usr/bin/env python3
"""
🎯 TUI Agent - FIX Integración Places Experiencial CORRECTO
📅 Fecha: 15 Septiembre 2025
🎯 Objetivo: TOP 3 lugares por CADA experiencia (NO dominante)

Corrección crítica: eliminar dominant_category → top_places_by_experience
"""

import sys
import os
import logging
from typing import Dict, List, Any, Optional
import pymongo
from urllib.parse import quote_plus
from datetime import datetime

# Agregar src al path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer

class ExperientialPlacesFixIntegrator:
    """
    Integrador CORREGIDO - TOP 3 por cada experiencia
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.absa_analyzer = None
        self.mongodb_client = None
        self.db = None

        # MAPEO category_key → experience_name (CRÍTICO)
        self.experience_mapping = {
            # Cultural experiences
            "museum": "cultural",
            "art_gallery": "cultural",
            "historic_site": "cultural",
            "cultural_landmark": "cultural",
            "performing_arts_theater": "cultural",
            "cultural": "cultural",

            # Gastronomic experiences
            "restaurant": "gastronomic",
            "cafe": "gastronomic",
            "bakery": "gastronomic",
            "food_market": "gastronomic",
            "gastronomic": "gastronomic",

            # Nature/Adventure experiences
            "park": "nature_adventure",
            "hiking_trail": "nature_adventure",
            "natural_area": "nature_adventure",
            "rv_park": "nature_adventure",
            "nature_adventure": "nature_adventure",

            # Health/Wellness experiences
            "spa": "health_wellness",
            "wellness_center": "health_wellness",
            "gym": "health_wellness",
            "health_wellness": "health_wellness",

            # Sports experiences
            "sports_venue": "sports",
            "sports_complex": "sports",
            "sports": "sports",

            # Shopping experiences
            "shopping_mall": "shopping",
            "store": "shopping",
            "shopping": "shopping",

            # Entertainment
            "casino": "entertainment_recreation",
            "entertainment_venue": "entertainment_recreation",
            "entertainment_recreation": "entertainment_recreation",

            # Aquatic
            "beach": "aquatic",
            "aquatic": "aquatic",

            # Religious
            "place_of_worship": "religious",
            "religious": "religious"
        }

    def _setup_logger(self):
        """Configurar logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def initialize_components(self):
        """Inicializar ABSA y MongoDB"""
        try:
            # Inicializar ABSA
            self.logger.info("🧠 Inicializando ABSA Analyzer...")
            self.absa_analyzer = HybridABSAAnalyzer(confidence_threshold=0.75)

            # Conectar MongoDB
            self.logger.info("🔧 Conectando a MongoDB...")
            self._connect_mongodb()

            return True

        except Exception as e:
            self.logger.error(f"❌ Error inicializando: {e}")
            return False

    def _connect_mongodb(self):
        """Conectar a MongoDB"""
        try:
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

    def fix_experiential_structure(self):
        """
        CORREGIR estructura places_data: dominant_category → top_places_by_experience
        """
        self.logger.info("🔧 INICIANDO FIX EXPERIENCIAL...")

        patterns_collection = self.db.province_monthly_patterns
        places_collection = self.db.places

        # Contar documentos
        total_patterns = patterns_collection.count_documents({})
        self.logger.info(f"📊 Patterns total: {total_patterns}")

        # Procesar por provincia (optimización cache)
        processed = 0
        province_cache = {}

        for pattern_doc in patterns_collection.find({}):
            try:
                provincia = pattern_doc['provincia']
                mes = pattern_doc['mes']

                # Cache por provincia
                if provincia not in province_cache:
                    self.logger.info(f"🔄 Procesando provincia: {provincia}")
                    province_cache[provincia] = self._build_experiential_data(provincia, places_collection)

                # Usar datos cacheados
                experiential_data = province_cache[provincia]

                # ACTUALIZAR con estructura CORREGIDA
                result = patterns_collection.update_one(
                    {"_id": pattern_doc['_id']},
                    {"$set": {"places_data": experiential_data}}
                )

                if result.modified_count > 0:
                    processed += 1

                # Log progreso
                if processed % 50 == 0:
                    progress = (processed / total_patterns) * 100
                    self.logger.info(f"📈 Progreso: {processed}/{total_patterns} ({progress:.1f}%)")

            except Exception as e:
                self.logger.error(f"❌ Error procesando {pattern_doc.get('_id')}: {e}")

        self.logger.info(f"🎉 FIX COMPLETADO: {processed} documentos actualizados")
        return processed

    def _build_experiential_data(self, provincia: str, places_collection) -> Dict[str, Any]:
        """
        CONSTRUIR estructura experiencial CORRECTA
        """
        try:
            # Buscar lugares de la provincia
            lugares_query = {"province_name": provincia}
            lugares_cursor = places_collection.find(lugares_query)
            lugares_raw = list(lugares_cursor)

            if not lugares_raw:
                # Intentar variaciones de nombre
                lugares_raw = self._try_province_variations(provincia, places_collection)

            if not lugares_raw:
                return self._get_empty_experiential_data()

            # AGRUPAR por experiencia (CORRECTO)
            places_by_experience = {}

            for lugar in lugares_raw:
                category_key = lugar.get("category_key", "unknown")

                # Mapear category_key → experience_name
                experience_name = self.experience_mapping.get(category_key, "other")

                if experience_name not in places_by_experience:
                    places_by_experience[experience_name] = []

                places_by_experience[experience_name].append(lugar)

            # GENERAR TOP 3 por cada experiencia (CORRECTO)
            top_places_by_experience = {}
            places_by_category_count = {}
            total_reviews_processed = 0

            for experience_name, experience_places in places_by_experience.items():
                if len(experience_places) == 0:
                    continue

                # Ordenar por rating dentro de esta experiencia
                sorted_places = sorted(
                    experience_places,
                    key=lambda x: (x.get("rating") or 0),
                    reverse=True
                )

                # TOP 3 de esta experiencia específica
                top_3_places = []

                for place in sorted_places[:3]:
                    processed_place, review_count = self._process_place_with_absa(place)
                    top_3_places.append(processed_place)
                    total_reviews_processed += review_count

                # Guardar TOP 3 por experiencia
                top_places_by_experience[experience_name] = top_3_places
                places_by_category_count[experience_name] = len(experience_places)

            # ESTRUCTURA CORREGIDA (sin dominant_category)
            experiential_data = {
                "total_places": len(lugares_raw),
                "places_by_category": places_by_category_count,
                "top_places_by_experience": top_places_by_experience,  # ← CORRECCIÓN CRÍTICA
                "experience_score": self._calculate_global_experience_score(top_places_by_experience),
                "absa_summary": {
                    "total_reviews_processed": total_reviews_processed,
                    "absa_framework": self.absa_analyzer.framework if self.absa_analyzer else "none"
                },
                "processing_metadata": {
                    "structure_version": "experiential_corrected_v2",
                    "processing_date": datetime.now().isoformat(),
                    "experiences_available": len(top_places_by_experience),
                    "data_source": "mongodb_places_experiential_fixed"
                }
            }

            return experiential_data

        except Exception as e:
            self.logger.warning(f"⚠️ Error construyendo datos experienciales para {provincia}: {e}")
            return self._get_empty_experiential_data()

    def _process_place_with_absa(self, lugar_raw: Dict) -> tuple:
        """Procesar lugar con ABSA (sin cambios del original)"""
        try:
            category_raw = lugar_raw.get("category_key", "unknown")

            lugar_base = {
                "name": lugar_raw.get("name", "Sin nombre")[:100],
                "category": category_raw,
                "place_type": lugar_raw.get("place_type", "unknown"),
                "rating": float(lugar_raw.get("rating") or 0.0),
                "review_count": lugar_raw.get("review_count", 0),
                "address": lugar_raw.get("address", "")[:150],
            }

            # Procesar reviews con ABSA
            reviews = lugar_raw.get("reviews", [])
            reviews_count = 0

            if reviews and len(reviews) > 0:
                reviews_to_process = reviews[:5]  # Max 5 reviews

                reviews_for_absa = []
                for review in reviews_to_process:
                    if isinstance(review, dict) and "originalText" in review:
                        review_text = review["originalText"][:500]
                        if len(review_text.strip()) > 10:
                            reviews_for_absa.append({"text": review_text})

                if reviews_for_absa:
                    processed_reviews = self.absa_analyzer.batch_analyze_reviews(
                        reviews_for_absa,
                        category=category_raw
                    )

                    reviews_count = len(processed_reviews)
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
        """Agregar sentimientos por aspecto (sin cambios del original)"""
        aspect_counts = {}

        for review in processed_reviews:
            aspects = review.get("aspects", {})
            for aspect, sentiment in aspects.items():
                if aspect not in aspect_counts:
                    aspect_counts[aspect] = {"positive": 0, "neutral": 0, "negative": 0}

                aspect_counts[aspect][sentiment] = aspect_counts[aspect].get(sentiment, 0) + 1

        sentiment_summary = {}
        for aspect, counts in aspect_counts.items():
            total = sum(counts.values())
            if total > 0:
                dominant_sentiment = max(counts.items(), key=lambda x: x[1])[0]
                sentiment_summary[aspect] = dominant_sentiment

        return sentiment_summary

    def _calculate_global_experience_score(self, top_places_by_experience: Dict) -> float:
        """Calcular score global basado en todas las experiencias"""
        if not top_places_by_experience:
            return 0.0

        total_ratings = []
        for experience_name, places_list in top_places_by_experience.items():
            for place in places_list:
                rating = place.get("rating", 0)
                if rating > 0:
                    total_ratings.append(rating)

        if not total_ratings:
            return 0.5

        avg_rating = sum(total_ratings) / len(total_ratings)
        normalized_score = (avg_rating - 1) / 4  # 1-5 → 0-1

        # Bonus por diversidad de experiencias
        diversity_bonus = min(0.2, len(top_places_by_experience) * 0.03)

        final_score = normalized_score + diversity_bonus
        return round(min(1.0, max(0.0, final_score)), 3)

    def _try_province_variations(self, provincia: str, places_collection) -> List[Dict]:
        """Intentar variaciones del nombre de provincia"""
        variations = {
            "A Coruna": ["A Coruña", "La Coruña", "Coruña"],
            "Alava": ["Álava", "Araba"],
            "Asturias": ["Principado de Asturias"],
            "Cadiz": ["Cádiz"],
            "Castellon": ["Castellón"],
            "Cordoba": ["Córdoba"],
            "Girona": ["Gerona"],
            "Jaen": ["Jaén"],
            "Leon": ["León"],
            "Lerida": ["Lérida", "Lleida"],
            "Malaga": ["Málaga"],
            "Murcia": ["Región de Murcia"],
            "Navarra": ["Comunidad Foral de Navarra"],
            "Rioja": ["La Rioja"],
            "Santa Cruz de Tenerife": ["Tenerife", "Canarias"],
            "Las Palmas": ["Las Palmas de Gran Canaria", "Gran Canaria", "Canarias"]
        }

        provincia_variations = variations.get(provincia, [provincia])

        for var in provincia_variations:
            lugares = list(places_collection.find({"province_name": var}))
            if lugares:
                self.logger.info(f"✅ Places encontrados para {provincia} usando: {var}")
                return lugares

        return []

    def _get_empty_experiential_data(self) -> Dict[str, Any]:
        """Datos experienciales vacíos"""
        return {
            "total_places": 0,
            "places_by_category": {},
            "top_places_by_experience": {},  # ← ESTRUCTURA CORREGIDA
            "experience_score": 0.0,
            "absa_summary": {
                "total_reviews_processed": 0,
                "absa_framework": "none"
            },
            "processing_metadata": {
                "structure_version": "experiential_corrected_v2",
                "processing_date": datetime.now().isoformat(),
                "experiences_available": 0,
                "data_source": "no_places_found"
            }
        }

    def verify_experiential_fix(self):
        """Verificar que el fix funcionó correctamente"""
        self.logger.info("🔍 Verificando fix experiencial...")

        collection = self.db.province_monthly_patterns

        # Contar documentos con estructura nueva
        with_new_structure = collection.count_documents({
            "places_data.top_places_by_experience": {"$exists": True}
        })

        with_old_structure = collection.count_documents({
            "places_data.dominant_category": {"$exists": True}
        })

        total_docs = collection.count_documents({})

        self.logger.info(f"📊 Total documentos: {total_docs}")
        self.logger.info(f"✅ Con estructura NUEVA: {with_new_structure}")
        self.logger.info(f"❌ Con estructura ANTIGUA: {with_old_structure}")

        # Mostrar ejemplos de estructura nueva
        examples = collection.find({
            "places_data.top_places_by_experience": {"$exists": True}
        }).limit(3)

        self.logger.info("🏛️ Ejemplos estructura CORREGIDA:")
        for doc in examples:
            places_data = doc['places_data']
            top_places = places_data.get('top_places_by_experience', {})

            self.logger.info(f"📋 {doc['provincia']} {doc['mes_nombre']}:")
            self.logger.info(f"     Experiencias disponibles: {len(top_places)}")

            for exp_name, places_list in top_places.items():
                self.logger.info(f"     {exp_name}: {len(places_list)} lugares TOP")
                if places_list:
                    top_place = places_list[0]
                    self.logger.info(f"       → {top_place.get('name', 'N/A')} ({top_place.get('rating', 0)}⭐)")

        return with_new_structure == total_docs

    def run(self):
        """Ejecutar fix completo"""
        self.logger.info("🔧 INICIANDO FIX EXPERIENCIAL COMPLETO")
        self.logger.info("="*70)

        try:
            # Paso 1: Inicializar
            if not self.initialize_components():
                return False

            # Paso 2: Aplicar fix
            processed = self.fix_experiential_structure()
            if processed == 0:
                self.logger.error("❌ No se procesaron documentos")
                return False

            # Paso 3: Verificar
            verification_ok = self.verify_experiential_fix()

            # Resumen final
            self.logger.info("="*70)
            if verification_ok:
                self.logger.info("🎉 ¡FIX EXPERIENCIAL COMPLETADO!")
                self.logger.info(f"📊 Documentos corregidos: {processed}")
                self.logger.info("✅ Estructura top_places_by_experience aplicada")
                self.logger.info("🎯 Escenarios I, J, K, L listos para funcionar")
                return True
            else:
                self.logger.error("❌ Verificación falló - revisar fix")
                return False

        except Exception as e:
            self.logger.error(f"❌ Error en fix experiencial: {e}")
            return False

        finally:
            if self.mongodb_client:
                self.mongodb_client.close()

def main():
    """Función principal"""
    fixer = ExperientialPlacesFixIntegrator()
    success = fixer.run()

    if success:
        print("\n🎉 ¡ÉXITO! Fix experiencial aplicado correctamente")
        print("🎯 Escenarios I, J, K, L ahora funcionarán correctamente")
        return 0
    else:
        print("\n❌ ERROR: El fix experiencial falló")
        return 1

if __name__ == "__main__":
    exit(main())