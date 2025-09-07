#!/usr/bin/env python3
"""
Weather Manager V5.0 - Climate data for TUI Agent scenarios
Provides weather/climate analysis for Spanish provinces using MongoDB
"""

import logging
from typing import Dict, Any, List
import pymongo
from urllib.parse import quote_plus

class WeatherManager:
    """Weather Manager for TUI Agent V5.0 - Uses MongoDB weather collection"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.client = None
        self.db = None
        self._connect_to_mongodb()
        
        # Fallback climate data (only used if MongoDB fails)
        self.fallback_climate_data = {
            'Madrid': {'avg_temp': 15.6, 'rainfall_mm': 420, 'climate_type': 'Continental Mediterranean'},
            'Barcelona': {'avg_temp': 16.8, 'rainfall_mm': 520, 'climate_type': 'Mediterranean'},
            'Valencia': {'avg_temp': 18.2, 'rainfall_mm': 450, 'climate_type': 'Mediterranean'},
            'Sevilla': {'avg_temp': 19.5, 'rainfall_mm': 480, 'climate_type': 'Mediterranean Hot'},
            'Málaga': {'avg_temp': 18.9, 'rainfall_mm': 380, 'climate_type': 'Subtropical Mediterranean'},
            'Granada': {'avg_temp': 16.1, 'rainfall_mm': 410, 'climate_type': 'Continental Mediterranean'},
            'Córdoba': {'avg_temp': 17.8, 'rainfall_mm': 390, 'climate_type': 'Mediterranean Hot'},
            'Bilbao': {'avg_temp': 14.2, 'rainfall_mm': 1100, 'climate_type': 'Oceanic'},
            'Almería': {'avg_temp': 19.8, 'rainfall_mm': 200, 'climate_type': 'Hot Semi-arid'},
            'Murcia': {'avg_temp': 18.7, 'rainfall_mm': 280, 'climate_type': 'Hot Semi-arid'},
            'Alicante': {'avg_temp': 18.4, 'rainfall_mm': 320, 'climate_type': 'Mediterranean'},
            'Las Palmas': {'avg_temp': 21.2, 'rainfall_mm': 150, 'climate_type': 'Subtropical Desert'},
            'Santa Cruz Tenerife': {'avg_temp': 21.8, 'rainfall_mm': 220, 'climate_type': 'Subtropical'},
            'Asturias': {'avg_temp': 13.5, 'rainfall_mm': 1200, 'climate_type': 'Oceanic'},
            'Galicia': {'avg_temp': 14.1, 'rainfall_mm': 1100, 'climate_type': 'Oceanic'},
            'Cantabria': {'avg_temp': 13.8, 'rainfall_mm': 1000, 'climate_type': 'Oceanic'},
        }
    
    def _connect_to_mongodb(self):
        """Connect to MongoDB weather collection"""
        try:
            # MongoDB credentials
            username = quote_plus("TFM_TUI")
            password = quote_plus("C0ntr@s3ñ@_TFM2025")
            host = "161.132.53.129:27017"
            
            uri = f"mongodb://{username}:{password}@{host}/admin"
            self.client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=10000)
            
            self.db = self.client['tui_agent']
            
            # Test connection
            self.client.admin.command('ping')
            self.logger.info("✅ Weather Manager connected to MongoDB")
            
        except Exception as e:
            self.logger.error(f"❌ MongoDB connection failed: {e}")
            self.client = None
            self.db = None
            self.logger.info("🔄 Using fallback weather data")
    
    def get_weather_forecast(self, province: str) -> Dict[str, Any]:
        """Get weather forecast for a province from MongoDB"""
        try:
            if self.db is not None:
                # Query MongoDB weather collection
                weather_data = list(self.db['weather'].find({"province": province.upper()}))
                
                if weather_data:
                    # Calculate annual averages from monthly data
                    annual_temp = sum(doc['avg_temp'] for doc in weather_data) / len(weather_data)
                    annual_rainfall = sum(doc['avg_prec'] for doc in weather_data) / len(weather_data)
                    
                    # Get climate classification
                    climate_type = self._classify_climate(annual_temp, annual_rainfall)
                    
                    forecast = {
                        'province': province,
                        'current_temp': annual_temp + (annual_temp * 0.1 * (0.5 - 0.5)),  # Slight variation
                        'avg_annual_temp': round(annual_temp, 1),
                        'annual_rainfall': round(annual_rainfall, 1),
                        'climate_type': climate_type,
                        'monthly_data': weather_data,
                        'season_recommendation': self._get_season_recommendation_from_data(weather_data),
                        'weather_score': self._calculate_weather_score_from_data(annual_temp, annual_rainfall),
                        'source': 'mongodb_weather_collection'
                    }
                    
                    return forecast
            
            # Fallback to hardcoded data
            return self._get_fallback_weather(province)
            
        except Exception as e:
            self.logger.error(f"Error getting weather for {province}: {e}")
            return self._get_fallback_weather(province)
    
    def _classify_climate(self, avg_temp: float, annual_rainfall: float) -> str:
        """Classify climate type based on temperature and rainfall"""
        if annual_rainfall < 300:
            if avg_temp > 18:
                return "Hot Semi-arid"
            else:
                return "Cold Semi-arid"
        elif annual_rainfall > 1000:
            return "Oceanic"
        elif avg_temp > 18:
            return "Mediterranean Hot"
        elif avg_temp > 15:
            return "Mediterranean"
        else:
            return "Continental Mediterranean"
    
    def _get_season_recommendation_from_data(self, monthly_data: List[Dict]) -> str:
        """Get best season recommendation from monthly data"""
        if not monthly_data:
            return "Datos no disponibles"
        
        annual_rainfall = sum(doc['avg_prec'] for doc in monthly_data) / len(monthly_data)
        avg_temp = sum(doc['avg_temp'] for doc in monthly_data) / len(monthly_data)
        
        if annual_rainfall < 300:
            return "Excelente todo el año (clima seco)"
        elif annual_rainfall > 900:
            return "Mejor de junio a septiembre (menos lluvia)"
        elif avg_temp > 18:
            return "Ideal primavera y otoño (clima templado)"
        else:
            return "Mejor de mayo a octubre"
    
    def _calculate_weather_score_from_data(self, avg_temp: float, annual_rainfall: float) -> float:
        """Calculate weather attractiveness score (1-10) from real data"""
        # Ideal: 15-20°C, <600mm rain
        temp_score = 10 - abs(17.5 - avg_temp) * 0.5
        rain_score = 10 - (annual_rainfall / 100)
        
        temp_score = max(1, min(10, temp_score))
        rain_score = max(1, min(10, rain_score))
        
        return round((temp_score + rain_score) / 2, 1)
    
    def _get_fallback_weather(self, province: str) -> Dict[str, Any]:
        """Get fallback weather data when MongoDB is unavailable"""
        climate_info = self.fallback_climate_data.get(province, {
            'avg_temp': 16.0, 
            'rainfall_mm': 500, 
            'climate_type': 'Mediterranean'
        })
        
        return {
            'province': province,
            'current_temp': climate_info['avg_temp'],
            'avg_annual_temp': climate_info['avg_temp'],
            'annual_rainfall': climate_info['rainfall_mm'],
            'climate_type': climate_info['climate_type'],
            'season_recommendation': 'Datos limitados disponibles',
            'weather_score': 7.0,
            'source': 'fallback_data'
        }
    
    def get_weather_score(self, province: str) -> float:
        """Public method to get weather score for a province (0.0-1.0 scale)"""
        try:
            weather_forecast = self.get_weather_forecast(province)
            score_10 = weather_forecast.get('weather_score', 7.0)
            return round(score_10 / 10.0, 2)
            
        except Exception as e:
            self.logger.warning(f"Error calculating weather score for {province}: {e}")
            return 0.5  # Default neutral score
    
    def get_weather_by_month(self, province: str, month: str) -> Dict[str, Any]:
        """Get weather data for a specific province and month"""
        try:
            if self.db is not None:
                weather_data = self.db['weather'].find_one({
                    "province": province.upper(),
                    "month": month.capitalize()
                })
                
                if weather_data:
                    return {
                        'province': province,
                        'month': month,
                        'avg_temp': weather_data['avg_temp'],
                        'avg_prec': weather_data['avg_prec'],
                        'avg_max_temp': weather_data['avg_max_temp'],
                        'avg_min_temp': weather_data['avg_min_temp'],
                        'source': 'mongodb_weather_collection'
                    }
            
            return {'error': f'No weather data found for {province} in {month}'}
            
        except Exception as e:
            self.logger.error(f"Error getting monthly weather for {province}/{month}: {e}")
            return {'error': str(e)}
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()