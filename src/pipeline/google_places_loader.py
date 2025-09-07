"""
Google Places Data Loader - TUI Agent v3.2 UPGRADE
Pipeline optimizado para procesar datos reales de Sebastián (Google Maps API)
"""
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import UpdateOne, errors as pymongo_errors

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GooglePlacesLoader:
    """
    Cargador optimizado para datos reales de Google Maps
    Reemplaza el sistema sintético anterior
    """
    
    def __init__(self, mongodb_uri: str = None):
        from utils.mongodb_helper import get_mongodb_uri
        self.mongodb_uri = mongodb_uri or get_mongodb_uri()
        self.client = None
        self.db = None
        self.collection = None
        
    async def connect(self):
        """Establecer conexión con MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.mongodb_uri)
            self.db = self.client.tui_agent
            self.collection = self.db.google_places
            
            # Test connection
            await self.client.admin.command('ismaster')
            logger.info("✅ Conexión MongoDB establecida")
            
        except Exception as e:
            logger.error(f"❌ Error conexión MongoDB: {e}")
            raise
    
    async def load_google_places_data(self, data_file_path: str) -> Dict[str, Any]:
        """
        Cargar datos principales de Google Places de Sebastián
        
        Args:
            data_file_path: Ruta al archivo JSON con datos de Google Maps
            
        Returns:
            Dict con estadísticas de carga
        """
        try:
            data_path = Path(data_file_path)
            if not data_path.exists():
                raise FileNotFoundError(f"Archivo no encontrado: {data_file_path}")
            
            logger.info(f"📂 Cargando datos desde: {data_file_path}")
            
            with open(data_path, 'r', encoding='utf-8') as f:
                if data_path.suffix == '.json':
                    places_data = json.load(f)
                elif data_path.suffix == '.jsonl':
                    places_data = [json.loads(line) for line in f]
                else:
                    raise ValueError("Formato debe ser .json o .jsonl")
            
            if not isinstance(places_data, list):
                places_data = [places_data]  # Single place to list
                
            logger.info(f"📊 Total places a procesar: {len(places_data)}")
            
            # Procesar datos en batches
            batch_size = 100
            processed_count = 0
            error_count = 0
            
            for i in range(0, len(places_data), batch_size):
                batch = places_data[i:i + batch_size]
                try:
                    await self._process_batch(batch)
                    processed_count += len(batch)
                    logger.info(f"✅ Procesado batch: {processed_count}/{len(places_data)}")
                except Exception as e:
                    error_count += len(batch)
                    logger.error(f"❌ Error en batch {i}-{i+len(batch)}: {e}")
            
            stats = {
                "total_places": len(places_data),
                "processed": processed_count,
                "errors": error_count,
                "success_rate": processed_count / len(places_data) if places_data else 0,
                "timestamp": datetime.utcnow()
            }
            
            logger.info(f"🎉 Carga completada: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error cargando datos: {e}")
            raise
    
    async def _process_batch(self, batch: List[Dict]) -> None:
        """Procesar batch de places con validación y normalización"""
        operations = []
        
        for place_raw in batch:
            try:
                # Normalizar estructura
                place_normalized = self._normalize_place(place_raw)
                
                # Validar campos requeridos
                if not self._validate_place(place_normalized):
                    logger.warning(f"⚠️ Place inválido skipped: {place_raw.get('_id', 'NO_ID')}")
                    continue
                
                # Upsert operation
                operations.append(
                    UpdateOne(
                        {"_id": place_normalized["_id"]},
                        {"$set": place_normalized},
                        upsert=True
                    )
                )
                
            except Exception as e:
                logger.error(f"❌ Error procesando place: {e}")
                continue
        
        if operations:
            try:
                result = await self.collection.bulk_write(operations, ordered=False)
                logger.info(f"📝 Bulk write: {result.upserted_count} nuevos, {result.modified_count} actualizados")
            except pymongo_errors.BulkWriteError as e:
                logger.error(f"❌ Bulk write error: {e.details}")
    
    def _normalize_place(self, place_raw: Dict) -> Dict:
        """
        Normalizar estructura de datos de Google Maps al schema interno
        """
        normalized = {
            "_id": place_raw.get("_id", f"place_{hash(place_raw.get('name', ''))}"),
            "name": place_raw.get("name", "").strip(),
            "address": place_raw.get("address", ""),
            "category_key": place_raw.get("category_key", "unknown"),
            "primaryType": place_raw.get("primaryType", ""),
            "all_types": place_raw.get("all_types", []),
            "province_id": self._normalize_province_id(place_raw.get("province_id", "")),
            "country_id": place_raw.get("country_id", "ES"),
            "rating": float(place_raw.get("rating", 0.0)),
            "review_count": int(place_raw.get("review_count", 0)),
            "phone": place_raw.get("phone", ""),
            "gmap_uri": place_raw.get("gmap_uri", ""),
            "place_uri": place_raw.get("place_uri", ""),
            "place_summary": place_raw.get("place_summary", ""),
            "place_type": place_raw.get("place_type", ""),
            "price_level": place_raw.get("price_level"),
            "open_hours": place_raw.get("open_hours", []),
            "reviews": self._normalize_reviews(place_raw.get("reviews", [])),
            # Campos ML iniciales
            "ml_processed": False,
            "overall_sentiment": None,
            "recommendation_features": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        return normalized
    
    def _normalize_province_id(self, province_raw: str) -> str:
        """Normalizar province_id al formato ISO ES-XX"""
        if not province_raw:
            return "ES-UNK"  # Unknown province
        
        if province_raw.startswith("ES-"):
            return province_raw.upper()
        else:
            # Mapeo básico si viene sin prefijo
            return f"ES-{province_raw.upper()}"
    
    def _normalize_reviews(self, reviews_raw: List[Dict]) -> List[Dict]:
        """Normalizar estructura de reviews"""
        normalized_reviews = []
        
        for review in reviews_raw:
            if not isinstance(review, dict):
                continue
                
            normalized_review = {
                "originalText": review.get("originalText", ""),
                "cleanText": review.get("cleanText", review.get("originalText", "")),
                "lang": review.get("lang", "es"),
                "rating": int(review.get("rating", 0)),
                "publish_time": review.get("publish_time", ""),
                "processed": False,
                "sentiment": None,
                "aspects": None  # Para ABSA
            }
            
            if normalized_review["originalText"]:  # Solo si tiene contenido
                normalized_reviews.append(normalized_review)
        
        return normalized_reviews
    
    def _validate_place(self, place: Dict) -> bool:
        """Validar que el place tiene campos mínimos requeridos"""
        required_fields = ["_id", "name", "category_key", "province_id", "rating"]
        
        for field in required_fields:
            if not place.get(field):
                return False
        
        # Validaciones adicionales
        if place["rating"] < 1.0 or place["rating"] > 5.0:
            return False
            
        if not place["province_id"].startswith("ES-"):
            return False
            
        return True
    
    async def get_load_statistics(self) -> Dict[str, Any]:
        """Obtener estadísticas de datos cargados"""
        try:
            total_places = await self.collection.count_documents({})
            with_reviews = await self.collection.count_documents({"reviews": {"$ne": []}})
            ml_processed = await self.collection.count_documents({"ml_processed": True})
            
            # Aggregation pipeline para stats avanzadas
            pipeline = [
                {
                    "$group": {
                        "_id": "$province_id",
                        "count": {"$sum": 1},
                        "avg_rating": {"$avg": "$rating"},
                        "total_reviews": {"$sum": {"$size": "$reviews"}}
                    }
                },
                {"$sort": {"count": -1}}
            ]
            
            provinces_stats = []
            async for doc in self.collection.aggregate(pipeline):
                provinces_stats.append(doc)
            
            return {
                "total_places": total_places,
                "places_with_reviews": with_reviews,
                "ml_processed_places": ml_processed,
                "provinces_coverage": len(provinces_stats),
                "top_provinces": provinces_stats[:10],
                "review_coverage": with_reviews / total_places if total_places > 0 else 0,
                "timestamp": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo estadísticas: {e}")
            return {}
    
    async def close(self):
        """Cerrar conexión"""
        if self.client:
            self.client.close()
            logger.info("🔌 Conexión MongoDB cerrada")


# Funciones de utilidad standalone
async def load_google_places_from_file(
    file_path: str, 
    mongodb_uri: str = None
) -> Dict[str, Any]:
    """
    Función de conveniencia para cargar datos desde archivo
    
    Usage:
        stats = await load_google_places_from_file("data/real/google_places/places_data.json")
    """
    loader = GooglePlacesLoader(mongodb_uri)
    try:
        await loader.connect()
        stats = await loader.load_google_places_data(file_path)
        return stats
    finally:
        await loader.close()


async def get_places_stats(
    mongodb_uri: str = "mongodb://localhost:27017/tui_agent"
) -> Dict[str, Any]:
    """
    Función de conveniencia para obtener estadísticas
    """
    loader = GooglePlacesLoader(mongodb_uri)
    try:
        await loader.connect()
        stats = await loader.get_load_statistics()
        return stats
    finally:
        await loader.close()


# Script de ejemplo para ejecutar
if __name__ == "__main__":
    import asyncio
    
    async def main():
        # Ejemplo de uso
        file_path = "data/real/google_places/places_data.json"  # ← Archivo de Sebastián
        
        try:
            print("🚀 Iniciando carga de datos Google Places...")
            stats = await load_google_places_from_file(file_path)
            print(f"✅ Carga completada: {stats}")
            
            print("📊 Obteniendo estadísticas...")
            detailed_stats = await get_places_stats()
            print(f"📈 Stats detalladas: {detailed_stats}")
            
        except FileNotFoundError:
            print(f"⚠️ Archivo no encontrado: {file_path}")
            print("📝 Esperando datos de Sebastián...")
            
        except Exception as e:
            print(f"❌ Error: {e}")
    
    asyncio.run(main())