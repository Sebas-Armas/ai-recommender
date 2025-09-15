#!/usr/bin/env python3
"""
🚀 TUI Agent - Generador de Patrones Mensuales Anti-Saturación (Versión Sequential Prophet)
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Generar colección MongoDB 'province_monthly_patterns' con predicciones secuenciales

VERSIÓN CORREGIDA: Predicciones secuenciales por fecha específica para capturar estacionalidad real
"""

import sys
import os
import logging
from datetime import datetime, timedelta
import calendar
from typing import Dict, List, Any, Optional
import pymongo
from urllib.parse import quote_plus

# Agregar src al path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

# Import directo del Prophet engine
from forecasting_v5.prophet_engine import ProphetForecastingEngine

class SequentialMonthlyPatternsGenerator:
    """
    Generador de patrones mensuales con predicciones secuenciales Prophet
    Soluciona problema de estacionalidad usando fechas objetivo específicas
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.prophet_engine = None
        self.mongodb_client = None
        self.db = None
        self.patterns_collection = []

        # Fecha de inicio para cálculos secuenciales
        self.start_date = datetime(2025, 9, 1)  # 01/09/2025

        # Mapeo de números de mes a nombres
        self.month_names = {
            1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
            5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
            9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
        }

        # Mapeo estacional
        self.season_map = {
            1: "winter", 2: "winter", 3: "spring", 4: "spring",
            5: "spring", 6: "summer", 7: "summer", 8: "summer",
            9: "autumn", 10: "autumn", 11: "autumn", 12: "winter"
        }

    def _setup_logger(self):
        """Configurar logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def initialize_components(self):
        """Inicializar Prophet engine y MongoDB"""
        try:
            # Inicializar Prophet engine
            self.logger.info("🔧 Inicializando Prophet engine...")
            self.prophet_engine = ProphetForecastingEngine()

            if not self.prophet_engine.models:
                raise Exception("No se pudieron cargar modelos Prophet")

            self.logger.info(f"✅ Prophet engine inicializado: {len(self.prophet_engine.models)} modelos disponibles")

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

    def _calculate_target_date_and_months_ahead(self, target_month: int) -> tuple:
        """
        Calcular fecha objetivo y meses adelante para predicción secuencial

        Args:
            target_month: Mes objetivo (1-12)

        Returns:
            tuple: (target_date, months_ahead, target_year)
        """
        current_month = self.start_date.month  # 9 (septiembre)
        current_year = self.start_date.year    # 2025

        if target_month >= current_month:
            # Meses restantes en 2025: sep=9, oct=10, nov=11, dic=12
            months_ahead = target_month - current_month + 1
            target_year = current_year
        else:
            # Meses en 2026: ene=1, feb=2, ..., ago=8
            months_ahead = (12 - current_month) + target_month + 1
            target_year = current_year + 1

        # Último día del mes objetivo
        last_day = calendar.monthrange(target_year, target_month)[1]
        target_date = datetime(target_year, target_month, last_day)

        return target_date, months_ahead, target_year

    def generate_patterns(self):
        """
        Generar todos los patrones mensuales usando Prophet secuencial
        """
        self.logger.info("🚀 Iniciando generación de patrones mensuales con predicciones secuenciales...")
        self.logger.info(f"📅 Fecha inicio: {self.start_date.strftime('%d/%m/%Y')}")

        # Obtener lista de provincias disponibles
        available_provinces = list(self.prophet_engine.models.keys())
        self.logger.info(f"📊 Provincias disponibles: {len(available_provinces)}")

        total_predictions = len(available_provinces) * 12
        current_prediction = 0

        # Log de fechas objetivo para verificación
        self.logger.info("\n📅 FECHAS OBJETIVO CALCULADAS:")
        for mes in range(1, 13):
            target_date, months_ahead, target_year = self._calculate_target_date_and_months_ahead(mes)
            self.logger.info(f"  Mes {mes} ({self.month_names[mes]}): {target_date.strftime('%d/%m/%Y')} ({months_ahead} meses adelante)")

        # Para cada provincia
        for provincia in available_provinces:
            self.logger.info(f"🔄 Procesando provincia: {provincia}")

            # Para cada mes del año
            for mes in range(1, 13):
                current_prediction += 1
                progress = (current_prediction / total_predictions) * 100

                target_date, months_ahead, target_year = self._calculate_target_date_and_months_ahead(mes)

                self.logger.info(f"   📅 Mes {mes} ({self.month_names[mes]}) → {target_date.strftime('%d/%m/%Y')} ({months_ahead}m) - Progreso: {progress:.1f}%")

                # Generar predicción usando Prophet secuencial
                pattern_doc = self._generate_month_pattern_sequential(provincia, mes, months_ahead)

                if pattern_doc:
                    self.patterns_collection.append(pattern_doc)
                    self.logger.info(f"   ✅ Patrón generado: ocupación {pattern_doc['ocupacion_tipica']:.1f}%")
                else:
                    self.logger.warning(f"   ⚠️ No se pudo generar patrón para {provincia} {self.month_names[mes]}")

        self.logger.info(f"🎉 Generación completada: {len(self.patterns_collection)} patrones creados")
        return len(self.patterns_collection)

    def _generate_month_pattern_sequential(self, provincia: str, mes: int, months_ahead: int) -> Optional[Dict]:
        """
        Generar patrón mensual usando predicción secuencial para fecha específica

        Args:
            provincia: Nombre de la provincia
            mes: Mes objetivo (1-12)
            months_ahead: Meses adelante para la predicción
        """
        try:
            # Realizar predicción Prophet para meses_ahead
            prediction = self.prophet_engine.predict_demand(provincia, months_ahead=months_ahead)

            if not prediction.get('success', False):
                self.logger.warning(f"⚠️ Predicción falló para {provincia} mes {mes}: {prediction.get('error', 'Unknown error')}")
                return None

            # Extraer datos de la predicción
            predicciones = prediction.get('predicciones', [])
            if not predicciones:
                self.logger.warning(f"⚠️ No hay predicciones en respuesta para {provincia} mes {mes}")
                return None

            # Usar la predicción correspondiente al mes objetivo
            target_prediction_index = months_ahead - 1  # Array 0-indexed

            if target_prediction_index >= len(predicciones):
                self.logger.warning(f"⚠️ Índice predicción fuera de rango: {target_prediction_index} >= {len(predicciones)}")
                # Usar última predicción disponible
                target_prediction_index = len(predicciones) - 1

            target_prediction = predicciones[target_prediction_index]

            ocupacion = target_prediction.get('ocupacion_predicha', 0)
            limite_inf = target_prediction.get('limite_inferior', ocupacion * 0.9)
            limite_sup = target_prediction.get('limite_superior', ocupacion * 1.1)

            # Calcular volatilidad
            volatilidad = (limite_sup - limite_inf) / 2.0

            # Obtener metadata del modelo
            metadata = self.prophet_engine.metadata.get(provincia, {})

            # Crear documento del patrón
            pattern_doc = {
                "_id": f"{provincia.lower().replace(' ', '_')}_{self.month_names[mes]}",
                "provincia": provincia,
                "mes": mes,
                "mes_nombre": self.month_names[mes],

                # Predicción core (con estacionalidad)
                "ocupacion_tipica": round(float(ocupacion), 2),
                "limite_inferior": round(float(limite_inf), 2),
                "limite_superior": round(float(limite_sup), 2),
                "volatilidad": round(float(volatilidad), 2),

                # Información estacional
                "season_info": {
                    "season": self.season_map[mes],
                    "tourism_level": self._classify_tourism_level(ocupacion),
                    "month_position": mes
                },

                # Metadata del patrón (sequential)
                "pattern_metadata": {
                    "años_analizados": metadata.get('n_observations', 0) // 12,
                    "mape_historico": round(metadata.get('mape', 0), 2),
                    "modelo_origen": "prophet_v5.0_sequential",
                    "confianza_patron": self._calculate_confidence(metadata),
                    "fecha_generacion": datetime.now().isoformat(),
                    "months_ahead_used": months_ahead,
                    "prediction_index": target_prediction_index,
                    "prediction_date": target_prediction.get('fecha', 'N/A')
                },

                # Placeholders para rankings (se calculan después)
                "ranking_nacional": {},
                "saturation_status": {},
                "is_recommended": {},
                "percentile_nacional": {}
            }

            return pattern_doc

        except Exception as e:
            self.logger.error(f"❌ Error generando patrón {provincia} mes {mes}: {e}")
            return None

    def _classify_tourism_level(self, ocupacion: float) -> str:
        """Clasificar nivel de turismo basado en ocupación"""
        if ocupacion < 30:
            return "low"
        elif ocupacion < 60:
            return "medium"
        elif ocupacion < 80:
            return "high"
        else:
            return "peak"

    def _calculate_confidence(self, metadata: Dict) -> float:
        """Calcular confianza del patrón basado en metadata"""
        mape = metadata.get('mape', 100)
        n_obs = metadata.get('n_observations', 0)

        # Confianza basada en MAPE (menos error = más confianza)
        mape_confidence = max(0, 1 - (mape / 100))

        # Confianza basada en cantidad de observaciones
        obs_confidence = min(1, n_obs / 300)  # 300+ observaciones = confianza máxima

        # Combinar ambas métricas
        combined_confidence = (mape_confidence * 0.7) + (obs_confidence * 0.3)

        return round(combined_confidence, 3)

    def calculate_rankings(self):
        """
        Calcular rankings anti-saturación para cada mes (objetivo TFM puro)
        """
        self.logger.info("📊 Calculando rankings anti-saturación (puro, objetivo TFM)...")

        # Umbrales de saturación por tolerance level
        thresholds = {
            "strict": {"ideal": 40, "good": 50, "moderate": 60, "avoid": 100},
            "normal": {"ideal": 45, "good": 65, "moderate": 75, "avoid": 100},
            "relaxed": {"ideal": 60, "good": 80, "moderate": 90, "avoid": 100}
        }

        # Para cada mes, calcular rankings basados SOLO en ocupación
        for mes in range(1, 13):
            mes_nombre = self.month_names[mes]
            self.logger.info(f"📊 Calculando rankings anti-saturación para {mes_nombre}...")

            # Filtrar patrones de este mes
            month_patterns = [p for p in self.patterns_collection if p['mes'] == mes]

            # Ordenar por ocupación (menos saturadas primero) - CRITERIO ÚNICO TFM
            sorted_patterns = sorted(month_patterns, key=lambda x: x['ocupacion_tipica'])

            # Asignar rankings basados SOLO en ocupación hotelera
            total_provinces = len(sorted_patterns)

            for i, pattern in enumerate(sorted_patterns):
                ranking_position = i + 1
                ocupacion = pattern['ocupacion_tipica']
                percentile = round((i / (total_provinces - 1)) * 100, 1) if total_provinces > 1 else 0

                # Ranking anti-saturación (sin cambios por clima)
                pattern['ranking_nacional'] = {
                    "strict": ranking_position,
                    "normal": ranking_position,
                    "relaxed": ranking_position
                }

                # Status anti-saturación (sin cambios por clima)
                pattern['saturation_status'] = {}
                pattern['is_recommended'] = {}

                for tolerance, threshold in thresholds.items():
                    if ocupacion < threshold['ideal']:
                        status = "ideal"
                        recommended = True
                    elif ocupacion < threshold['good']:
                        status = "good"
                        recommended = True
                    elif ocupacion < threshold['moderate']:
                        status = "moderate"
                        recommended = False
                    else:
                        status = "avoid"
                        recommended = False

                    pattern['saturation_status'][tolerance] = status
                    pattern['is_recommended'][tolerance] = recommended

                # Percentil nacional basado solo en ocupación
                pattern['percentile_nacional'] = percentile

            self.logger.info(f"✅ Rankings anti-saturación calculados para {mes_nombre}: {len(month_patterns)} provincias")

        self.logger.info("🎉 Rankings anti-saturación completados (objetivo TFM mantenido puro)")

    def save_to_mongodb(self):
        """
        Guardar todos los patrones en MongoDB
        """
        self.logger.info("💾 Guardando patrones en MongoDB...")

        try:
            # Eliminar colección existente si existe
            if "province_monthly_patterns" in self.db.list_collection_names():
                self.db.province_monthly_patterns.drop()
                self.logger.info("🗑️ Colección existente eliminada")

            # Insertar todos los patrones
            if self.patterns_collection:
                result = self.db.province_monthly_patterns.insert_many(self.patterns_collection)
                inserted_count = len(result.inserted_ids)

                self.logger.info(f"✅ {inserted_count} patrones guardados en MongoDB")

                # Crear índices optimizados
                self._create_indexes()

                return inserted_count
            else:
                self.logger.warning("⚠️ No hay patrones para guardar")
                return 0

        except Exception as e:
            self.logger.error(f"❌ Error guardando en MongoDB: {e}")
            raise

    def _create_indexes(self):
        """Crear índices optimizados para queries rápidas"""
        self.logger.info("🔧 Creando índices optimizados...")

        try:
            collection = self.db.province_monthly_patterns

            # Índices principales
            collection.create_index([("provincia", 1), ("mes", 1)])
            collection.create_index([("ranking_nacional.normal", 1)])
            collection.create_index([("is_recommended.normal", 1)])
            collection.create_index([("saturation_status.normal", 1)])
            collection.create_index([("ocupacion_tipica", 1)])
            collection.create_index([("mes_nombre", 1)])

            self.logger.info("✅ Índices creados correctamente")

        except Exception as e:
            self.logger.error(f"❌ Error creando índices: {e}")

    def verify_collection(self):
        """
        Verificar que la colección se creó correctamente y analizar estacionalidad
        """
        self.logger.info("🔍 Verificando colección creada...")

        try:
            collection = self.db.province_monthly_patterns

            # Contar documentos
            total_docs = collection.count_documents({})
            self.logger.info(f"📊 Total documentos: {total_docs}")

            # Verificar estructura por mes
            for mes in range(1, 13):
                mes_count = collection.count_documents({"mes": mes})
                self.logger.info(f"   {self.month_names[mes]}: {mes_count} provincias")

            # VERIFICAR ESTACIONALIDAD con muestra de provincias
            self.logger.info("\n🌡️ VERIFICACIÓN ESTACIONALIDAD:")
            test_provinces = ['Madrid', 'Barcelona', 'Valencia']

            for provincia in test_provinces:
                docs = list(collection.find(
                    {"provincia": provincia},
                    {"mes": 1, "ocupacion_tipica": 1, "pattern_metadata.prediction_date": 1}
                ).sort("mes", 1))

                if docs:
                    ocupaciones = [doc['ocupacion_tipica'] for doc in docs]
                    min_occ = min(ocupaciones)
                    max_occ = max(ocupaciones)
                    variacion = max_occ - min_occ

                    self.logger.info(f"  {provincia}:")
                    self.logger.info(f"    Variación: {variacion:.1f} puntos ({min_occ:.1f}% - {max_occ:.1f}%)")
                    self.logger.info(f"    Enero: {docs[0]['ocupacion_tipica']}%, Julio: {docs[6]['ocupacion_tipica']}%")

                    # Mostrar fechas de predicción para confirmar secuencialidad
                    if len(docs) >= 2:
                        self.logger.info(f"    Fechas predict - Ene: {docs[0].get('pattern_metadata', {}).get('prediction_date', 'N/A')}")
                        self.logger.info(f"                   - Jul: {docs[6].get('pattern_metadata', {}).get('prediction_date', 'N/A')}")

            # Mostrar ejemplo de documento completo
            sample_doc = collection.find_one()
            if sample_doc:
                self.logger.info(f"\n📋 Ejemplo documento ID: {sample_doc['_id']}")
                self.logger.info(f"   Ocupación típica: {sample_doc['ocupacion_tipica']}%")
                self.logger.info(f"   MAPE histórico: {sample_doc['pattern_metadata']['mape_historico']}%")
                self.logger.info(f"   Modelo origen: {sample_doc['pattern_metadata']['modelo_origen']}")
                self.logger.info(f"   Months ahead: {sample_doc['pattern_metadata']['months_ahead_used']}")
                self.logger.info(f"   Prediction date: {sample_doc['pattern_metadata']['prediction_date']}")

            return total_docs == 756  # 63 provincias × 12 meses

        except Exception as e:
            self.logger.error(f"❌ Error verificando colección: {e}")
            return False

    def run(self):
        """
        Ejecutar proceso completo de generación
        """
        start_time = datetime.now()
        self.logger.info("🚀 INICIANDO GENERACIÓN DE PATRONES MENSUALES ANTI-SATURACIÓN (SEQUENTIAL)")
        self.logger.info("="*70)

        try:
            # Paso 1: Inicializar componentes
            if not self.initialize_components():
                return False

            # Paso 2: Generar patrones usando Prophet secuencial
            patterns_generated = self.generate_patterns()
            if patterns_generated == 0:
                self.logger.error("❌ No se generaron patrones")
                return False

            # Paso 3: Calcular rankings anti-saturación
            self.calculate_rankings()

            # Paso 4: Guardar en MongoDB
            saved_count = self.save_to_mongodb()
            if saved_count == 0:
                self.logger.error("❌ No se guardaron patrones en MongoDB")
                return False

            # Paso 5: Verificar resultado
            verification_ok = self.verify_collection()

            # Resumen final
            end_time = datetime.now()
            duration = end_time - start_time

            self.logger.info("="*70)
            if verification_ok:
                self.logger.info("🎉 ¡GENERACIÓN COMPLETADA EXITOSAMENTE!")
                self.logger.info(f"📊 Patrones generados: {patterns_generated}")
                self.logger.info(f"💾 Documentos guardados: {saved_count}")
                self.logger.info(f"⏱️ Tiempo total: {duration}")
                self.logger.info("✅ Colección 'province_monthly_patterns' lista con ESTACIONALIDAD REAL")
                return True
            else:
                self.logger.error("❌ Verificación falló - revisar colección")
                return False

        except Exception as e:
            self.logger.error(f"❌ Error en proceso de generación: {e}")
            return False

        finally:
            # Cerrar conexiones
            if self.mongodb_client:
                self.mongodb_client.close()

def main():
    """Función principal"""
    generator = SequentialMonthlyPatternsGenerator()
    success = generator.run()

    if success:
        print("\n🚀 ¡ÉXITO! Colección MongoDB lista con ESTACIONALIDAD REAL")
        return 0
    else:
        print("\n❌ ERROR: La generación falló")
        return 1

if __name__ == "__main__":
    exit(main())