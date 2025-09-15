"""
WeatherConnector V5 - MongoDB Integration for Weather Data
Enhanced for TUI Agent V5 with fallback support and API integration

Features:
- MongoDB weather data storage and retrieval
- Graceful fallback to file cache
- API endpoint functions for FastAPI integration
- Performance metrics and validation
"""

import os
import json
import logging
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB imports with fallback
try:
    from pymongo import MongoClient
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    logger.warning("PyMongo not available - using file cache fallback")


class WeatherConnector:
    """
    Weather Data Connector for MongoDB integration
    Handles storage, retrieval and API functions for weather data
    """
    
    def __init__(self, mongodb_uri: Optional[str] = None, database_name: str = "tui_agent_v5"):
        """
        Initialize WeatherConnector
        
        Args:
            mongodb_uri: MongoDB connection URI
            database_name: Database name
        """
        self.mongodb_uri = mongodb_uri or os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self.database_name = database_name
        self.collection_name = "weather_data"
        
        # File cache fallback
        self.cache_dir = Path("data/weather_cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.weather_cache_file = self.cache_dir / "weather_data.json"
        self.provinces_cache_file = self.cache_dir / "weather_by_province.json"
        
        # MongoDB connection
        self.client = None
        self.db = None
        self.collection = None
        self.mongodb_connected = False
        
        if MONGODB_AVAILABLE:
            self._connect_mongodb()
    
    def _connect_mongodb(self) -> bool:
        """
        Connect to MongoDB with error handling
        
        Returns:
            Connection success status
        """
        try:
            self.client = MongoClient(self.mongodb_uri, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            
            self.db = self.client[self.database_name]
            self.collection = self.db[self.collection_name]
            self.mongodb_connected = True
            
            logger.info(f"✅ Connected to MongoDB: {self.database_name}.{self.collection_name}")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.warning(f"⚠️ MongoDB connection failed: {e}. Using file cache fallback.")
            self.mongodb_connected = False
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected MongoDB error: {e}")
            self.mongodb_connected = False
            return False
    
    def store_weather_data(self, weather_records: List[Dict[str, Any]]) -> bool:
        """
        Store weather data in MongoDB or file cache
        
        Args:
            weather_records: List of weather data records
            
        Returns:
            Storage success status
        """
        if not weather_records:
            logger.warning("No weather data to store")
            return False
        
        logger.info(f"Storing {len(weather_records)} weather records...")
        
        # Add metadata
        processed_records = []
        for record in weather_records:
            processed_record = {
                **record,
                "stored_at": datetime.utcnow(),
                "data_source": "aemet_api" if "indicativo" in record else "sample_data",
                "version": "v5.0"
            }
            processed_records.append(processed_record)
        
        # Try MongoDB first
        if self.mongodb_connected and self.collection:
            try:
                # Clear existing data
                self.collection.delete_many({})
                
                # Insert new data
                result = self.collection.insert_many(processed_records)
                logger.info(f"✅ Stored {len(result.inserted_ids)} weather records in MongoDB")
                
                # Create indexes for performance
                self._create_indexes()
                
                # Cache to file as backup
                self._cache_to_file(processed_records)
                return True
                
            except Exception as e:
                logger.error(f"❌ MongoDB storage failed: {e}. Falling back to file cache.")
        
        # Fallback to file cache
        return self._cache_to_file(processed_records)
    
    def _create_indexes(self):
        """Create MongoDB indexes for performance"""
        try:
            if self.collection:
                # Index on province and month for fast queries
                self.collection.create_index([("provincia", 1), ("month", 1)])
                self.collection.create_index([("indicativo", 1)])
                self.collection.create_index([("fecha", 1)])
                logger.info("✅ MongoDB indexes created")
        except Exception as e:
            logger.warning(f"⚠️ Index creation failed: {e}")
    
    def _cache_to_file(self, weather_records: List[Dict[str, Any]]) -> bool:
        """
        Cache weather data to file
        
        Args:
            weather_records: Weather data records
            
        Returns:
            Cache success status
        """
        try:
            with open(self.weather_cache_file, 'w', encoding='utf-8') as f:
                json.dump(weather_records, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"✅ Weather data cached to {self.weather_cache_file}")
            return True
            
        except Exception as e:
            logger.error(f"❌ File cache failed: {e}")
            return False
    
    def get_weather_data(self, province: Optional[str] = None, month: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieve weather data with optional filtering
        
        Args:
            province: Filter by province name
            month: Filter by month name  
            limit: Maximum records to return
            
        Returns:
            List of weather records
        """
        # Try MongoDB first
        if self.mongodb_connected and self.collection:
            try:
                query = {}
                if province:
                    query["provincia"] = {"$regex": province, "$options": "i"}
                if month:
                    query["month"] = {"$regex": month, "$options": "i"}
                
                records = list(self.collection.find(query).limit(limit))
                
                # Remove MongoDB ObjectId for JSON serialization
                for record in records:
                    if "_id" in record:
                        record["_id"] = str(record["_id"])
                
                logger.info(f"✅ Retrieved {len(records)} weather records from MongoDB")
                return records
                
            except Exception as e:
                logger.error(f"❌ MongoDB retrieval failed: {e}. Falling back to file cache.")
        
        # Fallback to file cache
        return self._load_from_cache(province, month, limit)
    
    def _load_from_cache(self, province: Optional[str] = None, month: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Load weather data from file cache with filtering
        
        Args:
            province: Filter by province name
            month: Filter by month name
            limit: Maximum records to return
            
        Returns:
            List of weather records
        """
        try:
            if not self.weather_cache_file.exists():
                logger.warning("No weather cache file found")
                return []
            
            with open(self.weather_cache_file, 'r', encoding='utf-8') as f:
                all_records = json.load(f)
            
            # Apply filters
            filtered_records = all_records
            
            if province:
                filtered_records = [
                    r for r in filtered_records 
                    if province.lower() in r.get("provincia", "").lower()
                ]
            
            if month:
                filtered_records = [
                    r for r in filtered_records 
                    if month.lower() in str(r.get("month", "")).lower()
                ]
            
            # Apply limit
            filtered_records = filtered_records[:limit]
            
            logger.info(f"✅ Retrieved {len(filtered_records)} weather records from cache")
            return filtered_records
            
        except Exception as e:
            logger.error(f"❌ Cache retrieval failed: {e}")
            return []
    
    def get_province_weather(self, province: str, month: Optional[str] = None) -> Dict[str, Any]:
        """
        Get weather summary for a specific province
        
        Args:
            province: Province name
            month: Optional month filter
            
        Returns:
            Weather summary dictionary
        """
        records = self.get_weather_data(province=province, month=month)
        
        if not records:
            return {
                "province": province,
                "month": month,
                "data_available": False,
                "message": f"No weather data found for {province}"
            }
        
        # Calculate summary statistics
        temps = [float(r.get("avg_temp", 0)) for r in records if r.get("avg_temp")]
        precips = [float(r.get("avg_prec", 0)) for r in records if r.get("avg_prec")]
        
        summary = {
            "province": province,
            "month": month,
            "data_available": True,
            "records_count": len(records),
            "temperature": {
                "avg": round(sum(temps) / len(temps), 1) if temps else 0,
                "min": round(min(temps), 1) if temps else 0,
                "max": round(max(temps), 1) if temps else 0
            },
            "precipitation": {
                "avg": round(sum(precips) / len(precips), 1) if precips else 0,
                "total": round(sum(precips), 1) if precips else 0
            },
            "sample_data": records[:3]  # Include sample records
        }
        
        return summary
    
    def get_monthly_weather_by_province(self) -> Dict[str, List[Dict]]:
        """
        Get weather data organized by province and month
        
        Returns:
            Dictionary with province -> monthly weather data
        """
        all_records = self.get_weather_data(limit=1000)
        
        if not all_records:
            return {}
        
        # Group by province
        province_weather = {}
        for record in all_records:
            province = record.get("provincia", "Unknown")
            
            if province not in province_weather:
                province_weather[province] = []
            
            province_weather[province].append({
                "month": record.get("month", "Unknown"),
                "avg_temp": record.get("avg_temp"),
                "avg_prec": record.get("avg_prec"),
                "avg_max_temp": record.get("avg_max_temp"),
                "avg_min_temp": record.get("avg_min_temp"),
                "fecha": record.get("fecha")
            })
        
        # Sort by month for each province
        for province in province_weather:
            province_weather[province] = sorted(
                province_weather[province], 
                key=lambda x: x.get("fecha", "")
            )
        
        return province_weather
    
    def validate_weather_data(self) -> Dict[str, Any]:
        """
        Validate stored weather data and return quality metrics
        
        Returns:
            Validation report dictionary
        """
        records = self.get_weather_data(limit=1000)
        
        if not records:
            return {
                "status": "failed",
                "message": "No weather data available for validation"
            }
        
        # Validation metrics
        total_records = len(records)
        provinces = set(r.get("provincia") for r in records if r.get("provincia"))
        months = set(str(r.get("month")) for r in records if r.get("month"))
        complete_records = sum(1 for r in records if all(r.get(field) for field in ["provincia", "avg_temp", "avg_prec"]))
        
        # Data quality assessment
        quality_score = (complete_records / total_records) * 100 if total_records > 0 else 0
        
        validation_report = {
            "status": "success",
            "total_records": total_records,
            "complete_records": complete_records,
            "provinces_count": len(provinces),
            "months_covered": len(months),
            "data_quality_score": round(quality_score, 1),
            "provinces_list": sorted(list(provinces)),
            "data_source": records[0].get("data_source", "unknown") if records else "unknown",
            "storage_backend": "mongodb" if self.mongodb_connected else "file_cache",
            "validated_at": datetime.utcnow().isoformat()
        }
        
        return validation_report
    
    def get_weather_for_forecasting(self, province: str, month: Optional[str] = None) -> Dict[str, Any]:
        """
        Get weather data for forecasting integration
        
        Args:
            province: Province name
            month: Optional month filter
            
        Returns:
            Weather data for forecasting
        """
        return self.get_province_weather(province, month)

    def close_connection(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")


# API endpoint functions for FastAPI integration
def get_weather_for_forecasting(province: str, month: Optional[str] = None) -> Dict[str, Any]:
    """
    API function to get weather data for forecasting integration
    
    Args:
        province: Province name
        month: Optional month filter
        
    Returns:
        Weather data for forecasting
    """
    connector = WeatherConnector()
    try:
        return connector.get_province_weather(province, month)
    finally:
        connector.close_connection()


def get_weather_summary() -> Dict[str, Any]:
    """
    API function to get overall weather data summary
    
    Returns:
        Weather data summary
    """
    connector = WeatherConnector()
    try:
        return connector.validate_weather_data()
    finally:
        connector.close_connection()


# CLI usage
if __name__ == "__main__":
    connector = WeatherConnector()
    
    # Test weather data retrieval
    madrid_weather = connector.get_province_weather("Madrid", "Enero")
    print("Madrid January weather:", madrid_weather)
    
    # Validation report
    validation = connector.validate_weather_data()
    print("Weather data validation:", validation)
    
    connector.close_connection()