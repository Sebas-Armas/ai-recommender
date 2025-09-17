"""
Weather System V5 - AEMET Integration for TUI Agent
Migrated from ai-recommender/03_external_data/scripts/weather/

Components:
- WeatherConnector: MongoDB integration for weather data
"""

from .weather_connector import WeatherConnector

__version__ = "5.0.0"
__author__ = "TUI Agent Team"

__all__ = [
    "WeatherConnector"
]