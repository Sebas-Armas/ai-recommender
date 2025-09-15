#!/usr/bin/env python3
"""
🌡️ TUI Agent - Agregar Datos Climáticos a Colección Existente
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Agregar campos climáticos informativos a province_monthly_patterns existente

Mantiene el objetivo TFM: ranking anti-saturación puro + datos climáticos informativos
"""

import sys
import os
import logging
from typing import Dict, List, Any
import pymongo
from urllib.parse import quote_plus

# Agregar src al path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from external_data_v5.weather_manager import WeatherManager

class ClimateDataAdder:
    """
    Agregar datos climáticos informativos a patrones existentes
    """

    def __init__(self):
        self.logger = self._setup_logger()
        self.weather_manager = None
        self.mongodb_client = None
        self.db = None

        # Clasificación climática automática
        self.climate_categories = {
            "calor": lambda temp, prec: temp > 18,
            "templado": lambda temp, prec: 15 <= temp <= 18,
            "fresco": lambda temp, prec: temp < 15,
            "seco": lambda temp, prec: prec < 300,
            "húmedo": lambda temp, prec: prec > 800
        }

    def _setup_logger(self):
        """Configurar logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)

    def initialize_components(self):
        """Inicializar Weather Manager y MongoDB"""
        try:
            # Inicializar Weather Manager
            self.logger.info("🌡️ Inicializando Weather Manager...")
            self.weather_manager = WeatherManager()
            self.logger.info("✅ Weather Manager inicializado")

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

    def add_climate_data(self):
        """
        Agregar datos climáticos a todos los documentos existentes
        """
        self.logger.info("🌡️ Iniciando agregación de datos climáticos...")

        collection = self.db.province_monthly_patterns

        # Contar documentos existentes
        total_docs = collection.count_documents({})
        self.logger.info(f"📊 Documentos a procesar: {total_docs}")

        # Procesar documentos en lotes
        processed = 0
        batch_size = 50

        for doc in collection.find({}):
            try:
                provincia = doc['provincia']
                mes = doc['mes']

                # Obtener datos climáticos
                climate_data = self._get_climate_data(provincia, mes)

                # Actualizar documento con datos climáticos
                result = collection.update_one(
                    {"_id": doc['_id']},
                    {"$set": {"clima_data": climate_data}}
                )

                if result.modified_count > 0:
                    processed += 1

                # Log progreso cada batch
                if processed % batch_size == 0:
                    progress = (processed / total_docs) * 100
                    self.logger.info(f"📈 Progreso: {processed}/{total_docs} ({progress:.1f}%)")

            except Exception as e:
                self.logger.error(f"❌ Error procesando {doc.get('_id', 'unknown')}: {e}")

        self.logger.info(f"🎉 Datos climáticos agregados: {processed}/{total_docs} documentos")
        return processed

    def _get_climate_data(self, provincia: str, mes: int) -> Dict[str, Any]:
        """
        Obtener datos climáticos para provincia y mes específico
        """
        try:
            # Obtener datos weather del mes específico
            weather_data = self.weather_manager.get_weather_by_month(provincia, mes)

            if not weather_data:
                return self._get_fallback_climate_data(provincia, mes)

            # Extraer datos climáticos
            avg_temp = weather_data.get('avg_temp', 15.0)
            avg_prec = weather_data.get('avg_prec', 50.0)
            avg_max_temp = weather_data.get('avg_max_temp', avg_temp + 5)
            avg_min_temp = weather_data.get('avg_min_temp', avg_temp - 5)

            # Clasificar clima automáticamente
            clima_tags = self._classify_climate_tags(avg_temp, avg_prec)
            clima_clasificacion = self._get_climate_classification(avg_temp, avg_prec)
            weather_score = self._calculate_weather_score(avg_temp, avg_prec)

            climate_data = {
                "avg_temp": round(float(avg_temp), 1),
                "avg_prec": round(float(avg_prec), 1),
                "avg_max_temp": round(float(avg_max_temp), 1),
                "avg_min_temp": round(float(avg_min_temp), 1),
                "clima_clasificacion": clima_clasificacion,
                "clima_tags": clima_tags,
                "weather_score": round(weather_score, 3),
                "data_source": weather_data.get('source', 'mongodb_weather_collection')
            }

            return climate_data

        except Exception as e:
            self.logger.warning(f"⚠️ Error obteniendo datos climate para {provincia} mes {mes}: {e}")
            return self._get_fallback_climate_data(provincia, mes)

    def _classify_climate_tags(self, temp: float, prec: float) -> List[str]:
        """Clasificar provincia en tags climáticos"""
        tags = []

        for tag, condition in self.climate_categories.items():
            if condition(temp, prec):
                tags.append(tag)

        # Si no hay tags, asignar templado por defecto
        if not tags:
            tags.append("templado")

        return tags

    def _get_climate_classification(self, temp: float, prec: float) -> str:
        """Obtener clasificación climática detallada"""
        if prec < 300:
            if temp > 18:
                return "Mediterráneo Seco"
            else:
                return "Continental Seco"
        elif prec > 1000:
            return "Oceánico"
        elif temp > 18:
            return "Mediterráneo Cálido"
        elif temp > 15:
            return "Mediterráneo Templado"
        else:
            return "Continental Templado"

    def _calculate_weather_score(self, temp: float, prec: float) -> float:
        """Calcular score de atractivo climático (0.0-1.0)"""
        # Ideal: 15-20°C, <600mm lluvia
        temp_score = 1.0 - abs(17.5 - temp) * 0.05  # Penalizar desviación de 17.5°C
        rain_score = 1.0 - (prec / 1000)  # Penalizar lluvia excesiva

        temp_score = max(0.1, min(1.0, temp_score))
        rain_score = max(0.1, min(1.0, rain_score))

        return (temp_score + rain_score) / 2

    def _get_fallback_climate_data(self, provincia: str, mes: int) -> Dict[str, Any]:
        """Datos climáticos de fallback si MongoDB falla"""
        # Datos estimados básicos por zona geográfica
        provincia_lower = provincia.lower()

        # Temperaturas estimadas por región y mes
        if any(region in provincia_lower for region in ['sevilla', 'córdoba', 'málaga', 'granada', 'almería']):
            base_temp = [12, 14, 17, 19, 23, 28, 31, 31, 27, 22, 16, 13][mes-1]  # Andalucía
            base_prec = 45
        elif any(region in provincia_lower for region in ['madrid', 'toledo', 'guadalajara']):
            base_temp = [9, 11, 15, 17, 21, 27, 30, 29, 25, 19, 13, 10][mes-1]  # Centro
            base_prec = 35
        elif any(region in provincia_lower for region in ['barcelona', 'valencia', 'alicante']):
            base_temp = [13, 14, 17, 19, 23, 26, 29, 29, 26, 22, 17, 14][mes-1]  # Mediterráneo
            base_prec = 55
        else:
            base_temp = [10, 12, 15, 17, 21, 26, 29, 28, 24, 18, 13, 11][mes-1]  # Por defecto
            base_prec = 50

        clima_tags = self._classify_climate_tags(base_temp, base_prec)

        return {
            "avg_temp": base_temp,
            "avg_prec": base_prec,
            "avg_max_temp": base_temp + 5,
            "avg_min_temp": base_temp - 5,
            "clima_clasificacion": self._get_climate_classification(base_temp, base_prec),
            "clima_tags": clima_tags,
            "weather_score": self._calculate_weather_score(base_temp, base_prec),
            "data_source": "fallback_geographic_estimation"
        }

    def verify_integration(self):
        """
        Verificar que los datos climáticos se agregaron correctamente
        """
        self.logger.info("🔍 Verificando integración climática...")

        collection = self.db.province_monthly_patterns

        # Contar documentos con datos climáticos
        with_climate = collection.count_documents({"clima_data": {"$exists": True}})
        total_docs = collection.count_documents({})

        self.logger.info(f"📊 Documentos con clima: {with_climate}/{total_docs}")

        # Mostrar ejemplos
        examples = collection.find({"clima_data": {"$exists": True}}).limit(3)

        for doc in examples:
            clima = doc['clima_data']
            self.logger.info(f"📋 {doc['provincia']} {doc['mes_nombre']}: {clima['avg_temp']}°C, {clima['clima_tags']}")

        return with_climate == total_docs

    def run(self):
        """
        Ejecutar proceso completo de agregación climática
        """
        self.logger.info("🌡️ INICIANDO AGREGACIÓN DE DATOS CLIMÁTICOS")
        self.logger.info("="*60)

        try:
            # Paso 1: Inicializar componentes
            if not self.initialize_components():
                return False

            # Paso 2: Agregar datos climáticos
            processed = self.add_climate_data()
            if processed == 0:
                self.logger.error("❌ No se procesaron documentos")
                return False

            # Paso 3: Verificar integración
            verification_ok = self.verify_integration()

            # Resumen final
            self.logger.info("="*60)
            if verification_ok:
                self.logger.info("🎉 ¡INTEGRACIÓN CLIMÁTICA COMPLETADA!")
                self.logger.info(f"📊 Documentos procesados: {processed}")
                self.logger.info("✅ Colección lista para escenarios climáticos")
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
    adder = ClimateDataAdder()
    success = adder.run()

    if success:
        print("\n🌡️ ¡ÉXITO! Datos climáticos agregados a colección existente")
        return 0
    else:
        print("\n❌ ERROR: La integración climática falló")
        return 1

if __name__ == "__main__":
    exit(main())