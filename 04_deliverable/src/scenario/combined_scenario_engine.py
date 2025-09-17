#!/usr/bin/env python3
"""
Combined Scenario Engine V5.0 - Complete implementation of holistic multi-criteria search
Integrates all TUI Agent V5.0 components for complex tourism recommendations
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import numpy as np

# Import all TUI Agent components
from database.mongodb_manager import MongoDBManager
from database.enhanced_search import EnhancedPlaceSearcher
from external_data_v5.weather_manager import WeatherManager
from external_data_v5.events_manager import EventsManager
from forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
from absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer

class CombinedScenarioEngine:
    """
    Complete implementation of the Combined Scenario (Scenario 5)
    Multi-criteria search combining climate, places, occupancy, and events
    """
    
    def __init__(self, forecasting_engine=None, models_dir=None):
        self.logger = logging.getLogger(__name__)
        
        # Initialize all components
        self.db_manager = MongoDBManager()
        self.enhanced_searcher = EnhancedPlaceSearcher(self.db_manager)
        self.weather_manager = WeatherManager()
        self.events_manager = EventsManager()
        
        # Use provided forecasting engine or create new one
        if forecasting_engine is not None:
            self.forecasting_engine = forecasting_engine
        elif models_dir is not None:
            self.forecasting_engine = TUIAgentForecastingEngine(models_dir=models_dir)
        else:
            self.forecasting_engine = TUIAgentForecastingEngine()
            
        self.absa_analyzer = HybridABSAAnalyzer()
        
        # Get available provinces for forecasting
        self.available_provinces = self.forecasting_engine.get_available_provinces()
        
        self.logger.info("🌟 Combined Scenario Engine initialized")
    
    def define_search_criteria(
        self,
        # Weather criteria
        climate_type: str = "templado",  # caliente, templado, frio
        max_rainfall: float = 500.0,     # mm/year
        min_temperature: float = 15.0,   # °C
        min_weather_score: float = 0.7,  # 0.0-1.0
        
        # Places criteria  
        place_category: str = "gastronomia",  # gastronomia, cultura, naturaleza, etc.
        min_place_rating: float = 4.0,
        min_place_match_score: float = 0.4,
        
        # Occupancy criteria
        max_occupancy: float = 70.0,     # % max occupancy
        preferred_trend: str = "stable", # increasing, stable, decreasing
        
        # Events criteria
        min_cultural_score: float = 6.0, # 0-10 scale
        preferred_event_types: List[str] = None,
        
        # Optimization weights
        weights: Dict[str, float] = None
    ) -> Dict[str, Any]:
        """Define comprehensive search criteria for combined scenario"""
        
        if preferred_event_types is None:
            preferred_event_types = ["cultural", "tradicional"]
        
        if weights is None:
            weights = {
                'climate': 0.25,
                'places': 0.35,
                'occupancy': 0.25,
                'events': 0.15
            }
        
        # Validate weights sum to 1.0
        total_weight = sum(weights.values())
        if abs(total_weight - 1.0) > 0.01:
            self.logger.warning(f"Weights sum to {total_weight}, normalizing...")
            weights = {k: v/total_weight for k, v in weights.items()}
        
        criteria = {
            'climate': {
                'type': climate_type,
                'max_rainfall': max_rainfall,
                'min_temperature': min_temperature,
                'min_weather_score': min_weather_score
            },
            'places': {
                'category': place_category,
                'min_rating': min_place_rating,
                'min_match_score': min_place_match_score
            },
            'occupancy': {
                'max_occupancy': max_occupancy,
                'preferred_trend': preferred_trend
            },
            'events': {
                'min_cultural_score': min_cultural_score,
                'preferred_types': preferred_event_types
            },
            'weights': weights
        }
        
        return criteria
    
    def evaluate_climate_fitness(self, province: str, criteria: Dict) -> Dict[str, Any]:
        """Evaluate how well a province fits climate criteria"""
        climate_criteria = criteria['climate']
        
        weather_forecast = self.weather_manager.get_weather_forecast(province)
        weather_score = self.weather_manager.get_weather_score(province)
        
        # Extract climate data
        avg_temp = weather_forecast.get('avg_annual_temp', 15)
        annual_rainfall = weather_forecast.get('annual_rainfall', 500)
        climate_type = weather_forecast.get('climate_type', 'Unknown')
        
        # Classify climate category
        if avg_temp >= 20:
            climate_category = "caliente"
        elif avg_temp >= 15:
            climate_category = "templado"  
        else:
            climate_category = "frio"
        
        # Calculate climate fitness score (0-1)
        fitness_score = 0.0
        max_score = 4.0  # 4 criteria
        
        # 1. Climate type match
        if climate_category == climate_criteria['type']:
            fitness_score += 1.0
        
        # 2. Temperature criteria
        if avg_temp >= climate_criteria['min_temperature']:
            fitness_score += 1.0
        
        # 3. Rainfall criteria  
        if annual_rainfall <= climate_criteria['max_rainfall']:
            fitness_score += 1.0
            
        # 4. Weather score criteria
        if weather_score >= climate_criteria['min_weather_score']:
            fitness_score += 1.0
        
        normalized_fitness = fitness_score / max_score
        
        return {
            'fitness_score': normalized_fitness,
            'avg_temp': avg_temp,
            'annual_rainfall': annual_rainfall,
            'climate_category': climate_category,
            'climate_type': climate_type,
            'weather_score': weather_score,
            'passes_criteria': normalized_fitness >= 0.75,  # Must pass 3/4 criteria
            'source': weather_forecast.get('source', 'Unknown')
        }
    
    def evaluate_places_fitness(self, province: str, criteria: Dict) -> Dict[str, Any]:
        """Evaluate places fitness for a province based on category and quality"""
        places_criteria = criteria['places']
        
        # Use enhanced searcher
        places = self.enhanced_searcher.search_places_by_category(
            province=province,
            category=places_criteria['category'],
            min_score=places_criteria['min_match_score'],
            min_rating=places_criteria['min_rating'],
            limit=20
        )
        
        if not places:
            return {
                'fitness_score': 0.0,
                'places_count': 0,
                'avg_rating': 0.0,
                'avg_match_score': 0.0,
                'top_places': [],
                'passes_criteria': False
            }
        
        # Calculate metrics
        avg_rating = np.mean([p.get('rating', 0) for p in places])
        avg_match_score = np.mean([p.get('match_score', 0) for p in places])
        
        # Fitness score based on quantity and quality
        quantity_score = min(1.0, len(places) / 10)  # Normalize to max 10 places
        quality_score = (avg_rating / 5.0) * 0.6 + avg_match_score * 0.4
        
        fitness_score = quantity_score * 0.4 + quality_score * 0.6
        
        # Select top places for display
        top_places = []
        for place in places[:5]:
            top_places.append({
                'name': place.get('name', 'Unknown'),
                'rating': place.get('rating', 0),
                'match_score': place.get('match_score', 0),
                'address': place.get('address', 'No address')
            })
        
        return {
            'fitness_score': fitness_score,
            'places_count': len(places),
            'avg_rating': avg_rating,
            'avg_match_score': avg_match_score,
            'top_places': top_places,
            'passes_criteria': fitness_score >= 0.5 and len(places) >= 3
        }
    
    def evaluate_occupancy_fitness(self, province: str, criteria: Dict) -> Dict[str, Any]:
        """Evaluate occupancy fitness based on forecasting predictions"""
        occupancy_criteria = criteria['occupancy']
        
        if province not in self.available_provinces:
            return {
                'fitness_score': 0.3,  # Neutral score for unavailable provinces
                'avg_occupancy': None,
                'trend': 'unknown',
                'recommendation': 'No data available',
                'passes_criteria': False,
                'has_forecast': False
            }
        
        # Get forecasting prediction
        forecast = self.forecasting_engine.predict_demand(province, days_ahead=14)
        
        if 'error' in forecast:
            return {
                'fitness_score': 0.3,
                'avg_occupancy': None,
                'trend': 'error',
                'recommendation': forecast['error'],
                'passes_criteria': False,
                'has_forecast': False
            }
        
        summary = forecast['summary']
        avg_occupancy = summary['avg_occupancy']
        trend = summary['trend']
        recommendation = summary['recommendation']
        
        # Calculate fitness score
        fitness_score = 0.0
        
        # 1. Occupancy level (lower is better for tourism)
        if avg_occupancy <= occupancy_criteria['max_occupancy']:
            occupancy_fitness = 1.0 - (avg_occupancy / 100.0)  # Invert occupancy
            fitness_score += occupancy_fitness * 0.7
        
        # 2. Trend preference
        trend_bonus = 0.0
        if occupancy_criteria['preferred_trend'] == 'stable' and 'stable' in trend:
            trend_bonus = 0.3
        elif occupancy_criteria['preferred_trend'] == 'decreasing' and 'decreasing' in trend:
            trend_bonus = 0.3
        elif occupancy_criteria['preferred_trend'] == 'increasing' and 'increasing' in trend:
            trend_bonus = 0.15  # Less bonus for increasing occupancy
        
        fitness_score += trend_bonus
        fitness_score = min(1.0, fitness_score)  # Cap at 1.0
        
        return {
            'fitness_score': fitness_score,
            'avg_occupancy': avg_occupancy,
            'trend': trend,
            'recommendation': recommendation,
            'passes_criteria': avg_occupancy <= occupancy_criteria['max_occupancy'],
            'has_forecast': True
        }
    
    def evaluate_events_fitness(self, province: str, criteria: Dict) -> Dict[str, Any]:
        """Evaluate events fitness based on cultural scoring and types"""
        events_criteria = criteria['events']
        
        # Get all events for province
        events = self.events_manager.get_events_by_province(province)
        
        if not events:
            return {
                'fitness_score': 0.2,  # Small base score even without events
                'events_count': 0,
                'avg_cultural_score': 0.0,
                'matching_events': [],
                'passes_criteria': False
            }
        
        # Filter events by cultural score
        quality_events = [
            event for event in events 
            if event.get('cultural_score', 0) >= events_criteria['min_cultural_score']
        ]
        
        # Calculate fitness
        if not quality_events:
            fitness_score = 0.2  # Base score for having any events
        else:
            avg_cultural_score = np.mean([e.get('cultural_score', 0) for e in quality_events])
            
            # Fitness based on quantity and quality
            quantity_score = min(1.0, len(quality_events) / 5)  # Max 5 events
            quality_score = avg_cultural_score / 10.0  # Normalize to 0-1
            
            fitness_score = quantity_score * 0.4 + quality_score * 0.6
        
        # Prepare matching events for display
        matching_events = []
        for event in quality_events[:3]:  # Top 3
            matching_events.append({
                'name': event.get('name', 'Unknown'),
                'cultural_score': event.get('cultural_score', 0),
                'categories': event.get('categories', []),
                'months': event.get('months', [])
            })
        
        return {
            'fitness_score': fitness_score,
            'events_count': len(events),
            'quality_events_count': len(quality_events),
            'avg_cultural_score': np.mean([e.get('cultural_score', 0) for e in quality_events]) if quality_events else 0.0,
            'matching_events': matching_events,
            'passes_criteria': len(quality_events) > 0
        }
    
    def calculate_holistic_score(
        self, 
        climate_eval: Dict, 
        places_eval: Dict, 
        occupancy_eval: Dict, 
        events_eval: Dict,
        weights: Dict[str, float]
    ) -> float:
        """Calculate weighted holistic score from all components"""
        
        holistic_score = (
            climate_eval['fitness_score'] * weights['climate'] +
            places_eval['fitness_score'] * weights['places'] +
            occupancy_eval['fitness_score'] * weights['occupancy'] +
            events_eval['fitness_score'] * weights['events']
        )
        
        return holistic_score
    
    def execute_combined_search(
        self,
        provinces: List[str],
        criteria: Dict[str, Any],
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Execute complete combined scenario search across multiple provinces
        
        Args:
            provinces: List of provinces to evaluate
            criteria: Search criteria from define_search_criteria()
            top_n: Number of top results to return
            
        Returns:
            List of provinces with complete evaluation data, ranked by holistic score
        """
        
        results = []
        
        self.logger.info(f"🔍 Executing combined search across {len(provinces)} provinces")
        
        for province in provinces:
            self.logger.info(f"Evaluating {province}...")
            
            # Evaluate all dimensions
            climate_eval = self.evaluate_climate_fitness(province, criteria)
            places_eval = self.evaluate_places_fitness(province, criteria)
            occupancy_eval = self.evaluate_occupancy_fitness(province, criteria)
            events_eval = self.evaluate_events_fitness(province, criteria)
            
            # Calculate holistic score
            holistic_score = self.calculate_holistic_score(
                climate_eval, places_eval, occupancy_eval, events_eval, 
                criteria['weights']
            )
            
            # Determine if province passes minimum criteria
            passes_minimum = (
                climate_eval['passes_criteria'] and
                places_eval['passes_criteria'] and
                (occupancy_eval['passes_criteria'] or not occupancy_eval['has_forecast'])
            )
            
            # Compile result
            result = {
                'province': province,
                'holistic_score': holistic_score,
                'passes_minimum_criteria': passes_minimum,
                'climate': climate_eval,
                'places': places_eval,
                'occupancy': occupancy_eval,
                'events': events_eval,
                'search_timestamp': datetime.now().isoformat(),
                'criteria_used': {
                    'climate_type': criteria['climate']['type'],
                    'place_category': criteria['places']['category'],
                    'weights': criteria['weights']
                }
            }
            
            results.append(result)
            
            self.logger.info(f"  {province}: Score {holistic_score:.3f}, Passes: {passes_minimum}")
        
        # Sort by holistic score (descending)
        results.sort(key=lambda x: x['holistic_score'], reverse=True)
        
        # Return top N results
        return results[:top_n]
    
    def generate_recommendation_report(self, results: List[Dict]) -> str:
        """Generate a detailed recommendation report from search results"""
        if not results:
            return "No se encontraron provincias que cumplan los criterios especificados."
        
        report = []
        report.append("🏆 REPORTE DE RECOMENDACIONES - ESCENARIO COMBINADO")
        report.append("=" * 60)
        report.append(f"📅 Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Search criteria summary
        if results:
            criteria = results[0].get('criteria_used', {})
            report.append(f"🎯 Búsqueda: {criteria.get('place_category', 'N/A')} + clima {criteria.get('climate_type', 'N/A')}")
            weights = criteria.get('weights', {})
            weight_str = " | ".join([f"{k}({v:.0%})" for k, v in weights.items()])
            report.append(f"⚖️ Pesos: {weight_str}")
        
        report.append("")
        
        # Top recommendations
        for i, result in enumerate(results, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            province = result['province']
            score = result['holistic_score']
            
            report.append(f"{medal} {province.upper()} - Puntuación: {score:.3f}/1.0")
            
            # Climate summary
            climate = result['climate']
            report.append(f"   🌤️ Clima: {climate['avg_temp']}°C, {climate['annual_rainfall']}mm ({climate['climate_category']})")
            
            # Places summary  
            places = result['places']
            report.append(f"   🏛️ Lugares: {places['places_count']} encontrados (rating promedio: {places['avg_rating']:.1f})")
            
            # Occupancy summary
            occupancy = result['occupancy']
            if occupancy['has_forecast']:
                report.append(f"   📈 Ocupación: {occupancy['avg_occupancy']:.1f}% ({occupancy['trend']})")
            
            # Events summary
            events = result['events']
            if events['quality_events_count'] > 0:
                report.append(f"   🎉 Eventos: {events['quality_events_count']} eventos culturales (score: {events['avg_cultural_score']:.1f}/10)")
            
            # Top recommendations
            if places['top_places']:
                report.append(f"   🎯 Recomendados:")
                for place in places['top_places'][:2]:
                    report.append(f"      • {place['name']} ({place['rating']:.1f}★)")
            
            report.append("")
        
        return "\n".join(report)

# Utility functions
def create_combined_engine() -> CombinedScenarioEngine:
    """Create an instance of the combined scenario engine"""
    return CombinedScenarioEngine()

def quick_combined_search(
    place_type: str = "gastronomia",
    climate_type: str = "templado", 
    provinces: List[str] = None
) -> List[Dict]:
    """Quick search with default parameters"""
    if provinces is None:
        provinces = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Granada", "Córdoba"]
    
    engine = create_combined_engine()
    criteria = engine.define_search_criteria(
        climate_type=climate_type,
        place_category=place_type
    )
    
    return engine.execute_combined_search(provinces, criteria, top_n=5)