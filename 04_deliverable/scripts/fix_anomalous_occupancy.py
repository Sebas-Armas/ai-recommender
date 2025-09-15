#!/usr/bin/env python3
"""
🔧 Fix para ocupaciones anómalas >100% en province_monthly_patterns
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Corregir ocupaciones >100% aplicando cap en 100%
"""

import sys
import os
import pymongo
from urllib.parse import quote_plus
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def connect_mongodb():
    """Conectar a MongoDB"""
    try:
        username = quote_plus("TFM_TUI")
        password = quote_plus("C0ntr@s3ñ@_TFM2025")
        host = "161.132.53.129:27017"

        uri = f"mongodb://{username}:{password}@{host}/admin"
        client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=10000)

        db = client['tui_agent']
        client.admin.command('ping')

        logger.info("✅ Conectado a MongoDB")
        return db

    except Exception as e:
        logger.error(f"❌ Error conectando MongoDB: {e}")
        return None

def fix_anomalous_occupancy():
    """Corregir ocupaciones >100%"""

    db = connect_mongodb()
    if db is None:
        return False

    collection = db.province_monthly_patterns

    logger.info("🔍 Buscando ocupaciones anómalas...")

    # Encontrar documentos con ocupación >100%
    anomalous_docs = list(collection.find({'ocupacion_tipica': {'$gt': 100}}))

    logger.info(f"📊 Encontrados {len(anomalous_docs)} documentos anómalos")

    if len(anomalous_docs) == 0:
        logger.info("✅ No hay ocupaciones anómalas - sistema OK")
        return True

    # Mostrar casos anómalos
    logger.info("🚨 CASOS ANÓMALOS ENCONTRADOS:")
    for doc in anomalous_docs:
        logger.info(f"  {doc['provincia']} {doc['mes_nombre']}: {doc['ocupacion_tipica']}%")

    # Aplicar corrección: cap at 100%
    logger.info("🔧 Aplicando corrección (cap at 100%)...")

    updated_count = 0

    for doc in anomalous_docs:
        # Corregir ocupación principal
        new_ocupacion = min(100.0, doc['ocupacion_tipica'])

        # Corregir límites también
        new_limite_inf = min(100.0, doc['limite_inferior'])
        new_limite_sup = min(100.0, doc['limite_superior'])

        # Actualizar documento
        result = collection.update_one(
            {'_id': doc['_id']},
            {
                '$set': {
                    'ocupacion_tipica': new_ocupacion,
                    'limite_inferior': new_limite_inf,
                    'limite_superior': new_limite_sup
                }
            }
        )

        if result.modified_count > 0:
            updated_count += 1
            logger.info(f"  ✅ Corregido {doc['provincia']} {doc['mes_nombre']}: {doc['ocupacion_tipica']}% → {new_ocupacion}%")

    logger.info(f"🎉 Corrección completada: {updated_count} documentos actualizados")

    # Re-calcular rankings después de corrección
    logger.info("📊 Recalculando rankings...")
    recalculate_rankings(collection)

    # Verificar resultado
    verify_fix(collection)

    return True

def recalculate_rankings(collection):
    """Recalcular rankings después de corrección"""

    # Umbrales de saturación
    thresholds = {
        "strict": {"ideal": 40, "good": 50, "moderate": 60, "avoid": 100},
        "normal": {"ideal": 45, "good": 65, "moderate": 75, "avoid": 100},
        "relaxed": {"ideal": 60, "good": 80, "moderate": 90, "avoid": 100}
    }

    # Para cada mes, recalcular rankings
    for mes in range(1, 13):
        month_names = {
            1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
            5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
            9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"
        }

        mes_nombre = month_names[mes]

        # Obtener todos los documentos de este mes
        month_docs = list(collection.find({'mes': mes}).sort('ocupacion_tipica', 1))

        # Recalcular rankings
        total_provinces = len(month_docs)

        for i, doc in enumerate(month_docs):
            ranking_position = i + 1
            ocupacion = doc['ocupacion_tipica']
            percentile = round((i / (total_provinces - 1)) * 100, 1) if total_provinces > 1 else 0

            # Calcular status y recomendaciones por tolerance
            new_saturation_status = {}
            new_is_recommended = {}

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

                new_saturation_status[tolerance] = status
                new_is_recommended[tolerance] = recommended

            # Actualizar documento
            collection.update_one(
                {'_id': doc['_id']},
                {
                    '$set': {
                        'ranking_nacional.strict': ranking_position,
                        'ranking_nacional.normal': ranking_position,
                        'ranking_nacional.relaxed': ranking_position,
                        'saturation_status': new_saturation_status,
                        'is_recommended': new_is_recommended,
                        'percentile_nacional': percentile
                    }
                }
            )

    logger.info("✅ Rankings recalculados correctamente")

def verify_fix(collection):
    """Verificar que la corrección funcionó"""

    logger.info("🔍 Verificando corrección...")

    # Buscar ocupaciones >100%
    remaining_anomalous = list(collection.find({'ocupacion_tipica': {'$gt': 100}}))

    if len(remaining_anomalous) == 0:
        logger.info("✅ CORRECCIÓN EXITOSA - No quedan ocupaciones >100%")
    else:
        logger.warning(f"⚠️ Quedan {len(remaining_anomalous)} ocupaciones anómalas")
        for doc in remaining_anomalous:
            logger.warning(f"  {doc['provincia']} {doc['mes_nombre']}: {doc['ocupacion_tipica']}%")

    # Estadísticas finales
    all_ocupaciones = [doc['ocupacion_tipica'] for doc in collection.find({}, {'ocupacion_tipica': 1})]

    logger.info("📊 ESTADÍSTICAS FINALES:")
    logger.info(f"  Máxima ocupación: {max(all_ocupaciones):.2f}%")
    logger.info(f"  Mínima ocupación: {min(all_ocupaciones):.2f}%")
    logger.info(f"  Promedio ocupación: {sum(all_ocupaciones)/len(all_ocupaciones):.2f}%")

    return len(remaining_anomalous) == 0

def main():
    """Función principal"""
    logger.info("🚀 INICIANDO CORRECCIÓN DE OCUPACIONES ANÓMALAS")
    logger.info("="*60)

    success = fix_anomalous_occupancy()

    if success:
        logger.info("🎉 CORRECCIÓN COMPLETADA EXITOSAMENTE")
        return 0
    else:
        logger.error("❌ ERROR EN CORRECCIÓN")
        return 1

if __name__ == "__main__":
    exit(main())