#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TUI Agent V5 - External Data MongoDB Connector
==============================================

MongoDB integration for external data (events + weather) with fallback capabilities.
Provides unified interface for external data access in TUI Agent V5.

Features:
- MongoDB integration with TUI Agent V5 database
- Graceful fallback when MongoDB unavailable
- Events storage and retrieval by province
- Weather data storage and retrieval
- Data quality validation
- Performance monitoring
"""

import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass

try:
    from pymongo import MongoClient
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False
    MongoClient = None

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

@dataclass
class ExternalDataConfig:
    """Configuration for external data system."""
    mongodb_uri: str = "mongodb://TFM_TUI:C0ntr%40s3%C3%B1%40_TFM2025@161.132.53.129:27017/admin"
    database_name: str = "tui_agent"
    events_collection: str = "events"
    weather_collection: str = "weather"
    connection_timeout: int = 5000
    fallback_enabled: bool = True
    cache_events_file: str = "cache_events.json"
    cache_weather_file: str = "cache_weather.json"

class TUIExternalDataManager:
    """
    Unified external data manager for TUI Agent V5.
    
    Handles MongoDB integration with graceful fallback to file-based cache.
    """
    
    def __init__(self, config: Optional[ExternalDataConfig] = None):
        self.config = config or ExternalDataConfig()
        self.client = None
        self.db = None
        self.connected = False
        
        # Initialize MongoDB connection
        self._connect()
        
        # Performance metrics
        self.metrics = {
            "events_queries": 0,
            "weather_queries": 0,
            "mongodb_hits": 0,
            "fallback_hits": 0,
            "connection_errors": 0
        }
    
    def _connect(self) -> bool:
        """Establish MongoDB connection with error handling."""
        if not PYMONGO_AVAILABLE:
            logger.warning("PyMongo not available. Using fallback mode.")
            return False
        
        try:
            self.client = MongoClient(
                self.config.mongodb_uri,
                serverSelectionTimeoutMS=self.config.connection_timeout
            )
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[self.config.database_name]
            self.connected = True
            logger.info("✅ MongoDB connection established for external data")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.warning(f"MongoDB connection failed: {e}")
            if self.config.fallback_enabled:
                logger.info("📁 Fallback mode enabled - using file cache")
            self.metrics["connection_errors"] += 1
            return False
        except Exception as e:
            logger.error(f"Unexpected MongoDB error: {e}")
            self.metrics["connection_errors"] += 1
            return False
    
    def store_events(self, events_data: List[Dict[str, Any]]) -> bool:
        """
        Store events data in MongoDB.
        
        Args:
            events_data: List of event dictionaries
            
        Returns:
            Success status
        """
        if not events_data:
            logger.warning("No events data to store")
            return False
        
        try:
            if self.connected and self.db is not None:
                collection = self.db[self.config.events_collection]
                
                # Drop existing events to avoid duplicates
                collection.drop()
                
                # Insert new events with metadata
                enriched_events = []
                for event in events_data:
                    enriched_event = {
                        **event,
                        "stored_at": datetime.now().isoformat(),
                        "data_source": "external_data_v5",
                        "version": "5.4.0"
                    }
                    enriched_events.append(enriched_event)
                
                result = collection.insert_many(enriched_events)
                logger.info(f"✅ Stored {len(result.inserted_ids)} events in MongoDB")
                
                # Create indexes for efficient queries
                collection.create_index("province_code")
                collection.create_index("dates.months")
                collection.create_index("categories")
                
                return True
            else:
                # Fallback: store in file
                logger.info("📁 Using file fallback for events storage")
                with open(self.config.cache_events_file, "w", encoding="utf-8") as f:
                    json.dump(events_data, f, ensure_ascii=False, indent=2)
                return True
                
        except Exception as e:
            logger.error(f"Error storing events: {e}")
            # Try fallback
            if self.config.fallback_enabled:
                try:
                    with open(self.config.cache_events_file, "w", encoding="utf-8") as f:
                        json.dump(events_data, f, ensure_ascii=False, indent=2)
                    logger.info("📁 Events stored in fallback file")
                    return True
                except Exception as fe:
                    logger.error(f"Fallback storage failed: {fe}")
            return False
    
    def get_events_by_province(self, province_code: str) -> List[Dict[str, Any]]:
        """
        Retrieve events by province code.
        
        Args:
            province_code: 2-digit INE province code
            
        Returns:
            List of events for the province
        """
        self.metrics["events_queries"] += 1
        
        try:
            if self.connected and self.db is not None:
                collection = self.db[self.config.events_collection]
                events = list(collection.find({"province_code": province_code}))
                
                # Remove MongoDB _id for clean JSON
                for event in events:
                    event.pop("_id", None)
                
                self.metrics["mongodb_hits"] += 1
                logger.info(f"📊 Retrieved {len(events)} events for province {province_code} from MongoDB")
                return events
            else:
                # Fallback: read from file
                return self._get_events_from_file(province_code)
                
        except Exception as e:
            logger.error(f"Error retrieving events for province {province_code}: {e}")
            # Try fallback
            if self.config.fallback_enabled:
                return self._get_events_from_file(province_code)
            return []
    
    def get_province_events(self, province_code: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get events for a specific province.
        
        Args:
            province_code: Province code (e.g., 'madrid', 'barcelona')
            limit: Maximum number of events to return
            
        Returns:
            List of events for the province
        """
        return self.get_events_by_province(province_code)[:limit]

    def _get_events_from_file(self, province_code: str) -> List[Dict[str, Any]]:
        """Fallback method to get events from file cache."""
        try:
            with open(self.config.cache_events_file, "r", encoding="utf-8") as f:
                all_events = json.load(f)
            
            province_events = [
                event for event in all_events 
                if event.get("province_code") == province_code
            ]
            
            self.metrics["fallback_hits"] += 1
            logger.info(f"📁 Retrieved {len(province_events)} events for province {province_code} from file")
            return province_events
            
        except FileNotFoundError:
            logger.warning(f"Events cache file not found: {self.config.cache_events_file}")
            return []
        except Exception as e:
            logger.error(f"Error reading events from file: {e}")
            return []
    
    def get_all_events(self) -> List[Dict[str, Any]]:
        """Retrieve all events from storage."""
        self.metrics["events_queries"] += 1
        
        try:
            if self.connected and self.db is not None:
                collection = self.db[self.config.events_collection]
                events = list(collection.find({}))
                
                # Remove MongoDB _id
                for event in events:
                    event.pop("_id", None)
                
                self.metrics["mongodb_hits"] += 1
                logger.info(f"📊 Retrieved {len(events)} total events from MongoDB")
                return events
            else:
                # Fallback: read from file
                return self._get_all_events_from_file()
                
        except Exception as e:
            logger.error(f"Error retrieving all events: {e}")
            if self.config.fallback_enabled:
                return self._get_all_events_from_file()
            return []
    
    def _get_all_events_from_file(self) -> List[Dict[str, Any]]:
        """Fallback method to get all events from file."""
        try:
            with open(self.config.cache_events_file, "r", encoding="utf-8") as f:
                events = json.load(f)
            
            self.metrics["fallback_hits"] += 1
            logger.info(f"📁 Retrieved {len(events)} total events from file")
            return events
            
        except FileNotFoundError:
            logger.warning(f"Events cache file not found: {self.config.cache_events_file}")
            return []
        except Exception as e:
            logger.error(f"Error reading all events from file: {e}")
            return []
    
    def get_events_by_month(self, month: str) -> List[Dict[str, Any]]:
        """
        Get events that occur in a specific month.
        
        Args:
            month: Month name in English (e.g., "March", "September")
            
        Returns:
            List of events occurring in that month
        """
        self.metrics["events_queries"] += 1
        
        try:
            if self.connected and self.db is not None:
                collection = self.db[self.config.events_collection]
                events = list(collection.find({"dates.months": month}))
                
                # Remove MongoDB _id
                for event in events:
                    event.pop("_id", None)
                
                self.metrics["mongodb_hits"] += 1
                logger.info(f"📊 Retrieved {len(events)} events for month {month} from MongoDB")
                return events
            else:
                # Fallback: filter from file
                all_events = self._get_all_events_from_file()
                month_events = [
                    event for event in all_events
                    if month in event.get("dates", {}).get("months", [])
                ]
                return month_events
                
        except Exception as e:
            logger.error(f"Error retrieving events for month {month}: {e}")
            return []
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get connection status and metrics."""
        return {
            "connected": self.connected,
            "pymongo_available": PYMONGO_AVAILABLE,
            "fallback_enabled": self.config.fallback_enabled,
            "database": self.config.database_name,
            "metrics": self.metrics.copy()
        }
    
    def validate_data_quality(self) -> Dict[str, Any]:
        """Validate quality of stored events data."""
        try:
            all_events = self.get_all_events()
            
            if not all_events:
                return {"status": "no_data", "events_count": 0}
            
            # Quality checks
            total_events = len(all_events)
            events_with_description = sum(1 for e in all_events if e.get("description"))
            events_with_dates = sum(1 for e in all_events if e.get("dates", {}).get("months"))
            events_with_province = sum(1 for e in all_events if e.get("province_code"))
            
            provinces_covered = len(set(e.get("province_code") for e in all_events if e.get("province_code")))
            
            quality_report = {
                "status": "analyzed",
                "total_events": total_events,
                "events_with_description": events_with_description,
                "events_with_dates": events_with_dates,
                "events_with_province": events_with_province,
                "provinces_covered": provinces_covered,
                "description_coverage": round(events_with_description / total_events * 100, 1),
                "date_coverage": round(events_with_dates / total_events * 100, 1),
                "province_coverage": round(events_with_province / total_events * 100, 1)
            }
            
            logger.info(f"📊 Data quality: {quality_report}")
            return quality_report
            
        except Exception as e:
            logger.error(f"Error validating data quality: {e}")
            return {"status": "error", "message": str(e)}
    
    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("🔌 MongoDB connection closed")

# Convenience functions for external use
def get_events_by_province(province_code: str) -> List[Dict[str, Any]]:
    """Convenience function to get events by province."""
    manager = TUIExternalDataManager()
    try:
        return manager.get_events_by_province(province_code)
    finally:
        manager.close()

def get_weather_context(province_code: str) -> Dict[str, Any]:
    """Weather context using integrated WeatherManager V5.1"""
    from .weather_manager import WeatherManager
    
    logger.info(f"Weather context requested for province {province_code}")
    
    try:
        weather_manager = WeatherManager()
        weather_score = weather_manager.get_weather_score(province_code)
        weather_data = weather_manager.get_weather_by_month(province_code, 3)  # Default marzo
        
        return {
            "province_code": province_code,
            "status": "implemented",
            "weather_score": weather_score,
            "climate_data": weather_data,
            "integration": "WeatherManager V5.1"
        }
    except Exception as e:
        logger.error(f"Weather context error: {e}")
        return {
            "province_code": province_code,
            "status": "fallback",
            "error": str(e),
            "message": "Using fallback weather data"
        }

# For testing
if __name__ == "__main__":
    # Test external data manager
    manager = TUIExternalDataManager()
    
    # Test connection
    status = manager.get_connection_status()
    print(f"Connection status: {status}")
    
    # Test data quality (will work with empty data)
    quality = manager.validate_data_quality()
    print(f"Data quality: {quality}")
    
    manager.close()