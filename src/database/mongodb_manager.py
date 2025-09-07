#!/usr/bin/env python3
"""
MongoDB Manager V5.0 - Wrapper for TUI Agent database operations
Compatible with existing data structure (20,097+ INE records)
"""

import pymongo
from urllib.parse import quote_plus
import logging
from typing import List, Dict, Any, Optional
import random

class MongoDBManager:
    """MongoDB Manager for TUI Agent V5.0"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.logger = logging.getLogger(__name__)
        self._connect()
    
    def _connect(self):
        """Connect to MongoDB"""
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
            self.logger.info("✅ Connected to MongoDB")
            
        except Exception as e:
            self.logger.error(f"❌ MongoDB connection failed: {e}")
            self.client = None
            self.db = None
    
    def get_places_by_province(self, province_name: str, limit: int = 100) -> List[Dict]:
        """Get places for a specific province using real MongoDB structure"""
        try:
            if self.db is None:
                return self._get_mock_places_for_province(province_name, limit)
            
            # Step 1: Get province_id from province name
            provinces_col = self.db['provinces']
            province_doc = provinces_col.find_one({"province_name": province_name})
            
            if not province_doc:
                self.logger.warning(f"Province {province_name} not found")
                return self._get_mock_places_for_province(province_name, limit)
            
            province_id = province_doc['_id']
            
            # Step 2: Get places for this province_id
            places_col = self.db['places']
            places = list(places_col.find({"province_id": province_id}).limit(limit))
            
            # Step 3: Enrich places with province name and correct displayName
            for place in places:
                place['province_name'] = province_name
                # FIXED: Use 'name' field instead of 'displayName' which is None in MongoDB
                real_name = place.get('name') or place.get('displayName')
                place['displayName'] = real_name or f"Lugar en {province_name}"
            
            return places
            
        except Exception as e:
            self.logger.error(f"Error getting places for {province_name}: {e}")
            return self._get_mock_places_for_province(province_name, limit)
    
    def get_places_sample(self, limit: int = 100) -> List[Dict]:
        """Get sample places from database (legacy method)"""
        try:
            if self.db is None:
                return self._get_mock_places(limit)
            
            places_col = self.db['places']
            places = list(places_col.find({}).limit(limit))
            
            return places
            
        except Exception as e:
            self.logger.error(f"Error getting places: {e}")
            return self._get_mock_places(limit)
    
    def get_all_provinces(self) -> List[Dict]:
        """Get all available provinces"""
        try:
            if self.db is None:
                return self._get_mock_provinces()
            
            provinces_col = self.db['provinces']
            provinces = list(provinces_col.find({}, {"province_name": 1, "_id": 1}))
            
            return provinces
            
        except Exception as e:
            self.logger.error(f"Error getting provinces: {e}")
            return self._get_mock_provinces()
    
    def _get_mock_places(self, limit: int) -> List[Dict]:
        """Generate mock places for testing when DB unavailable"""
        mock_places = []
        
        cities = ['Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Bilbao', 'Granada', 'Córdoba', 'Málaga']
        place_types = ['restaurant', 'hotel', 'attraction', 'bar', 'museum']
        
        for i in range(min(limit, 50)):
            city = random.choice(cities)
            place_type = random.choice(place_types)
            
            mock_place = {
                '_id': f"mock_{i}",
                'displayName': f"{place_type.title()} {city} {i+1}",
                'types': [place_type],
                'location': {'address': f"{city}, España"},
                'reviews': [
                    {
                        'rating': random.uniform(3.5, 5.0),
                        'text': f"Great {place_type} in {city}. Excellent service and quality.",
                        'publishedDate': '2024-01-15'
                    }
                ]
            }
            
            mock_places.append(mock_place)
        
        return mock_places
    
    def _get_mock_places_for_province(self, province_name: str, limit: int) -> List[Dict]:
        """Generate mock places for specific province"""
        mock_places = []
        
        place_types = ['restaurant', 'hotel', 'attraction', 'bar', 'museum']
        
        for i in range(min(limit, 20)):  # Generate up to 20 places per province
            place_type = random.choice(place_types)
            
            mock_place = {
                '_id': f"mock_{province_name}_{i}",
                'name': f"{place_type.title()} {province_name} {i+1}",
                'displayName': f"{place_type.title()} {province_name} {i+1}",
                'province_name': province_name,
                'types': [place_type],
                'location': {'address': f"{province_name}, España"},
                'reviews': [
                    {
                        'rating': random.uniform(3.8, 5.0),
                        'text': f"Great {place_type} in {province_name}. Excellent service and quality.",
                        'publishedDate': '2024-01-15'
                    },
                    {
                        'rating': random.uniform(3.5, 5.0),
                        'text': f"Nice experience in {province_name}. Good value for money.",
                        'publishedDate': '2024-02-20'
                    }
                ]
            }
            
            mock_places.append(mock_place)
        
        return mock_places
    
    def _get_mock_provinces(self) -> List[Dict]:
        """Generate mock provinces list"""
        spanish_provinces = [
            'Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Bilbao', 'Granada', 'Córdoba', 
            'Málaga', 'Cádiz', 'Almería', 'Murcia', 'Alicante', 'Teruel', 'Lugo', 'Cáceres'
        ]
        
        mock_provinces = []
        for i, province in enumerate(spanish_provinces):
            mock_provinces.append({
                '_id': f"mock_province_{i}",
                'province_name': province
            })
        
        return mock_provinces