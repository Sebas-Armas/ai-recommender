#!/usr/bin/env python3
"""
Enhanced Search Algorithm for TUI Agent V5.0
Improved category-based search for places with better matching and scoring
"""

import re
from typing import List, Dict, Any, Optional, Tuple
import logging
from collections import defaultdict
from .mongodb_manager import MongoDBManager

class EnhancedPlaceSearcher:
    """Enhanced search algorithm for places by categories with better matching"""
    
    def __init__(self, mongodb_manager: MongoDBManager = None):
        self.db_manager = mongodb_manager or MongoDBManager()
        self.logger = logging.getLogger(__name__)
        
        # Enhanced category mappings with weights
        # CRITICAL: Use ENGLISH keys to match LLM Parser output
        self.category_mappings = {
            'gastronomic': {
                'primary_keywords': ['restaurant', 'bar', 'cafeteria', 'taberna', 'gastronom', 'food'],
                'secondary_keywords': ['meal', 'drink', 'cuisine', 'chef', 'kitchen', 'dining'],
                'place_types': ['restaurant', 'bar', 'cafe', 'food', 'meal_takeaway'],
                'categories': ['gastronomy', 'food', 'restaurant', 'culinary'],
                'weight': 1.0
            },
            'cultural': {
                'primary_keywords': ['museum', 'monument', 'church', 'cathedral', 'cultura', 'historic', 'art'],
                'secondary_keywords': ['heritage', 'archaeological', 'gallery', 'exhibition', 'cultural'],
                'place_types': ['museum', 'church', 'tourist_attraction', 'art_gallery', 'historical'],
                'categories': ['cultural', 'heritage', 'art', 'historic'],
                'weight': 1.0
            },
            'nature_adventure': {
                'primary_keywords': ['park', 'natural', 'senderismo', 'montaña', 'bosque', 'natura', 'garden'],
                'secondary_keywords': ['hiking', 'trail', 'forest', 'mountain', 'nature', 'outdoor'],
                'place_types': ['park', 'natural_feature', 'campground', 'hiking_area'],
                'categories': ['nature', 'outdoor', 'park', 'natural'],
                'weight': 1.0
            },
            'nightlife': {
                'primary_keywords': ['night', 'club', 'disco', 'pub', 'noctur', 'nightlife'],
                'secondary_keywords': ['cocktail', 'dancing', 'party', 'entertainment', 'live_music'],
                'place_types': ['night_club', 'bar', 'entertainment'],
                'categories': ['nightlife', 'entertainment', 'music'],
                'weight': 1.0
            },
            'aquatic': {
                'primary_keywords': ['playa', 'beach', 'costa', 'mar', 'litoral', 'ocean'],
                'secondary_keywords': ['seaside', 'coastal', 'waterfront', 'maritime', 'surf'],
                'place_types': ['beach', 'resort', 'marina'],
                'categories': ['beach', 'coastal', 'maritime'],
                'weight': 1.0
            },
            'shopping': {
                'primary_keywords': ['shop', 'store', 'market', 'mall', 'shopping', 'tienda'],
                'secondary_keywords': ['retail', 'boutique', 'center', 'plaza', 'comercial'],
                'place_types': ['shopping_mall', 'store', 'clothing_store', 'department_store'],
                'categories': ['shopping', 'retail', 'commercial'],
                'weight': 1.0
            }
        }
    
    def calculate_category_match_score(self, place: Dict, category: str) -> float:
        """Calculate how well a place matches a category (0-1 score)"""
        if category not in self.category_mappings:
            return 0.0
        
        mapping = self.category_mappings[category]
        score = 0.0
        max_score = 0.0
        
        # Get place data
        place_name = (place.get('name') or '').lower()
        place_types = [str(t).lower() for t in place.get('all_types', [])]
        place_category = (place.get('category_key') or '').lower()
        place_primary_type = (place.get('primaryType') or '').lower()
        place_type_field = (place.get('place_type') or '').lower()
        
        # 1. Primary keywords in name (weight: 3.0)
        max_score += 3.0
        for keyword in mapping['primary_keywords']:
            if keyword.lower() in place_name:
                score += 3.0
                break
        
        # 2. Secondary keywords in name (weight: 1.5)
        max_score += 1.5
        for keyword in mapping['secondary_keywords']:
            if keyword.lower() in place_name:
                score += 1.5
                break
        
        # 3. Place types match (weight: 1.0)
        max_score += 1.0
        for place_type in place_types:
            for expected_type in mapping['place_types']:
                if expected_type.lower() in place_type or place_type in expected_type.lower():
                    score += 1.0
                    break
            if score >= max_score - 0.5:  # Break if we found a match
                break
        
        # 4. Primary type match (weight: 4.0)
        max_score += 4.0
        for expected_type in mapping['place_types']:
            if expected_type.lower() in place_primary_type or place_primary_type in expected_type.lower():
                score += 4.0
                break
        
        # 5. Category key match (weight: 4.0)
        max_score += 4.0
        for expected_cat in mapping['categories']:
            if expected_cat.lower() in place_category or place_category in expected_cat.lower():
                score += 4.0
                break
        
        # 6. place_type field match (weight: 1.5)
        max_score += 1.5
        for expected_type in mapping['place_types']:
            if expected_type.lower() in place_type_field or place_type_field in expected_type.lower():
                score += 1.5
                break
        
        # Normalize score to 0-1 range
        normalized_score = score / max_score if max_score > 0 else 0.0
        
        return min(1.0, normalized_score)
    
    def search_places_by_category(
        self,
        province: str,
        category: str,
        min_score: float = 0.1,
        min_rating: float = 0.0,
        limit: int = 50
    ) -> List[Dict]:
        """
        Enhanced search for places by category with scoring, now with DB-side filtering.
        """
        if category not in self.category_mappings:
            self.logger.warning(f"Category '{category}' not found in mappings. Available: {list(self.category_mappings.keys())}")
            return []

        mapping = self.category_mappings[category]

        # Build a query to filter in the database
        # This will pre-filter documents to a much more relevant set
        db_query = {
            'province_name': {'$regex': f'^{province}$', '$options': 'i'},
            '$or': [
                {'primaryType': {'$in': mapping['place_types']}},
                {'category_key': {'$in': mapping['categories']}},
                {'all_types': {'$in': mapping['place_types']}},
                {'name': {'$regex': '|'.join(mapping['primary_keywords']), '$options': 'i'}}
            ]
        }

        try:
            # Access the 'places' collection directly through the db_manager
            places_collection = self.db_manager.db['places']
            
            # Fetch a larger, but pre-filtered, set of candidates
            candidate_places = list(places_collection.find(db_query).limit(500))

            if not candidate_places:
                self.logger.warning(f"No candidate places found for province: {province} and category: {category} with DB query.")
                return []

            # Now, score the smaller, more relevant set of candidates in Python
            scored_places = []
            for place in candidate_places:
                match_score = self.calculate_category_match_score(place, category)

                if match_score >= min_score:
                    place_rating = place.get('rating', 0.0)
                    if isinstance(place_rating, (int, float)) and place_rating >= min_rating:
                        enhanced_place = {
                            **place,
                            'match_score': match_score,
                            'category_match_score': match_score,
                            'search_category': category,
                            'enhanced_search': True
                        }
                        scored_places.append(enhanced_place)

            # Sort by match score (descending) then by rating (descending)
            scored_places.sort(key=lambda x: (x['match_score'], x.get('rating', 0.0)), reverse=True)

            return scored_places[:limit]

        except Exception as e:
            self.logger.error(f"Error in enhanced search: {e}")
            return []
    
    def search_multi_province_by_category(
        self, 
        provinces: List[str], 
        category: str,
        min_score: float = 0.4,
        min_rating: float = 4.0,
        max_per_province: int = 10
    ) -> Dict[str, List[Dict]]:
        """
        Search multiple provinces for places of a specific category
        
        Returns:
            Dict with province names as keys and lists of places as values
        """
        results = {}
        
        for province in provinces:
            places = self.search_places_by_category(
                province=province,
                category=category,
                min_score=min_score,
                min_rating=min_rating,
                limit=max_per_province
            )
            
            if places:
                results[province] = places
                self.logger.info(f"Found {len(places)} {category} places in {province}")
            else:
                self.logger.info(f"No {category} places found in {province}")
        
        return results
    
    def get_category_statistics(self, province: str) -> Dict[str, Dict]:
        """Get statistics about available categories in a province"""
        all_places = self.db_manager.get_places_by_province(province, limit=100)
        
        stats = {}
        for category in self.category_mappings.keys():
            matches = []
            for place in all_places:
                score = self.calculate_category_match_score(place, category)
                if score > 0.1:  # Very low threshold for stats
                    matches.append({'place': place.get('name', 'Unknown'), 'score': score})
            
            matches.sort(key=lambda x: x['score'], reverse=True)
            stats[category] = {
                'total_matches': len(matches),
                'avg_score': sum(m['score'] for m in matches) / len(matches) if matches else 0,
                'top_places': matches[:3]
            }
        
        return stats

# Utility function for easy access
def create_enhanced_searcher() -> EnhancedPlaceSearcher:
    """Create an instance of the enhanced searcher"""
    return EnhancedPlaceSearcher()
