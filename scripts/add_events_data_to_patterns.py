#!/usr/bin/env python3
"""
🎉 TUI Agent - Agregar Datos de Eventos a Colección Existente
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Agregar campos de eventos culturales informativos a province_monthly_patterns

Enriquece respuestas con contexto cultural SIN afectar rankings anti-saturación (objetivo TFM)
"""

import sys
import os
import logging
from typing import Dict, List, Any
import pymongo
from urllib.parse import quote_plus
from datetime import datetime

# Agregar src al path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from external_data_v5.events_manager import EventsManager

class EventsDataAdder:
    """
    Agregar datos de eventos culturales informativos a patrones existentes
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.events_manager = None
        self.mongodb_client = None
        self.db = None

        # Mapeo de meses español → inglés (MongoDB events usa inglés)
        self.month_es_to_en = {
            1: "January", 2: "February", 3: "March", 4: "April",
            5: "May", 6: "June", 7: "July", 8: "August",
            9: "September", 10: "October", 11: "November", 12: "December"
        }

        # Mapeo de meses español nombres
        self.month_names_es = {
            1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
            5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
            9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
        }

        # Scoring cultural por categoría
        self.cultural_scoring = {
            "Fiestas-Patronales": 0.90,
            "Folclore-Tradiciones": 0.85,
            "Festivales-Artisticos": 0.75,
            "Gastronomia": 0.65,
            "Carnaval": 0.70,
            "Deportes-Competicion": 0.40,
            "Ferias-Comerciales": 0.35
        }

    def _setup_logger(self):
        """Configurar logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def initialize_components(self):
        """Inicializar Events Manager y MongoDB"""
        try:
            # Inicializar Events Manager
            self.logger.info("🎉 Inicializando Events Manager...")
            self.events_manager = EventsManager()
            self.logger.info("✅ Events Manager inicializado")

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

    def add_events_data(self):
        """
        Agregar datos de eventos a todos los documentos existentes
        """
        self.logger.info("🎉 Iniciando agregación de datos de eventos...")

        collection = self.db.province_monthly_patterns

        # Contar documentos existentes
        total_docs = collection.count_documents({})
        self.logger.info(f"📊 Documentos a procesar: {total_docs}")

        # Verificar que tengan datos clima (prerequisito)
        with_climate = collection.count_documents({"clima_data": {"$exists": True}})
        self.logger.info(f"📊 Documentos con clima: {with_climate}/{total_docs}")

        if with_climate < total_docs * 0.8:
            self.logger.warning("⚠️ Recomendado completar integración clima antes de eventos")

        # Procesar documentos en lotes
        processed = 0
        batch_size = 50

        for doc in collection.find({}):
            try:
                provincia = doc['provincia']
                mes = doc['mes']

                # Obtener datos eventos
                events_data = self._get_events_data(provincia, mes)

                # Actualizar documento con datos eventos
                result = collection.update_one(
                    {"_id": doc['_id']},
                    {"$set": {"eventos_data": events_data}}
                )

                if result.modified_count > 0:
                    processed += 1

                # Log progreso cada batch
                if processed % batch_size == 0:
                    progress = (processed / total_docs) * 100
                    self.logger.info(f"📈 Progreso: {processed}/{total_docs} ({progress:.1f}%)")

            except Exception as e:
                self.logger.error(f"❌ Error procesando {doc.get('_id', 'unknown')}: {e}")

        self.logger.info(f"🎉 Datos eventos agregados: {processed}/{total_docs} documentos")
        return processed

    def _get_events_data(self, provincia: str, mes: int) -> Dict[str, Any]:
        """
        Obtener datos de eventos para provincia y mes específico
        """
        try:
            # Convertir mes número a nombre inglés para MongoDB events
            month_en = self.month_es_to_en[mes]

            # Buscar eventos directamente en MongoDB
            eventos_query = {
                "province_name": provincia,
                "dates.months": month_en
            }

            eventos_cursor = self.db.events.find(eventos_query)
            eventos_raw = list(eventos_cursor)

            if not eventos_raw:
                # Intentar con variaciones del nombre provincia
                eventos_raw = self._try_province_variations(provincia, month_en)

            # Procesar eventos encontrados
            eventos_procesados = []
            total_cultural_score = 0
            categorias_encontradas = set()

            for evento in eventos_raw:
                evento_procesado = self._process_event(evento)
                eventos_procesados.append(evento_procesado)
                total_cultural_score += evento_procesado["cultural_score"]
                categorias_encontradas.add(evento_procesado["category"])

            # Calcular métricas agregadas
            total_eventos = len(eventos_procesados)

            events_data = {
                "eventos_mes": eventos_procesados,
                "total_eventos": total_eventos,
                "categoria_principal": self._get_main_category(categorias_encontradas),
                "impacto_turistico_mes": self._calculate_tourism_impact(eventos_procesados),
                "eventos_destacados": [e["name"] for e in eventos_procesados[:3]],  # Top 3
                "cultural_richness_score": self._calculate_cultural_richness(eventos_procesados),
                "categorias_presentes": list(categorias_encontradas),
                "data_source": "mongodb_events_collection" if eventos_raw else "no_events_found"
            }

            return events_data

        except Exception as e:
            self.logger.warning(f"⚠️ Error obteniendo eventos para {provincia} mes {mes}: {e}")
            return self._get_fallback_events_data(provincia, mes)

    def _try_province_variations(self, provincia: str, month_en: str) -> List[Dict]:
        """Intentar variaciones del nombre de provincia"""

        # Variaciones comunes de nombres de provincia
        variations = {
            "A Coruna": ["A Coruña", "La Coruña", "Coruña"],
            "Alava": ["Álava", "Araba"],
            "Cadiz": ["Cádiz"],
            "Cordoba": ["Córdoba"],
            "Girona": ["Gerona"],
            "Leon": ["León"],
            "Malaga": ["Málaga"],
            "Jaen": ["Jaén"]
        }

        provincia_variations = variations.get(provincia, [provincia])

        for var in provincia_variations:
            eventos = list(self.db.events.find({
                "province_name": var,
                "dates.months": month_en
            }))
            if eventos:
                self.logger.info(f"✅ Eventos encontrados para {provincia} usando variación: {var}")
                return eventos

        return []

    def _process_event(self, evento_raw: Dict) -> Dict[str, Any]:
        """Procesar evento individual para integración"""

        category = evento_raw.get("event_category", "Sin categoría")
        cultural_score = self.cultural_scoring.get(category, 0.5)

        # Estimar visitantes basado en categoría y descripción
        estimated_visitors = self._estimate_visitors(evento_raw, cultural_score)

        evento_procesado = {
            "name": evento_raw.get("name", "Evento sin nombre"),
            "category": category,
            "description": evento_raw.get("description", "")[:200],  # Máximo 200 chars
            "cultural_score": cultural_score,
            "estimated_visitors": estimated_visitors,
            "tourism_impact": self._categorize_tourism_impact(estimated_visitors),
            "months": evento_raw.get("dates", {}).get("months", []),
            "categories_detailed": evento_raw.get("categories", [])[:5]  # Máximo 5 categorías
        }

        return evento_procesado

    def _estimate_visitors(self, evento: Dict, cultural_score: float) -> int:
        """Estimar número de visitantes basado en categoría y características"""

        # Base por categoría
        base_visitors = int(cultural_score * 50000)

        # Ajustes por características del evento
        description = evento.get("description", "").lower()
        name = evento.get("name", "").lower()

        # Palabras clave que indican eventos grandes
        high_impact_keywords = ["nacional", "internacional", "festival", "feria", "semana santa", "carnaval"]
        medium_impact_keywords = ["regional", "provincial", "tradicional", "patronal"]

        multiplier = 1.0

        for keyword in high_impact_keywords:
            if keyword in description or keyword in name:
                multiplier = 2.0
                break

        if multiplier == 1.0:  # Si no es high impact, revisar medium
            for keyword in medium_impact_keywords:
                if keyword in description or keyword in name:
                    multiplier = 1.5
                    break

        estimated = int(base_visitors * multiplier)

        # Límites razonables
        return max(500, min(200000, estimated))

    def _categorize_tourism_impact(self, estimated_visitors: int) -> str:
        """Categorizar impacto turístico basado en visitantes"""
        if estimated_visitors >= 80000:
            return "ALTO - Evento de nivel internacional"
        elif estimated_visitors >= 40000:
            return "MEDIO-ALTO - Evento de nivel nacional"
        elif estimated_visitors >= 15000:
            return "MEDIO - Evento de nivel regional"
        else:
            return "BAJO-MEDIO - Evento local"

    def _get_main_category(self, categorias: set) -> str:
        """Obtener categoría principal basada en prioridad cultural"""
        if not categorias:
            return "Sin eventos"

        # Orden de prioridad cultural
        priority_order = [
            "Fiestas-Patronales",
            "Folclore-Tradiciones",
            "Festivales-Artisticos",
            "Carnaval",
            "Gastronomia",
            "Deportes-Competicion",
            "Ferias-Comerciales"
        ]

        for priority_cat in priority_order:
            if priority_cat in categorias:
                return priority_cat

        return list(categorias)[0]

    def _calculate_tourism_impact(self, eventos: List[Dict]) -> str:
        """Calcular impacto turístico agregado del mes"""
        if not eventos:
            return "BAJO - Sin eventos"

        total_visitors = sum(e["estimated_visitors"] for e in eventos)

        if total_visitors >= 100000:
            return "ALTO - Mes de gran actividad cultural"
        elif total_visitors >= 50000:
            return "MEDIO-ALTO - Mes con eventos importantes"
        elif total_visitors >= 20000:
            return "MEDIO - Mes con actividad cultural moderada"
        else:
            return "BAJO-MEDIO - Mes con eventos locales"

    def _calculate_cultural_richness(self, eventos: List[Dict]) -> float:
        """Calcular score de riqueza cultural (0.0-1.0)"""
        if not eventos:
            return 0.0

        # Score promedio de eventos ponderado por diversidad
        avg_cultural_score = sum(e["cultural_score"] for e in eventos) / len(eventos)

        # Bonus por diversidad de categorías
        unique_categories = len(set(e["category"] for e in eventos))
        diversity_bonus = min(0.2, unique_categories * 0.05)

        # Bonus por cantidad de eventos
        quantity_bonus = min(0.1, len(eventos) * 0.02)

        final_score = avg_cultural_score + diversity_bonus + quantity_bonus

        return round(min(1.0, final_score), 3)

    def _get_fallback_events_data(self, provincia: str, mes: int) -> Dict[str, Any]:
        """Datos de eventos fallback si MongoDB falla"""
        return {
            "eventos_mes": [],
            "total_eventos": 0,
            "categoria_principal": "Sin eventos",
            "impacto_turistico_mes": "BAJO - Sin eventos",
            "eventos_destacados": [],
            "cultural_richness_score": 0.0,
            "categorias_presentes": [],
            "data_source": "fallback_no_events"
        }

    def verify_integration(self):
        """
        Verificar que los datos de eventos se agregaron correctamente
        """
        self.logger.info("🔍 Verificando integración eventos...")

        collection = self.db.province_monthly_patterns

        # Contar documentos con datos eventos
        with_events = collection.count_documents({"eventos_data": {"$exists": True}})
        total_docs = collection.count_documents({})

        self.logger.info(f"📊 Documentos con eventos: {with_events}/{total_docs}")

        # Estadísticas de eventos
        with_actual_events = collection.count_documents({"eventos_data.total_eventos": {"$gt": 0}})

        self.logger.info(f"📊 Documentos con eventos reales: {with_actual_events}/{total_docs}")

        # Mostrar ejemplos con eventos
        examples = collection.find({
            "eventos_data.total_eventos": {"$gt": 0}
        }).limit(5)

        self.logger.info("🎉 Ejemplos de provincias con eventos:")
        for doc in examples:
            eventos = doc['eventos_data']
            self.logger.info(f"📋 {doc['provincia']} {doc['mes_nombre']}: {eventos['total_eventos']} eventos, impacto {eventos['impacto_turistico_mes']}")

        # Estadísticas por categoría
        pipeline = [
            {"$match": {"eventos_data.total_eventos": {"$gt": 0}}},
            {"$group": {
                "_id": "$eventos_data.categoria_principal",
                "count": {"$sum": 1},
                "avg_events": {"$avg": "$eventos_data.total_eventos"}
            }},
            {"$sort": {"count": -1}}
        ]

        category_stats = list(collection.aggregate(pipeline))

        self.logger.info("📊 Estadísticas por categoría:")
        for stat in category_stats:
            self.logger.info(f"  {stat['_id']}: {stat['count']} provincias-mes, promedio {stat['avg_events']:.1f} eventos")

        return with_events == total_docs

    def run(self):
        """
        Ejecutar proceso completo de agregación eventos
        """
        self.logger.info("🎉 INICIANDO AGREGACIÓN DE DATOS DE EVENTOS")
        self.logger.info("="*60)

        try:
            # Paso 1: Inicializar componentes
            if not self.initialize_components():
                return False

            # Paso 2: Agregar datos eventos
            processed = self.add_events_data()
            if processed == 0:
                self.logger.error("❌ No se procesaron documentos")
                return False

            # Paso 3: Verificar integración
            verification_ok = self.verify_integration()

            # Resumen final
            self.logger.info("="*60)
            if verification_ok:
                self.logger.info("🎉 ¡INTEGRACIÓN EVENTOS COMPLETADA!")
                self.logger.info(f"📊 Documentos procesados: {processed}")
                self.logger.info("✅ Colección lista para respuestas enriquecidas con eventos")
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
    adder = EventsDataAdder()
    success = adder.run()

    if success:
        print("\n🎉 ¡ÉXITO! Datos de eventos agregados a colección existente")
        return 0
    else:
        print("\n❌ ERROR: La integración de eventos falló")
        return 1

if __name__ == "__main__":
    exit(main())