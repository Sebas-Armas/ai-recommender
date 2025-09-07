"""
TUIScenarioQueryEngine - Motor de consultas para 6 escenarios del equipo
Procesa queries de usuario y retorna recomendaciones basadas en Tablón Master pre-computado
Basado en especificaciones docs/Scenarios.pdf
"""
import logging
import re
from typing import Dict, List, Optional, Tuple, Any
from pymongo import MongoClient
from urllib.parse import quote_plus
from dataclasses import dataclass
import time
from collections import defaultdict

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass 
class ScenarioResult:
    """Resultado de un escenario específico"""
    scenario_id: int
    scenario_name: str
    query: str
    recommendations: List[Dict]
    processing_time: float
    total_matches: int


class TUIScenarioQueryEngine:
    """
    Motor de consultas que procesa los 6 escenarios definidos por el equipo
    utilizando el Tablón Master pre-computado para respuestas <50ms
    """
    
    def __init__(self, mongodb_uri: str = None):
        self.mongodb_uri = mongodb_uri or "mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@161.132.53.129:27017/admin"
        self.client = None
        self.db = None
        
        # Enhanced scenarios with extended keywords and patterns
        self.scenarios = {
            1: {
                'name': 'Viajar con pocos turistas',
                'description': 'Usuario quiere lugares con baja ocupación o experiencias auténticas',
                'core_keywords': ['pocos turistas', 'no turistas', 'tranquilo', 'poco ocupado', 'sin gente'],
                'extended_keywords': ['auténtico', 'autentico', 'local', 'típico', 'tradicional', 'genuino',
                                     'sin masas', 'no masificado', 'escondido', 'secreto', 'poco conocido',
                                     'rincón', 'rincon', 'alejado', 'remoto', 'virgen', 'paz', 'silencioso',
                                     'relajante', 'sereno', 'apacible'],
                'negative_keywords': ['concurrido', 'masificado', 'turístico', 'turistico'],
                'intent_patterns': [r'lugar.*auténtico', r'sitio.*local', r'experiencia.*genuina',
                                   r'destino.*tranquilo', r'sitio.*sin.*turistas', r'lugar.*típico'],
                'priority': ['forecasting.demand_level', 'scores.tourist_density_score', 'weather.climate_category', 'events.events_count']
            },
            2: {
                'name': 'Viajar con clima específico', 
                'description': 'Usuario especifica tipo de clima deseado',
                'core_keywords': ['clima', 'temperatura', 'caliente', 'frio', 'templado', 'calor', 'weather', 'hot', 'cold'],
                'extended_keywords': ['tiempo', 'meteorología', 'sol', 'lluvia', 'nieve', 'viento',
                                     'seco', 'húmedo', 'despejado', 'nublado'],
                'priority': ['weather.climate_category', 'forecasting.demand_level', 'places.overall_rating', 'events.events_count']
            },
            3: {
                'name': 'Viajar por tipo de lugares',
                'description': 'Usuario busca categoría específica de lugares o experiencias',
                'core_keywords': ['restaurante', 'museo', 'iglesia', 'playa', 'parque', 'cultura', 'gastronomia', 'naturaleza'],
                'extended_keywords': ['comida', 'comer', 'cenar', 'tapas', 'bar', 'cafetería',
                                     'arte', 'historia', 'monumento', 'castillo', 'palacio',
                                     'montaña', 'bosque', 'río', 'lago', 'compras', 'shopping', 'mercado', 'tiendas',
                                     'vida nocturna', 'discoteca', 'pub', 'copas',
                                     'barato', 'económico', 'low cost', 'presupuesto', 'precio',
                                     'caro', 'premium', 'lujo', 'exclusivo', 'gourmet'],
                'priority': ['places.overall_rating', 'events.events_count', 'weather.climate_category', 'forecasting.demand_level']
            },
            4: {
                'name': 'Viajar por tipo de eventos',
                'description': 'Usuario busca eventos específicos',
                'core_keywords': ['fiesta', 'festival', 'evento', 'celebracion', 'patronal', 'cultural', 'concierto'],
                'extended_keywords': ['espectáculo', 'show', 'actuación', 'feria', 'romería'],
                'priority': ['events.events_count', 'places.overall_rating', 'weather.climate_category', 'forecasting.demand_level']
            },
            5: {
                'name': 'Viajar por clima y lugares',
                'description': 'Usuario combina clima y tipo de lugar',
                'core_keywords': ['clima + lugar', 'sin lluvia', 'vida nocturna', 'precipitacion'],
                'combination_patterns': [r'(caliente|calor|sol).*y.*(restaurante|comida|playa)',
                                       r'(sin lluvia|seco).*y.*(cultura|museo|pasear)',
                                       r'(templado|agradable).*para.*(caminar|visitar)',
                                       r'(restaurante|gastronomia).*con.*(buen tiempo|sol)',
                                       r'(playa|costa).*y.*(calor|caliente)',
                                       r'mejor mes para.*', r'cuándo.*viajar', r'cuando.*ir.*a'],
                'priority': ['weather.avg_precipitation', 'places.overall_rating', 'events.events_count', 'forecasting.demand_level']
            }
        }
        
        # Mapeo de categorías de clima
        self.climate_mapping = {
            'caliente': ['caliente', 'calor', 'hot', 'warm', 'verano', 'sol'],
            'templado': ['templado', 'agradable', 'mild', 'comfortable', 'suave'],
            'frio': ['frio', 'fresco', 'cold', 'cool', 'invierno', 'frío']
        }
        
        # Mapeo de categorías de lugares
        self.place_categories_mapping = {
            'gastronomia': ['restaurant', 'food', 'cafe'],
            'cultura': ['museum', 'tourist_attraction', 'church'],
            'naturaleza': ['park', 'beach'],
            'ocio': ['shopping_mall', 'entertainment']
        }

    def connect_mongodb(self):
        """Conectar a MongoDB"""
        try:
            username = quote_plus('TFM_TUI')
            password = quote_plus('C0ntr@s3ñ@_TFM2025')
            uri = f'mongodb://{username}:{password}@161.132.53.129:27017/admin'
            
            self.client = MongoClient(uri)
            self.db = self.client['tui_agent']
            
            # Test connection
            self.db.admin.command('ping')
            logger.info("✅ Conexión MongoDB exitosa")
            
        except Exception as e:
            logger.error(f"❌ Error conexión MongoDB: {e}")
            raise

    def detect_scenario(self, query: str) -> int:
        """Enhanced scenario detection with intelligent NLP patterns"""
        query_lower = query.lower()
        scenario_scores = defaultdict(float)
        
        # Enhanced scoring system
        EXACT_MATCH_WEIGHT = 5
        EXTENDED_MATCH_WEIGHT = 3
        INTENT_PATTERN_WEIGHT = 4
        NEGATIVE_PENALTY = -2
        COMBINATION_BONUS = 6
        
        for scenario_id, scenario_info in self.scenarios.items():
            score = 0
            
            # Core keywords (high weight)
            if 'core_keywords' in scenario_info:
                for keyword in scenario_info['core_keywords']:
                    if keyword.lower() in query_lower:
                        score += EXACT_MATCH_WEIGHT
            
            # Extended keywords (medium weight)  
            if 'extended_keywords' in scenario_info:
                for keyword in scenario_info['extended_keywords']:
                    if keyword.lower() in query_lower:
                        score += EXTENDED_MATCH_WEIGHT
            
            # Intent patterns (regex matching)
            if 'intent_patterns' in scenario_info:
                for pattern in scenario_info['intent_patterns']:
                    if re.search(pattern, query_lower):
                        score += INTENT_PATTERN_WEIGHT
            
            # Negative keywords penalty
            if 'negative_keywords' in scenario_info:
                for neg_keyword in scenario_info['negative_keywords']:
                    if neg_keyword.lower() in query_lower:
                        score += NEGATIVE_PENALTY
            
            # Combination patterns (for scenario 5)
            if 'combination_patterns' in scenario_info:
                for pattern in scenario_info['combination_patterns']:
                    if re.search(pattern, query_lower):
                        score += COMBINATION_BONUS
            
            scenario_scores[scenario_id] = score
        
        # Special logic for edge cases
        
        # Economic/price-related queries → Scenario 3 with boost
        if any(word in query_lower for word in ['barato', 'económico', 'low cost', 'presupuesto', 'precio']):
            scenario_scores[3] += COMBINATION_BONUS
            
        # Premium/luxury queries → Scenario 3 with boost  
        if any(word in query_lower for word in ['caro', 'premium', 'lujo', 'exclusivo', 'gourmet']):
            scenario_scores[3] += COMBINATION_BONUS
            
        # Temporal queries without specific month → Boost scenario 2
        temporal_patterns = ['mejor mes', 'cuándo.*viajar', 'cuando.*ir', 'mejor época']
        if any(re.search(pattern, query_lower) for pattern in temporal_patterns):
            scenario_scores[2] += EXTENDED_MATCH_WEIGHT
            
        # Complex combinations detection
        climate_indicators = ['clima', 'temperatura', 'caliente', 'frio', 'templado', 'lluvia', 'sol', 'tiempo']
        place_indicators = ['restaurante', 'museo', 'playa', 'cultura', 'gastronomia', 'comida', 'comer']
        
        has_climate = any(word in query_lower for word in climate_indicators)
        has_place = any(word in query_lower for word in place_indicators)
        
        if has_climate and has_place:
            scenario_scores[5] += COMBINATION_BONUS
        
        # Multiple criteria detection → Use combined scenario
        high_scores = [s for s in scenario_scores.values() if s > EXACT_MATCH_WEIGHT]
        if len(high_scores) >= 2:
            scenario_scores[5] += EXTENDED_MATCH_WEIGHT
        
        # Fallback logic
        if not scenario_scores or max(scenario_scores.values()) == 0:
            # If very general query, suggest clarification (logged for future improvement)
            general_queries = ['viajar españa', 'lugar bonito', 'sitio bueno', 'destino', 'turismo']
            if any(general in query_lower for general in general_queries):
                logger.info(f"General query detected: {query}. Consider asking for clarification.")
            return 3  # Default to places (most flexible)
            
        return max(scenario_scores, key=scenario_scores.get)

    def extract_filters(self, query: str, scenario_id: int) -> Dict:
        """Enhanced filter extraction with smart mapping"""
        query_lower = query.lower()
        filters = {}
        
        # Detectar mes específico
        months_es = {
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
            'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
            'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }
        
        for month_name, month_num in months_es.items():
            if month_name in query_lower:
                filters['month'] = month_num
                break
        
        # Detectar categoría de clima
        for climate_category, climate_keywords in self.climate_mapping.items():
            if any(keyword in query_lower for keyword in climate_keywords):
                filters['climate_category'] = climate_category
                break
        
        # Enhanced demand level detection
        low_tourist_indicators = ['pocos turistas', 'no turistas', 'tranquilo', 'sin gente',
                                 'auténtico', 'local', 'típico', 'tradicional', 'escondido', 'secreto']
        if any(word in query_lower for word in low_tourist_indicators):
            filters['demand_level'] = 'bajo'
            
        # Enhanced place category detection
        enhanced_place_mapping = {
            'gastronomia': ['restaurant', 'food', 'cafe', 'restaurante', 'comida', 'comer', 'cenar', 
                           'tapas', 'bar', 'cafetería', 'gastronomia'],
            'cultura': ['museum', 'tourist_attraction', 'church', 'museo', 'iglesia', 'cultura',
                       'arte', 'historia', 'monumento', 'castillo', 'palacio'],
            'naturaleza': ['park', 'beach', 'playa', 'parque', 'naturaleza', 'montaña', 'bosque', 'río', 'lago'],
            'ocio': ['shopping_mall', 'entertainment', 'compras', 'shopping', 'mercado', 'tiendas',
                    'vida nocturna', 'discoteca', 'pub', 'copas']
        }
        
        for place_category, place_keywords in enhanced_place_mapping.items():
            if any(keyword in query_lower for keyword in place_keywords):
                filters['place_category'] = place_category
                break
        
        # Price level detection (NEW)
        if any(word in query_lower for word in ['barato', 'económico', 'low cost', 'presupuesto']):
            filters['price_level'] = 'low'
            filters['absa_filter'] = 'precio_positivo'
            
        if any(word in query_lower for word in ['caro', 'premium', 'lujo', 'exclusivo', 'gourmet']):
            filters['price_level'] = 'high' 
            filters['min_rating'] = 4.5
            
        # Quality filters for authentic experiences
        if any(word in query_lower for word in ['auténtico', 'local', 'típico', 'tradicional']):
            filters['min_rating'] = 4.0
            filters['tourist_density'] = 'low'
        
        # Precipitation detection
        if 'sin lluvia' in query_lower or 'no lluvia' in query_lower:
            filters['low_precipitation'] = True
            
        # Temporal suggestion flag
        temporal_patterns = ['mejor mes', 'cuándo.*viajar', 'cuando.*ir', 'mejor época']
        if any(re.search(pattern, query_lower) for pattern in temporal_patterns) and 'month' not in filters:
            filters['suggest_temporal'] = True
        
        return filters

    def build_mongodb_query(self, scenario_id: int, filters: Dict) -> Dict:
        """Enhanced MongoDB query building with smart filter application"""
        mongo_query = {}
        
        # Basic filters
        if 'month' in filters:
            mongo_query['month'] = filters['month']
            
        if 'climate_category' in filters:
            mongo_query['weather.climate_category'] = filters['climate_category']
            
        if 'demand_level' in filters:
            mongo_query['forecasting.demand_level'] = filters['demand_level']
        
        # Enhanced filters
        if 'min_rating' in filters:
            mongo_query['places.overall_rating'] = {'$gte': filters['min_rating']}
        
        if 'price_level' in filters:
            # This would need ABSA integration for actual implementation
            # For now, map to occupancy as proxy
            if filters['price_level'] == 'low':
                mongo_query['forecasting.occupancy_percentage'] = {'$lt': 60}
            elif filters['price_level'] == 'high':
                mongo_query['places.overall_rating'] = {'$gte': 4.5}
        
        if 'tourist_density' in filters and filters['tourist_density'] == 'low':
            mongo_query['scores.tourist_density_score'] = {'$gte': 0.6}
        
        # Scenario-specific enhancements
        
        if scenario_id == 1:  # Pocos turistas + authenticity
            # Enhanced for authentic experiences
            base_occupancy = {'$lt': 50}
            if 'min_rating' in filters:
                # Authentic + quality = higher rating threshold + low occupancy
                mongo_query['forecasting.occupancy_percentage'] = {'$lt': 40}
            else:
                mongo_query['forecasting.occupancy_percentage'] = base_occupancy
            
        elif scenario_id == 2:  # Clima específico
            # Enhanced temporal intelligence
            if 'suggest_temporal' in filters:
                # Could add logic for seasonal optimization
                pass
            
        elif scenario_id == 3:  # Tipo de lugares + economic filters
            # Enhanced place filtering with economic considerations
            base_rating = 4.0
            if 'price_level' in filters:
                if filters['price_level'] == 'low':
                    # Good value: decent rating, lower price proxy
                    mongo_query['places.overall_rating'] = {'$gte': 3.5}
                elif filters['price_level'] == 'high':
                    # Premium: high rating required
                    base_rating = 4.5
            
            if 'places.overall_rating' not in mongo_query:
                mongo_query['places.overall_rating'] = {'$gte': base_rating}
            
        elif scenario_id == 4:  # Eventos
            # Enhanced event filtering
            mongo_query['events.events_count'] = {'$gt': 0}
            
        elif scenario_id == 5:  # Clima + lugares combinado
            # Enhanced combined filtering
            if 'low_precipitation' in filters:
                mongo_query['weather.avg_precipitation'] = {'$lt': 30}
            
            # For combined scenarios, be more flexible with ratings
            if 'places.overall_rating' not in mongo_query:
                mongo_query['places.overall_rating'] = {'$gte': 3.5}
        
        return mongo_query

    def get_sort_criteria(self, scenario_id: int, filters: Dict) -> List[Tuple[str, int]]:
        """Definir criterio de ordenamiento por escenario"""
        
        if scenario_id == 1:  # Pocos turistas
            return [
                ('scores.tourist_density_score', -1),  # Mayor score = menos turistas
                ('weather.avg_temperature', -1),       # Clima agradable
                ('events.events_count', -1)            # Más eventos
            ]
            
        elif scenario_id == 2:  # Clima específico
            return [
                ('scores.climate_comfort_score', -1),  # Mejor clima
                ('scores.tourist_density_score', -1),  # Menos turistas
                ('places.overall_rating', -1)          # Mejores lugares
            ]
            
        elif scenario_id == 3:  # Tipo de lugares
            return [
                ('places.overall_rating', -1),         # Mejores lugares
                ('events.events_count', -1),           # Más eventos
                ('scores.climate_comfort_score', -1)   # Buen clima
            ]
            
        elif scenario_id == 4:  # Eventos
            return [
                ('events.events_count', -1),           # Más eventos
                ('places.overall_rating', -1),         # Mejores lugares
                ('scores.climate_comfort_score', -1)   # Buen clima
            ]
            
        elif scenario_id == 5:  # Clima + lugares
            return [
                ('weather.avg_precipitation', 1),      # Menos lluvia
                ('places.overall_rating', -1),         # Mejores lugares
                ('events.events_count', -1)            # Más eventos
            ]
        
        # Default
        return [('scores.overall_score', -1)]

    def format_recommendation(self, doc: Dict, rank: int) -> Dict:
        """Formatear recomendación para respuesta al usuario"""
        try:
            # Extraer top places para mostrar
            top_places_display = []
            for category, places in doc.get('places', {}).get('top_places', {}).items():
                for place in places[:2]:  # Top 2 por categoría
                    top_places_display.append({
                        'name': place.get('name', 'Lugar desconocido'),
                        'rating': place.get('rating', 0),
                        'description': place.get('place_summary', 'Sin descripción')[:100] + '...',
                        'category': category
                    })
            
            # Extraer top eventos
            top_events_display = []
            for event in doc.get('events', {}).get('top_events', [])[:3]:
                top_events_display.append({
                    'name': event.get('name', 'Evento desconocido'),
                    'description': event.get('description', 'Sin descripción')[:100] + '...'
                })
            
            return {
                'rank': rank,
                'province': doc['province'].title(),
                'month': doc['month'],
                'month_name': doc['month_name'].title(),
                
                # Información de demanda
                'occupancy_percentage': doc.get('forecasting', {}).get('occupancy_percentage', 0),
                'demand_level': doc.get('forecasting', {}).get('demand_level', 'medio'),
                
                # Información climática
                'avg_temperature': doc.get('weather', {}).get('avg_temperature', 20),
                'min_temperature': doc.get('weather', {}).get('min_temperature', 15),
                'max_temperature': doc.get('weather', {}).get('max_temperature', 25),
                'avg_precipitation': doc.get('weather', {}).get('avg_precipitation', 50),
                'climate_category': doc.get('weather', {}).get('climate_category', 'templado'),
                
                # Lugares destacados
                'top_places': top_places_display,
                'overall_rating': doc.get('places', {}).get('overall_rating', 4.0),
                
                # Eventos destacados
                'top_events': top_events_display,
                'events_count': doc.get('events', {}).get('events_count', 0),
                
                # Scores
                'tourist_density_score': doc.get('scores', {}).get('tourist_density_score', 0.5),
                'climate_comfort_score': doc.get('scores', {}).get('climate_comfort_score', 0.5),
                'overall_score': doc.get('scores', {}).get('overall_score', 0.5)
            }
            
        except Exception as e:
            logger.warning(f"Error formatting recommendation: {e}")
            return {
                'rank': rank,
                'province': doc.get('province', 'Desconocido'),
                'month': doc.get('month', 1),
                'error': 'Error procesando recomendación'
            }

    def execute_scenario_query(self, query: str, limit: int = 3) -> ScenarioResult:
        """Ejecutar query completa para un escenario"""
        start_time = time.time()
        
        try:
            # Conectar si es necesario
            if not self.client:
                self.connect_mongodb()
            
            # 1. Detectar escenario
            scenario_id = self.detect_scenario(query)
            scenario_name = self.scenarios[scenario_id]['name']
            
            logger.info(f"🎯 Scenario detectado: {scenario_id} - {scenario_name}")
            
            # 2. Extraer filtros
            filters = self.extract_filters(query, scenario_id)
            logger.info(f"🔍 Filtros: {filters}")
            
            # 3. Construir query MongoDB
            mongo_query = self.build_mongodb_query(scenario_id, filters)
            sort_criteria = self.get_sort_criteria(scenario_id, filters)
            
            logger.info(f"📋 MongoDB Query: {mongo_query}")
            logger.info(f"📊 Sort: {sort_criteria}")
            
            # 4. Ejecutar query
            cursor = self.db.master_recommendations.find(mongo_query).sort(sort_criteria).limit(limit)
            results = list(cursor)
            
            # 5. Contar total matches (sin limit)
            total_matches = self.db.master_recommendations.count_documents(mongo_query)
            
            # 6. Formatear recomendaciones
            recommendations = []
            for i, doc in enumerate(results, 1):
                formatted_rec = self.format_recommendation(doc, i)
                recommendations.append(formatted_rec)
            
            processing_time = (time.time() - start_time) * 1000  # en milisegundos
            
            logger.info(f"✅ Query ejecutada - {len(recommendations)} resultados en {processing_time:.1f}ms")
            
            return ScenarioResult(
                scenario_id=scenario_id,
                scenario_name=scenario_name,
                query=query,
                recommendations=recommendations,
                processing_time=processing_time,
                total_matches=total_matches
            )
            
        except Exception as e:
            processing_time = (time.time() - start_time) * 1000
            logger.error(f"❌ Error executing scenario query: {e}")
            
            return ScenarioResult(
                scenario_id=1,
                scenario_name="Error",
                query=query,
                recommendations=[],
                processing_time=processing_time,
                total_matches=0
            )

    def generate_response_text(self, result: ScenarioResult) -> str:
        """Generar respuesta formateada para el usuario (estilo del PDF)"""
        if not result.recommendations:
            return f"Lo siento, no encontré recomendaciones para: '{result.query}'"
        
        response_parts = []
        
        # Header
        response_parts.append(f"Aquí tienes el TOP {len(result.recommendations)} de las mejores provincias para tu búsqueda:")
        response_parts.append("")
        
        # Cada recomendación
        for rec in result.recommendations:
            # Título provincia
            response_parts.append(f"{rec['rank']}. **{rec['province']}**: Durante el mes de **{rec['month_name']}**")
            
            # Información clave según escenario
            if result.scenario_id == 1:  # Pocos turistas
                response_parts.append(f"   - Ocupación: {rec['occupancy_percentage']}% ({rec['demand_level']} demanda)")
                
            if result.scenario_id in [1, 2, 5]:  # Incluye clima
                response_parts.append(f"   - Clima: {rec['avg_temperature']}°C promedio ({rec['min_temperature']}° - {rec['max_temperature']}°)")
                if rec['avg_precipitation'] < 30:
                    response_parts.append(f"   - Poca lluvia: {rec['avg_precipitation']}mm promedio")
            
            # Lugares destacados
            if rec['top_places']:
                response_parts.append(f"   - Lugares recomendados:")
                for place in rec['top_places'][:3]:
                    response_parts.append(f"     • {place['name']} (⭐{place['rating']})")
            
            # Eventos destacados
            if rec['top_events']:
                response_parts.append(f"   - Eventos disponibles:")
                for event in rec['top_events'][:2]:
                    response_parts.append(f"     • {event['name']}")
            
            response_parts.append("")
        
        # Footer con stats
        if result.total_matches > len(result.recommendations):
            response_parts.append(f"*Encontradas {result.total_matches} opciones adicionales. ¿Te gustaría ver más?*")
        
        return "\n".join(response_parts)

    def close_connection(self):
        """Cerrar conexión MongoDB"""
        if self.client:
            self.client.close()


# Función de testing rápido
def test_query_engine():
    """Test rápido del Query Engine"""
    try:
        logger.info("🧪 INICIANDO TEST QUERY ENGINE")
        
        engine = TUIScenarioQueryEngine()
        
        # Test queries de los 6 escenarios
        test_queries = [
            "Quiero viajar a España a un lugar con pocos turistas",
            "Quiero viajar a un lugar caliente",
            "Quiero viajar a un lugar con buena oferta gastronómica", 
            "Quiero viajar a un sitio donde haya fiestas patronales",
            "Quiero un destino con buena vida nocturna y sin lluvia"
        ]
        
        for i, query in enumerate(test_queries, 1):
            logger.info(f"\n--- TEST {i}: {query} ---")
            
            result = engine.execute_scenario_query(query, limit=2)
            
            logger.info(f"Scenario: {result.scenario_id} - {result.scenario_name}")
            logger.info(f"Time: {result.processing_time:.1f}ms")
            logger.info(f"Results: {len(result.recommendations)}")
            
            response_text = engine.generate_response_text(result)
            logger.info(f"Response:\n{response_text[:300]}...")
        
        engine.close_connection()
        logger.info("✅ TEST QUERY ENGINE COMPLETADO")
        
    except Exception as e:
        logger.error(f"❌ Error en test: {e}")


if __name__ == "__main__":
    test_query_engine()