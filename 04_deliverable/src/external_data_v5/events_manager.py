#!/usr/bin/env python3
"""
Events Manager V5.0 - Cultural events and festivals for TUI Agent
Spanish festivals, cultural events, and tourism events database using MongoDB
"""

import logging
from typing import Dict, List, Any
import pymongo
from urllib.parse import quote_plus
from datetime import datetime

class EventsManager:
    """Events Manager for TUI Agent V5.0 - Uses MongoDB events collection"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.client = None
        self.db = None
        self._connect_to_mongodb()
        
        # Fallback events database (only used if MongoDB fails)
        self.fallback_events_database = {
            'Valencia': [
                {'name': 'Las Fallas', 'type': 'cultural', 'month': 'marzo', 'popularity': 9.5},
                {'name': 'Festival de Paella', 'type': 'gastronomic', 'month': 'septiembre', 'popularity': 7.2}
            ],
            'Sevilla': [
                {'name': 'Feria de Abril', 'type': 'traditional', 'month': 'abril', 'popularity': 9.2},
                {'name': 'Semana Santa', 'type': 'religious', 'month': 'abril', 'popularity': 9.0}
            ],
            'Madrid': [
                {'name': 'San Isidro', 'type': 'patronal', 'month': 'mayo', 'popularity': 8.5},
                {'name': 'Festival de Otoño', 'type': 'cultural', 'month': 'octubre', 'popularity': 7.8}
            ]
        }
    
    def _connect_to_mongodb(self):
        """Connect to MongoDB events collection"""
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
            self.logger.info("✅ Events Manager connected to MongoDB")
            
        except Exception as e:
            self.logger.error(f"❌ MongoDB connection failed: {e}")
            self.client = None
            self.db = None
            self.logger.info("🔄 Using fallback events data")
    
    def get_events_by_province(self, province: str) -> List[Dict[str, Any]]:
        """
        Get events for a specific province from MongoDB
        V5.1: Uses direct province_name query (post-migration)
        """
        try:
            if self.db is not None:
                # Consulta directa por province_name (optimizada)
                all_events_data = list(self.db['events'].find({"province_name": province}))
                
                if all_events_data:
                    self.logger.info(f"✅ Found {len(all_events_data)} real events for {province} via province_name")
                else:
                    # Fallback por código INE (compatibilidad)
                    province_code_mapping = {
                        'Madrid': ['28'], 'Barcelona': ['08'], 'Valencia': ['46'], 'Sevilla': ['41'],
                        'Málaga': ['29'], 'Alicante': ['03'], 'Castellón': ['12'], 'Murcia': ['30']
                    }
                    
                    province_codes = province_code_mapping.get(province, [])
                    if province_codes:
                        for code in province_codes:
                            events_data = list(self.db['events'].find({"province": code}))
                            all_events_data.extend(events_data)
                        
                        if all_events_data:
                            self.logger.info(f"✅ Found {len(all_events_data)} events for {province} via fallback codes")
                
                if all_events_data:
                    enriched_events = []
                    for event in all_events_data:
                        enriched_event = {
                            'name': event['name'],
                            'province': province,  # Use the requested region name
                            'original_province': event.get('province_name'),
                            'province_code': event.get('province_code'),
                            'dates': event.get('dates', {}),
                            'months': event.get('dates', {}).get('months', []),
                            'description': event.get('description', ''),
                            'categories': event.get('categories', []),
                            'year': datetime.now().year,
                            'estimated_visitors': self._estimate_visitors_from_categories(event.get('categories', [])),
                            'cultural_score': self._calculate_cultural_score(event.get('categories', [])),
                            'tourism_impact': self._calculate_tourism_impact_from_categories(event.get('categories', [])),
                            'source': 'mongodb_events_collection'
                        }
                        enriched_events.append(enriched_event)
                    
                    if enriched_events:
                        self.logger.info(f"✅ Found {len(enriched_events)} real events for {province}")
                        return enriched_events
            
            # Fallback to hardcoded data
            self.logger.warning(f"⚠️ No real events found for {province}, using fallback")
            return self._get_fallback_events(province)
            
        except Exception as e:
            self.logger.error(f"Error getting events for {province}: {e}")
            return self._get_fallback_events(province)
    
    def get_events_by_type(self, event_type: str) -> List[Dict[str, Any]]:
        """Get events by type (cultural, traditional, music, etc.) from MongoDB"""
        try:
            if self.db is not None:
                # Query events that contain the type in their categories
                events_data = list(self.db['events'].find({
                    "categories": {"$regex": event_type, "$options": "i"}
                }))
                
                matching_events = []
                for event in events_data:
                    matching_events.append({
                        'name': event['name'],
                        'province': event.get('province_name'),
                        'province_code': event.get('province_code'),
                        'dates': event.get('dates', {}),
                        'months': event.get('dates', {}).get('months', []),
                        'description': event.get('description', ''),
                        'categories': event.get('categories', []),
                        'cultural_score': self._calculate_cultural_score(event.get('categories', [])),
                        'source': 'mongodb_events_collection'
                    })
                
                # Sort by cultural score (descending)
                return sorted(matching_events, key=lambda x: x.get('cultural_score', 0), reverse=True)
            
            # Fallback to hardcoded search
            matching_events = []
            for province, events in self.fallback_events_database.items():
                for event in events:
                    if event.get('type') == event_type:
                        matching_events.append({
                            **event,
                            'province': province,
                            'source': 'fallback_data'
                        })
            
            return sorted(matching_events, key=lambda x: x.get('popularity', 0), reverse=True)
            
        except Exception as e:
            self.logger.error(f"Error getting events by type {event_type}: {e}")
            return []
    
    def get_events_by_month(self, month: str) -> List[Dict[str, Any]]:
        """Get events that occur in a specific month"""
        try:
            if self.db is not None:
                # Query events that have the specified month
                events_data = list(self.db['events'].find({
                    "dates.months": {"$in": [month.capitalize()]}
                }))
                
                monthly_events = []
                for event in events_data:
                    monthly_events.append({
                        'name': event['name'],
                        'province': event.get('province_name'),
                        'province_code': event.get('province_code'),
                        'dates': event.get('dates', {}),
                        'months': event.get('dates', {}).get('months', []),
                        'description': event.get('description', ''),
                        'categories': event.get('categories', []),
                        'cultural_score': self._calculate_cultural_score(event.get('categories', [])),
                        'source': 'mongodb_events_collection'
                    })
                
                return monthly_events
            
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting events for month {month}: {e}")
            return []
    
    def _calculate_cultural_score(self, categories: List[str]) -> float:
        """Calculate cultural importance score based on categories"""
        if not categories:
            return 5.0
        
        # Score mapping for different event types
        score_mapping = {
            'patrimonio': 9.5,
            'unesco': 9.5,
            'nacional': 8.5,
            'tradicional': 8.0,
            'cultural': 7.5,
            'religios': 7.0,
            'gastronom': 6.5,
            'music': 6.0,
            'local': 5.0
        }
        
        max_score = 5.0
        for category in categories:
            category_lower = category.lower()
            for key, score in score_mapping.items():
                if key in category_lower:
                    max_score = max(max_score, score)
        
        return max_score
    
    def _estimate_visitors_from_categories(self, categories: List[str]) -> int:
        """Estimate number of visitors based on event categories"""
        cultural_score = self._calculate_cultural_score(categories)
        base_visitors = int(cultural_score * 10000)  # Base calculation
        return max(1000, base_visitors)
    
    def _calculate_tourism_impact_from_categories(self, categories: List[str]) -> str:
        """Calculate tourism impact level from categories"""
        cultural_score = self._calculate_cultural_score(categories)
        
        if cultural_score >= 9.0:
            return "ALTO - Evento de nivel internacional"
        elif cultural_score >= 8.0:
            return "MEDIO-ALTO - Evento de nivel nacional"
        elif cultural_score >= 7.0:
            return "MEDIO - Evento de nivel regional"
        else:
            return "BAJO-MEDIO - Evento local"
    
    def _get_fallback_events(self, province: str) -> List[Dict[str, Any]]:
        """Get fallback events when MongoDB is unavailable"""
        events = self.fallback_events_database.get(province, [])
        
        if not events:
            # Generate generic events for provinces without specific data
            events = [
                {
                    'name': f'Festival de Verano {province}',
                    'type': 'cultural',
                    'month': 'julio',
                    'popularity': 6.5,
                    'province': province
                },
                {
                    'name': f'Fiestas Patronales {province}',
                    'type': 'traditional',
                    'month': 'agosto',
                    'popularity': 7.0,
                    'province': province
                }
            ]
        
        # Add current year and additional info
        enriched_events = []
        for event in events:
            enriched_event = {
                **event,
                'province': province,
                'year': datetime.now().year,
                'estimated_visitors': self._estimate_visitors(event.get('popularity', 5.0)),
                'cultural_score': event.get('popularity', 5.0),
                'tourism_impact': self._calculate_tourism_impact(event.get('popularity', 5.0)),
                'source': 'fallback_data'
            }
            enriched_events.append(enriched_event)
        
        return enriched_events
    
    def _estimate_visitors(self, popularity: float) -> int:
        """Estimate number of visitors based on popularity (fallback method)"""
        base_visitors = int(popularity * 10000)
        return max(1000, base_visitors)
    
    def _calculate_tourism_impact(self, popularity: float) -> str:
        """Calculate tourism impact level (fallback method)"""
        if popularity >= 9.0:
            return "ALTO - Evento de nivel internacional"
        elif popularity >= 8.0:
            return "MEDIO-ALTO - Evento de nivel nacional"
        elif popularity >= 7.0:
            return "MEDIO - Evento de nivel regional"
        else:
            return "BAJO-MEDIO - Evento local"
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()