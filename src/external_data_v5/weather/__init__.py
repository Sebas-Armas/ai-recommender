"""
Weather System V5 - AEMET Integration for TUI Agent
Migrated from ai-recommender/03_external_data/scripts/weather/

Components:
- WeatherScraper: AEMET API integration for historical data
- WeatherProcessor: Dask-based normalization and aggregation
- WeatherConnector: MongoDB integration for weather data
"""

from .weather_scraper import WeatherScraper
from .weather_processor import WeatherProcessor
from .weather_connector import WeatherConnector

__version__ = "5.0.0"
__author__ = "TUI Agent Team"

__all__ = [
    "WeatherScraper",
    "WeatherProcessor", 
    "WeatherConnector"
]