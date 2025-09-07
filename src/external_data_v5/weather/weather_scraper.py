"""
WeatherScraper V5 - AEMET API Integration
Migrated and adapted from ai-recommender/03_external_data/scripts/weather/web_scrapping/historical_weather.py

Enhanced for TUI Agent V5:
- Windows compatibility (removed swagger_client dependency issues)
- Integrated with TUI Agent data structure
- MongoDB-ready output format
- Enhanced error handling and logging
"""

import os
import requests
import json
import time
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WeatherScraper:
    """
    AEMET API Weather Scraper for Spanish provinces
    Fetches historical weather data for tourism forecasting
    """
    
    def __init__(self, api_key: Optional[str] = None, data_dir: Optional[str] = None):
        """
        Initialize WeatherScraper
        
        Args:
            api_key: AEMET API key (env: AEMET_API_KEY)
            data_dir: Data directory for cache and output
        """
        self.api_key = api_key or os.getenv("AEMET_API_KEY")
        self.data_dir = Path(data_dir) if data_dir else Path("data/weather")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # AEMET API configuration
        self.base_url = "https://opendata.aemet.es/opendata"
        self.start_year = 2015
        self.end_year = 2024
        self.chunk_size = 3  # 3-year chunks due to API limits
        
        # Station inventory for Spanish provinces
        self.inventory_file = self.data_dir / "weather_provinces_inventory.json"
        self.output_file = self.data_dir / "historical_weather_2015-2024.json"
        
        if not self.api_key or self.api_key == "PUT_YOUR_API_KEY_HERE":
            logger.warning("AEMET_API_KEY not configured. Using fallback mode.")
            self.api_key = None
    
    def _make_api_request(self, endpoint: str, params: Dict[str, Any] = None) -> Optional[Dict]:
        """
        Make robust API request to AEMET with retry logic
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            API response or None if failed
        """
        if not self.api_key:
            return None
            
        url = f"{self.base_url}{endpoint}"
        headers = {
            "api_key": self.api_key,
            "Accept": "application/json"
        }
        
        for attempt in range(3):
            try:
                response = requests.get(url, headers=headers, params=params, timeout=30)
                
                # Handle rate limiting
                if response.status_code == 429:
                    logger.warning("Rate limit hit (429). Waiting 60 seconds...")
                    time.sleep(60)
                    continue
                
                response.raise_for_status()
                response_json = response.json()
                
                # Check AEMET API response format
                if response_json.get('estado') == 200 and response_json.get('datos'):
                    return response_json
                else:
                    description = response_json.get('descripcion', 'No description')
                    logger.warning(f"API request successful but no data: {description}")
                    return None
                    
            except requests.exceptions.HTTPError as e:
                logger.error(f"HTTP Error: {e.response.status_code} - {e.response.text}")
                return None
            except requests.exceptions.RequestException as e:
                logger.warning(f"Network error (attempt {attempt + 1}): {e}")
                if attempt < 2:
                    time.sleep(5)
                else:
                    logger.error("Max retries reached")
                    return None
            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                return None
        
        return None
    
    def _download_data_from_url(self, data_url: str) -> Optional[List[Dict]]:
        """
        Download data from AEMET data URL with retry logic
        
        Args:
            data_url: URL to weather data
            
        Returns:
            Weather data list or None
        """
        for attempt in range(3):
            try:
                response = requests.get(data_url, timeout=30)
                response.raise_for_status()
                response.encoding = 'latin-1'  # AEMET uses latin-1 encoding
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.warning(f"Download error (attempt {attempt + 1}): {e}")
                if attempt < 2:
                    time.sleep(5)
                else:
                    logger.error("Max retries reached for data download")
                    return None
            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                return None
        
        return None
    
    def get_station_inventory(self) -> List[str]:
        """
        Get list of weather station codes for Spanish provinces
        
        Returns:
            List of station indicativo codes
        """
        # Sample Spanish weather stations (major provinces)
        # In production, this would be loaded from inventory file or AEMET stations API
        sample_stations = [
            "1109X",  # Cádiz-Observatorio
            "1387",   # Huelva-Ronda Este 
            "3195",   # Albacete-Los Llanos
            "3469A",  # Ciudad Real
            "4452",   # Guadalajara
            "8025",   # Barcelona-Zona Universitària
            "9771",   # Las Palmas-Gando Aeropuerto
            "C447",   # Santa Cruz de Tenerife
        ]
        
        if self.inventory_file.exists():
            try:
                with open(self.inventory_file, 'r', encoding='utf-8') as f:
                    stations = json.load(f)
                idemas = [station['indicativo'] for station in stations if 'indicativo' in station]
                logger.info(f"Loaded {len(idemas)} stations from inventory")
                return idemas
            except Exception as e:
                logger.warning(f"Error loading inventory: {e}. Using sample stations.")
        else:
            logger.info("No inventory file found. Using sample stations.")
        
        return sample_stations
    
    def scrape_historical_weather(self, station_codes: Optional[List[str]] = None) -> List[Dict]:
        """
        Scrape historical weather data for given stations
        
        Args:
            station_codes: List of station codes (optional)
            
        Returns:
            List of weather records
        """
        if not station_codes:
            station_codes = self.get_station_inventory()
        
        all_weather_data = []
        total_stations = len(station_codes)
        
        logger.info(f"Starting weather scraping for {total_stations} stations")
        
        for i, idema in enumerate(station_codes):
            logger.info(f"[{i + 1}/{total_stations}] Processing Station: {idema}")
            
            # Process data in chunks (3-year periods)
            for start_chunk_year in range(self.start_year, self.end_year + 1, self.chunk_size):
                end_chunk_year = min(start_chunk_year + self.chunk_size - 1, self.end_year)
                
                logger.info(f"  - Fetching period: {start_chunk_year}-{end_chunk_year}")
                
                # Get data URL from AEMET API
                endpoint = (
                    f"/api/valores/climatologicos/mensualesanuales/datos"
                    f"/anioini/{start_chunk_year}/aniofin/{end_chunk_year}/estacion/{idema}"
                )
                
                api_response = self._make_api_request(endpoint)
                
                if api_response and api_response.get('datos'):
                    # Download actual weather data
                    weather_data = self._download_data_from_url(api_response['datos'])
                    if weather_data:
                        logger.info(f"    ✅ Fetched {len(weather_data)} records")
                        all_weather_data.extend(weather_data)
                    else:
                        logger.warning(f"    ❌ Failed to download data")
                else:
                    logger.warning(f"    ❌ No data URL received")
                
                # Be respectful to API
                time.sleep(1.0)
        
        logger.info(f"Scraping completed. Total records: {len(all_weather_data)}")
        return all_weather_data
    
    def save_weather_data(self, weather_data: List[Dict], output_file: Optional[Path] = None) -> bool:
        """
        Save weather data to JSON file
        
        Args:
            weather_data: List of weather records
            output_file: Output file path (optional)
            
        Returns:
            Success status
        """
        output_path = output_file or self.output_file
        
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(weather_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Saved {len(weather_data)} records to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving weather data: {e}")
            return False
    
    def get_sample_weather_data(self) -> List[Dict]:
        """
        Generate sample weather data for testing when AEMET API is not available
        
        Returns:
            Sample weather data
        """
        import random
        from datetime import datetime, timedelta
        
        logger.info("Generating sample weather data (AEMET API not available)")
        
        provinces = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Las Palmas"]
        sample_data = []
        
        # Generate 2 years of monthly data per province
        start_date = datetime(2022, 1, 1)
        
        for province in provinces:
            for month in range(24):  # 24 months
                date = start_date + timedelta(days=month * 30)
                
                record = {
                    "indicativo": f"SAMPLE_{provinces.index(province):03d}",
                    "provincia": province,
                    "fecha": date.strftime("%Y-%m-%d"),
                    "tm_mes": f"{15 + random.uniform(-5, 10):.1f}",  # Avg temp
                    "p_mes": f"{random.uniform(0, 100):.1f}",        # Precipitation
                    "tm_max": f"{20 + random.uniform(-5, 15):.1f}",  # Max temp
                    "tm_min": f"{8 + random.uniform(-5, 8):.1f}",    # Min temp
                }
                sample_data.append(record)
        
        return sample_data
    
    def run(self) -> List[Dict]:
        """
        Main execution method for weather scraping
        
        Returns:
            Weather data (real or sample)
        """
        logger.info("🌤️ Starting WeatherScraper V5")
        
        if self.api_key:
            # Real AEMET API scraping
            weather_data = self.scrape_historical_weather()
            if weather_data:
                self.save_weather_data(weather_data)
                return weather_data
            else:
                logger.warning("Real API scraping failed, falling back to sample data")
        
        # Fallback to sample data
        sample_data = self.get_sample_weather_data()
        self.save_weather_data(sample_data, self.data_dir / "sample_weather_data.json")
        return sample_data


# CLI usage
if __name__ == "__main__":
    scraper = WeatherScraper()
    weather_data = scraper.run()
    print(f"✅ Weather scraping completed: {len(weather_data)} records")