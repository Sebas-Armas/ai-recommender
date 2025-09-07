#!/usr/bin/env python3
"""
TUI Agent v5.0 - Data Adapter for ai-recommender Integration
Adapts real data from ai-recommender MongoDB to TUI Agent format
"""

import os
import sys
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path

# Add ai-recommender utils to path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RECOMMENDER_DIR = BASE_DIR / "ai-recommender"
sys.path.append(str(RECOMMENDER_DIR))

try:
    from utils.mongo_helper import MongoHelper
except ImportError:
    # Fallback mode without MongoDB
    MongoHelper = None

logger = logging.getLogger(__name__)

class AIRecommenderDataAdapter:
    """
    Adapter to integrate real data from ai-recommender into TUI Agent v5.0
    """
    
    def __init__(self, fallback_mode: bool = True):
        """
        Initialize data adapter
        
        Args:
            fallback_mode: If True, works without MongoDB (using sample data)
        """
        self.fallback_mode = fallback_mode or MongoHelper is None
        self.mongo_helpers = {}
        
        if not self.fallback_mode:
            self._initialize_mongo_connections()
        else:
            logger.info("Running in fallback mode - using sample data")
    
    def _initialize_mongo_connections(self):
        """Initialize MongoDB connections for ai-recommender data"""
        try:
            self.mongo_helpers = {
                'places': MongoHelper("places"),
                'provinces': MongoHelper("provinces"), 
                'categories': MongoHelper("tourism_categories")
            }
            logger.info("MongoDB connections initialized successfully")
        except Exception as e:
            logger.warning(f"MongoDB connection failed: {e}")
            logger.info("Switching to fallback mode")
            self.fallback_mode = True
    
    def get_sample_reviews(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get sample reviews for testing (works in both modes)
        """
        if not self.fallback_mode and 'places' in self.mongo_helpers:
            return self._get_real_reviews(limit)
        else:
            return self._get_fallback_reviews(limit)
    
    def _get_real_reviews(self, limit: int) -> List[Dict[str, Any]]:
        """Get real reviews from MongoDB"""
        try:
            places = self.mongo_helpers['places'].find(
                filter={"reviews": {"$exists": True, "$ne": []}},
                limit=limit
            )
            
            reviews = []
            for place in places:
                for review in place.get('reviews', [])[:2]:  # Max 2 reviews per place
                    reviews.append({
                        'place_id': place['_id'],
                        'place_name': place.get('name', 'Unknown'),
                        'province': place.get('province', 'Unknown'),
                        'category': place.get('category', 'hotel'),
                        'text': review.get('cleanText', review.get('text', '')),
                        'language': review.get('lang', 'es'),
                        'rating': review.get('rating', 5),
                        'source': 'real_data'
                    })
                    
                    if len(reviews) >= limit:
                        break
                if len(reviews) >= limit:
                    break
            
            return reviews[:limit]
            
        except Exception as e:
            logger.error(f"Error fetching real reviews: {e}")
            return self._get_fallback_reviews(limit)
    
    def _get_fallback_reviews(self, limit: int) -> List[Dict[str, Any]]:
        """Generate sample reviews for testing"""
        sample_reviews = [
            {
                'place_id': 'hotel_madrid_001',
                'place_name': 'Hotel Centro Madrid',
                'province': 'Madrid',
                'category': 'hotel',
                'text': 'Excelente hotel en el centro de Madrid. Las habitaciones están muy limpias y el servicio es fantástico. La ubicación es perfecta para visitar los museos.',
                'language': 'es',
                'rating': 5,
                'source': 'sample_data'
            },
            {
                'place_id': 'restaurant_barcelona_001', 
                'place_name': 'Restaurante Barceloneta',
                'province': 'Barcelona',
                'category': 'restaurant',
                'text': 'La comida estaba deliciosa, especialmente la paella. El servicio fue un poco lento pero el ambiente es muy acogedor. Precio justo.',
                'language': 'es',
                'rating': 4,
                'source': 'sample_data'
            },
            {
                'place_id': 'hotel_sevilla_001',
                'place_name': 'Hotel Giralda Sevilla',
                'province': 'Sevilla', 
                'category': 'hotel',
                'text': 'Hotel con mucho encanto pero las habitaciones son pequeñas. La limpieza es correcta y el personal muy atento. Un poco caro para lo que ofrece.',
                'language': 'es',
                'rating': 3,
                'source': 'sample_data'
            },
            {
                'place_id': 'museum_bilbao_001',
                'place_name': 'Museo Guggenheim',
                'province': 'Bizkaia',
                'category': 'museum', 
                'text': 'Museo impresionante con una arquitectura increíble. Las exposiciones son fantásticas. El precio de entrada es alto pero vale la pena.',
                'language': 'es',
                'rating': 5,
                'source': 'sample_data'
            },
            {
                'place_id': 'hotel_valencia_001',
                'place_name': 'Hotel Ciudad de las Artes',
                'province': 'Valencia',
                'category': 'hotel',
                'text': 'Hotel moderno con instalaciones excelentes. La piscina es genial y la habitación muy cómoda. El desayuno podría ser mejor.',
                'language': 'es', 
                'rating': 4,
                'source': 'sample_data'
            },
            {
                'place_id': 'restaurant_granada_001',
                'place_name': 'Restaurante Albaicín',
                'province': 'Granada',
                'category': 'restaurant',
                'text': 'Comida típica andaluza deliciosa. El servicio es rápido y el ambiente muy auténtico. Precios razonables y buena ubicación.',
                'language': 'es',
                'rating': 4,
                'source': 'sample_data'
            },
            {
                'place_id': 'hotel_canarias_001',
                'place_name': 'Hotel Playa Canarias',
                'province': 'Las Palmas',
                'category': 'hotel', 
                'text': 'Hotel de playa con vistas espectaculares. Las habitaciones están bien pero un poco viejas. El servicio es bueno y la ubicación perfecta.',
                'language': 'es',
                'rating': 4,
                'source': 'sample_data'
            },
            {
                'place_id': 'attraction_cordoba_001',
                'place_name': 'Mezquita de Córdoba',
                'province': 'Córdoba',
                'category': 'attraction',
                'text': 'Monumento histórico impresionante, una joya del arte islámico. El ambiente es muy especial. El precio es justo para lo que se ve.',
                'language': 'es',
                'rating': 5,
                'source': 'sample_data'
            },
            {
                'place_id': 'hotel_mallorca_001',
                'place_name': 'Hotel Palma Beach',
                'province': 'Illes Balears',
                'category': 'hotel',
                'text': 'Hotel cerca de la playa con instalaciones buenas. La limpieza es excelente pero el servicio es lento. Precio alto para la temporada.',
                'language': 'es',
                'rating': 3,
                'source': 'sample_data'
            },
            {
                'place_id': 'restaurant_asturias_001',
                'place_name': 'Sidrería Asturiana',
                'province': 'Asturias',
                'category': 'restaurant',
                'text': 'Comida tradicional asturiana excelente. El ambiente es muy auténtico y el servicio familiar. Precios muy buenos.',
                'language': 'es',
                'rating': 5,
                'source': 'sample_data'
            }
        ]
        
        return sample_reviews[:limit]
    
    def get_provinces_data(self) -> List[Dict[str, Any]]:
        """
        Get provinces data (50 Spanish provinces)
        """
        if not self.fallback_mode and 'provinces' in self.mongo_helpers:
            try:
                return self.mongo_helpers['provinces'].find()
            except Exception as e:
                logger.error(f"Error fetching provinces: {e}")
        
        # Fallback: Spanish provinces data
        return [
            {'_id': 'ES-MD', 'province_name': 'Madrid', 'region': 'Madrid'},
            {'_id': 'ES-B', 'province_name': 'Barcelona', 'region': 'Cataluña'},
            {'_id': 'ES-SE', 'province_name': 'Sevilla', 'region': 'Andalucía'},
            {'_id': 'ES-V', 'province_name': 'Valencia', 'region': 'Valencia'},
            {'_id': 'ES-BI', 'province_name': 'Bizkaia', 'region': 'País Vasco'},
            {'_id': 'ES-GR', 'province_name': 'Granada', 'region': 'Andalucía'},
            {'_id': 'ES-GC', 'province_name': 'Las Palmas', 'region': 'Canarias'},
            {'_id': 'ES-CO', 'province_name': 'Córdoba', 'region': 'Andalucía'}, 
            {'_id': 'ES-PM', 'province_name': 'Illes Balears', 'region': 'Illes Balears'},
            {'_id': 'ES-O', 'province_name': 'Asturias', 'region': 'Asturias'}
        ]
    
    def get_categories_data(self) -> List[Dict[str, Any]]:
        """
        Get tourism categories data
        """
        if not self.fallback_mode and 'categories' in self.mongo_helpers:
            try:
                return self.mongo_helpers['categories'].find()
            except Exception as e:
                logger.error(f"Error fetching categories: {e}")
        
        # Fallback: Tourism categories
        return [
            {
                '_id': 'hotel',
                'name': 'Alojamiento',
                'topics': {
                    'servicio': ['es', 'en'], 
                    'limpieza': ['es', 'en'],
                    'ubicación': ['es', 'en'],
                    'precio': ['es', 'en'],
                    'habitación': ['es', 'en'],
                    'instalaciones': ['es', 'en']
                }
            },
            {
                '_id': 'restaurant',
                'name': 'Restauración',
                'topics': {
                    'comida': ['es', 'en'],
                    'servicio': ['es', 'en'], 
                    'precio': ['es', 'en'],
                    'ambiente': ['es', 'en'],
                    'ubicación': ['es', 'en']
                }
            },
            {
                '_id': 'attraction',
                'name': 'Atracción Turística',
                'topics': {
                    'servicio': ['es', 'en'],
                    'precio': ['es', 'en'],
                    'ubicación': ['es', 'en'],
                    'ambiente': ['es', 'en']
                }
            }
        ]
    
    def close_connections(self):
        """Close MongoDB connections"""
        if not self.fallback_mode:
            for helper in self.mongo_helpers.values():
                if hasattr(helper, 'close'):
                    helper.close()

# Test function
def test_data_adapter():
    """Test the data adapter"""
    print("Testing AI-Recommender Data Adapter...")
    print("=" * 50)
    
    adapter = AIRecommenderDataAdapter()
    
    # Test reviews
    print("Sample Reviews:")
    reviews = adapter.get_sample_reviews(5)
    for i, review in enumerate(reviews, 1):
        print(f"{i}. {review['place_name']} ({review['province']})")
        print(f"   Text: {review['text'][:100]}...")
        print(f"   Rating: {review['rating']}/5")
        print()
    
    # Test provinces
    print("Provinces Data:")
    provinces = adapter.get_provinces_data()
    for province in provinces[:5]:
        print(f"- {province['province_name']} ({province['_id']})")
    
    print(f"\nTotal provinces: {len(provinces)}")
    
    # Test categories
    print("\nCategories Data:")
    categories = adapter.get_categories_data()
    for category in categories:
        aspects = list(category['topics'].keys())
        print(f"- {category['name']}: {aspects}")
    
    adapter.close_connections()
    
    print("\n" + "=" * 50)
    print("Data adapter test completed!")

if __name__ == "__main__":
    test_data_adapter()