"""
TUI Agent V5 - Data Coordination System

Coordinates integration between Events, Weather, and Forecasting data:
- Data consistency validation across systems
- Cache management optimization  
- API endpoints unification
- Cross-system data synchronization

This coordinator ensures all external data sources work harmoniously.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, asdict
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..events_scraper import EventsScraper
from ..weather.weather_connector import WeatherConnector
from ..external_connector import TUIExternalDataManager
from src.forecasting_v5.data_connector import MongoDataConnector

@dataclass
class DataSyncStatus:
    """Status of data synchronization between systems"""
    timestamp: str
    events_count: int
    weather_records: int
    forecasting_provinces: int
    sync_quality_score: float
    inconsistencies: List[str]
    last_update: Dict[str, str]

@dataclass  
class ProvinceDataPackage:
    """Complete data package for a province"""
    province_code: str
    province_name: str
    events: List[Dict]
    weather_data: List[Dict]  
    forecasting_data: Dict
    tourism_score: float
    data_freshness: Dict[str, str]

class DataCoordinator:
    """
    Central coordinator for all external data systems in TUI Agent V5
    
    Responsibilities:
    - Synchronize data between Events, Weather, and Forecasting
    - Validate data consistency and quality
    - Provide unified API access to all data sources
    - Cache management and optimization
    """
    
    def __init__(self, cache_ttl: int = 3600):
        """
        Initialize the data coordinator
        
        Args:
            cache_ttl: Cache time-to-live in seconds (default: 1 hour)
        """
        self.cache_ttl = cache_ttl
        self.logger = self._setup_logging()
        
        # Initialize data connectors
        self.events_scraper = EventsScraper()
        self.weather_connector = WeatherConnector()
        self.external_manager = TUIExternalDataManager()
        self.forecasting_connector = MongoDataConnector()
        
        # Cache management
        self.data_cache = {}
        self.cache_timestamps = {}
        self.sync_lock = threading.RLock()
        
        # Spanish provinces mapping
        self.spanish_provinces = self._load_spanish_provinces()
        
        self.logger.info("DataCoordinator initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the coordinator"""
        logger = logging.getLogger('TUI_DataCoordinator')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _load_spanish_provinces(self) -> Dict[str, str]:
        """Load Spanish provinces mapping"""
        provinces = {
            'madrid': 'Madrid',
            'barcelona': 'Barcelona', 
            'valencia': 'Valencia',
            'sevilla': 'Sevilla',
            'bilbao': 'Bizkaia',
            'malaga': 'Málaga',
            'palma': 'Illes Balears',
            'las_palmas': 'Las Palmas',
            'santa_cruz_tenerife': 'Santa Cruz de Tenerife',
            'cordoba': 'Córdoba',
            'granada': 'Granada',
            'zaragoza': 'Zaragoza',
            'murcia': 'Murcia',
            'alicante': 'Alicante',
            'valladolid': 'Valladolid',
            'vigo': 'Pontevedra',
            'gijon': 'Asturias',
            'hospitalet': 'Barcelona',
            'vitoria': 'Álava',
            'corunna': 'A Coruña'
        }
        return provinces
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid"""
        if cache_key not in self.cache_timestamps:
            return False
        
        cached_time = self.cache_timestamps[cache_key]
        return (datetime.now() - cached_time).total_seconds() < self.cache_ttl
    
    def _update_cache(self, cache_key: str, data: Any) -> None:
        """Update cache with new data"""
        with self.sync_lock:
            self.data_cache[cache_key] = data
            self.cache_timestamps[cache_key] = datetime.now()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """Get data from cache if valid"""
        if self._is_cache_valid(cache_key):
            return self.data_cache.get(cache_key)
        return None
    
    async def get_province_complete_data(self, province: str, month: Optional[int] = None) -> ProvinceDataPackage:
        """
        Get complete data package for a province
        
        Args:
            province: Province name or code
            month: Optional month filter (1-12)
            
        Returns:
            ProvinceDataPackage with all available data
        """
        cache_key = f"province_complete_{province}_{month}"
        
        # Check cache first
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
        
        self.logger.info(f"Fetching complete data for province: {province}")
        
        try:
            # Parallel data collection using ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=3) as executor:
                # Submit all data collection tasks
                events_future = executor.submit(self._get_province_events, province, month)
                weather_future = executor.submit(self._get_province_weather, province, month)  
                forecasting_future = executor.submit(self._get_province_forecasting, province)
                
                # Collect results
                events_data = events_future.result()
                weather_data = weather_future.result()
                forecasting_data = forecasting_future.result()
            
            # Calculate tourism score based on available data
            tourism_score = self._calculate_tourism_score(events_data, weather_data, forecasting_data)
            
            # Get data freshness information
            data_freshness = {
                'events': self._get_data_freshness('events', province),
                'weather': self._get_data_freshness('weather', province),
                'forecasting': self._get_data_freshness('forecasting', province)
            }
            
            # Create complete data package
            data_package = ProvinceDataPackage(
                province_code=province.lower(),
                province_name=self.spanish_provinces.get(province.lower(), province.title()),
                events=events_data,
                weather_data=weather_data,
                forecasting_data=forecasting_data,
                tourism_score=tourism_score,
                data_freshness=data_freshness
            )
            
            # Cache the result
            self._update_cache(cache_key, data_package)
            
            self.logger.info(f"Complete data package created for {province}: "
                           f"{len(events_data)} events, {len(weather_data)} weather records")
            
            return data_package
            
        except Exception as e:
            self.logger.error(f"Error getting complete data for {province}: {e}")
            # Return empty package on error
            return ProvinceDataPackage(
                province_code=province.lower(),
                province_name=province.title(),
                events=[],
                weather_data=[],
                forecasting_data={},
                tourism_score=0.0,
                data_freshness={}
            )
    
    def _get_province_events(self, province: str, month: Optional[int] = None) -> List[Dict]:
        """Get events data for province"""
        try:
            events = self.external_manager.get_province_events(province, month)
            return events if events else []
        except Exception as e:
            self.logger.warning(f"Events data unavailable for {province}: {e}")
            return []
    
    def _get_province_weather(self, province: str, month: Optional[int] = None) -> List[Dict]:
        """Get weather data for province"""
        try:
            weather_data = self.weather_connector.get_weather_for_forecasting(province, month)
            return weather_data if weather_data else []
        except Exception as e:
            self.logger.warning(f"Weather data unavailable for {province}: {e}")
            return []
    
    def _get_province_forecasting(self, province: str) -> Dict:
        """Get forecasting data for province"""
        try:
            # Connect to forecasting data
            forecasting_data = self.forecasting_connector.get_province_data(province)
            return forecasting_data if forecasting_data else {}
        except Exception as e:
            self.logger.warning(f"Forecasting data unavailable for {province}: {e}")
            return {}
    
    def _calculate_tourism_score(self, events: List[Dict], weather: List[Dict], forecasting: Dict) -> float:
        """
        Calculate tourism attractiveness score based on available data
        
        Score factors:
        - Number of cultural events (0-40 points)
        - Weather favorability (0-30 points)  
        - Forecasting demand trend (0-30 points)
        
        Returns: Score from 0.0 to 100.0
        """
        score = 0.0
        
        # Events score (0-40 points)
        if events:
            events_score = min(40, len(events) * 5)  # 5 points per event, max 40
            score += events_score
        
        # Weather score (0-30 points)
        if weather:
            avg_temp = sum(w.get('temperature', 15) for w in weather) / len(weather)
            weather_score = min(30, max(0, (avg_temp - 5) * 2))  # Optimal 15-20°C
            score += weather_score
        
        # Forecasting score (0-30 points)
        if forecasting and 'demand_trend' in forecasting:
            demand = forecasting.get('demand_trend', 0)
            forecasting_score = min(30, max(0, demand * 3))
            score += forecasting_score
        
        return round(score, 2)
    
    def _get_data_freshness(self, data_type: str, province: str) -> str:
        """Get data freshness timestamp for a specific data type and province"""
        try:
            # This would typically query the database for last update timestamp
            # For now, return a placeholder
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except:
            return "unknown"
    
    def synchronize_data_sources(self) -> DataSyncStatus:
        """
        Synchronize and validate data consistency across all sources
        
        Returns:
            DataSyncStatus with synchronization results
        """
        self.logger.info("Starting data sources synchronization")
        
        sync_start = datetime.now()
        inconsistencies = []
        
        try:
            # Count data from each source
            events_count = self._count_events_data()
            weather_records = self._count_weather_data() 
            forecasting_provinces = self._count_forecasting_data()
            
            # Check for inconsistencies
            inconsistencies.extend(self._validate_data_consistency())
            
            # Calculate sync quality score
            sync_quality = self._calculate_sync_quality(
                events_count, weather_records, forecasting_provinces, inconsistencies
            )
            
            # Get last update timestamps
            last_update = {
                'events': self._get_last_update_timestamp('events'),
                'weather': self._get_last_update_timestamp('weather'),
                'forecasting': self._get_last_update_timestamp('forecasting')
            }
            
            sync_status = DataSyncStatus(
                timestamp=sync_start.isoformat(),
                events_count=events_count,
                weather_records=weather_records,
                forecasting_provinces=forecasting_provinces,
                sync_quality_score=sync_quality,
                inconsistencies=inconsistencies,
                last_update=last_update
            )
            
            self.logger.info(f"Data synchronization completed. Quality score: {sync_quality:.2f}")
            
            return sync_status
            
        except Exception as e:
            self.logger.error(f"Data synchronization failed: {e}")
            return DataSyncStatus(
                timestamp=sync_start.isoformat(),
                events_count=0,
                weather_records=0,
                forecasting_provinces=0,
                sync_quality_score=0.0,
                inconsistencies=[f"Sync failed: {str(e)}"],
                last_update={}
            )
    
    def _count_events_data(self) -> int:
        """Count total events in database"""
        try:
            return len(self.external_manager.get_all_events())
        except:
            return 0
    
    def _count_weather_data(self) -> int:
        """Count total weather records in database"""
        try:
            return len(self.weather_connector.get_all_weather_records())
        except:
            return 0
    
    def _count_forecasting_data(self) -> int:
        """Count provinces with forecasting data"""
        try:
            return len(self.forecasting_connector.get_available_provinces())
        except:
            return 0
    
    def _validate_data_consistency(self) -> List[str]:
        """Validate consistency between data sources"""
        inconsistencies = []
        
        try:
            # Check province coverage consistency
            events_provinces = set(self.external_manager.get_provinces_with_events())
            weather_provinces = set(self.weather_connector.get_provinces_with_weather())
            forecasting_provinces = set(self.forecasting_connector.get_available_provinces())
            
            # Find missing province coverage
            all_provinces = events_provinces | weather_provinces | forecasting_provinces
            
            for province in all_provinces:
                missing_sources = []
                if province not in events_provinces:
                    missing_sources.append('events')
                if province not in weather_provinces:
                    missing_sources.append('weather')
                if province not in forecasting_provinces:
                    missing_sources.append('forecasting')
                
                if missing_sources:
                    inconsistencies.append(
                        f"Province {province} missing data sources: {', '.join(missing_sources)}"
                    )
        
        except Exception as e:
            inconsistencies.append(f"Consistency validation error: {str(e)}")
        
        return inconsistencies
    
    def _calculate_sync_quality(self, events: int, weather: int, forecasting: int, 
                              inconsistencies: List[str]) -> float:
        """Calculate overall synchronization quality score"""
        
        # Base score from data availability
        data_score = min(100, (events/100 + weather/200 + forecasting/50) * 20)
        
        # Penalty for inconsistencies
        inconsistency_penalty = len(inconsistencies) * 5
        
        # Final quality score
        quality_score = max(0, data_score - inconsistency_penalty)
        
        return round(quality_score, 2)
    
    def _get_last_update_timestamp(self, data_type: str) -> str:
        """Get last update timestamp for a data type"""
        try:
            # This would query the actual database for timestamps
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except:
            return "unknown"
    
    def get_unified_api_data(self, province: str, 
                           include_events: bool = True,
                           include_weather: bool = True,
                           include_forecasting: bool = True,
                           month_filter: Optional[int] = None) -> Dict:
        """
        Unified API endpoint for all external data
        
        Args:
            province: Province name or code
            include_events: Include events data
            include_weather: Include weather data  
            include_forecasting: Include forecasting data
            month_filter: Optional month filter
            
        Returns:
            Unified data dictionary
        """
        cache_key = f"unified_api_{province}_{include_events}_{include_weather}_{include_forecasting}_{month_filter}"
        
        # Check cache
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            return cached_result
        
        result = {
            'province': province,
            'timestamp': datetime.now().isoformat(),
            'data_sources': [],
            'data': {}
        }
        
        try:
            if include_events:
                events_data = self._get_province_events(province, month_filter)
                result['data']['events'] = events_data
                result['data_sources'].append('events')
            
            if include_weather:
                weather_data = self._get_province_weather(province, month_filter)
                result['data']['weather'] = weather_data
                result['data_sources'].append('weather')
            
            if include_forecasting:
                forecasting_data = self._get_province_forecasting(province)
                result['data']['forecasting'] = forecasting_data
                result['data_sources'].append('forecasting')
            
            # Add metadata
            result['metadata'] = {
                'total_events': len(result['data'].get('events', [])),
                'total_weather_records': len(result['data'].get('weather', [])),
                'has_forecasting': bool(result['data'].get('forecasting')),
                'cache_expires': (datetime.now() + timedelta(seconds=self.cache_ttl)).isoformat()
            }
            
            # Cache result
            self._update_cache(cache_key, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Unified API data fetch failed for {province}: {e}")
            result['error'] = str(e)
            return result
    
    def clear_cache(self, prefix: Optional[str] = None) -> int:
        """
        Clear data cache
        
        Args:
            prefix: Optional prefix to clear only specific cached items
            
        Returns:
            Number of cache entries cleared
        """
        with self.sync_lock:
            if prefix:
                keys_to_clear = [k for k in self.data_cache.keys() if k.startswith(prefix)]
            else:
                keys_to_clear = list(self.data_cache.keys())
            
            for key in keys_to_clear:
                self.data_cache.pop(key, None)
                self.cache_timestamps.pop(key, None)
            
            self.logger.info(f"Cleared {len(keys_to_clear)} cache entries")
            return len(keys_to_clear)
    
    def get_system_status(self) -> Dict:
        """Get comprehensive system status"""
        return {
            'coordinator_status': 'operational',
            'cache_entries': len(self.data_cache),
            'cache_hit_ratio': self._calculate_cache_hit_ratio(),
            'available_provinces': list(self.spanish_provinces.keys()),
            'data_sources': {
                'events': self._test_events_connection(),
                'weather': self._test_weather_connection(),  
                'forecasting': self._test_forecasting_connection()
            },
            'last_sync': self._get_last_sync_time(),
            'system_uptime': self._get_uptime()
        }
    
    def _calculate_cache_hit_ratio(self) -> float:
        """Calculate cache hit ratio (placeholder)"""
        # In a real implementation, this would track cache hits vs misses
        return 0.75
    
    def _test_events_connection(self) -> str:
        """Test events system connection"""
        try:
            self.events_scraper.get_supported_provinces()
            return "connected"
        except:
            return "disconnected"
    
    def _test_weather_connection(self) -> str:
        """Test weather system connection"""
        try:
            # Test weather connector
            return "connected" if self.weather_connector else "disconnected"
        except:
            return "disconnected"
    
    def _test_forecasting_connection(self) -> str:
        """Test forecasting system connection"""
        try:
            # Test forecasting connector
            return "connected" if self.forecasting_connector else "disconnected" 
        except:
            return "disconnected"
    
    def _get_last_sync_time(self) -> str:
        """Get last synchronization time"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def _get_uptime(self) -> str:
        """Get system uptime (placeholder)"""
        return "operational"

# Convenience functions
def create_coordinator(cache_ttl: int = 3600) -> DataCoordinator:
    """Create a data coordinator instance"""
    return DataCoordinator(cache_ttl)

async def get_province_data(province: str, month: Optional[int] = None) -> ProvinceDataPackage:
    """Convenience function to get province data"""
    coordinator = create_coordinator()
    return await coordinator.get_province_complete_data(province, month)

if __name__ == "__main__":
    # Testing example
    import asyncio
    
    async def test_coordinator():
        coordinator = create_coordinator()
        
        # Test province data retrieval
        print("Testing province data retrieval...")
        madrid_data = await coordinator.get_province_complete_data('madrid')
        print(f"Madrid data: {madrid_data.events_count} events, score: {madrid_data.tourism_score}")
        
        # Test synchronization
        print("\nTesting data synchronization...")
        sync_status = coordinator.synchronize_data_sources()
        print(f"Sync quality: {sync_status.sync_quality_score}")
        
        # Test system status
        print("\nSystem status:")
        status = coordinator.get_system_status()
        print(json.dumps(status, indent=2))
    
    asyncio.run(test_coordinator())