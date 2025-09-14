"""
TUI Agent V5 Simplified Orchestrator
Simple and powerful architecture with Groq intelligence
Refactored from complex system to clean, maintainable solution
"""
import logging
import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncio

# Core components - keep only what works
from src.database.mongodb_manager import MongoDBManager
from src.forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
from src.external_data_v5.weather_manager import WeatherManager
from src.external_data_v5.events_manager import EventsManager
from src.i18n.llm_multilingual import LLMMultilingualSystem

logger = logging.getLogger(__name__)

class SimplifiedTUIOrchestrator:
    """
    Simplified TUI Orchestrator - Clean architecture with Groq intelligence
    
    Core principle: Scenarios for prioritization + Smart Groq processing = Powerful system
    - NO complex filtering or scoring
    - NO rigid templates
    - YES intelligent data prioritization
    - YES smart Groq prompting
    """
    
    # Scenario weights - Simple and clear prioritization
    SCENARIO_WEIGHTS = {
        1: {  # "Sin multitudes / Auténticos"
            'occupancy': 0.7,
            'places': 0.2, 
            'climate': 0.05,
            'events': 0.05,
            'priorities': 'baja ocupación turística, lugares auténticos'
        },
        2: {  # "Clima específico" 
            'climate': 0.8,
            'places': 0.1,
            'occupancy': 0.05,
            'events': 0.05,
            'priorities': 'condiciones climáticas ideales'
        },
        3: {  # "Tipos de lugares"
            'places': 0.8,
            'climate': 0.1,
            'occupancy': 0.05,
            'events': 0.05,
            'priorities': 'lugares específicos por categoría'
        },
        4: {  # "Eventos culturales"
            'events': 0.8,
            'places': 0.1,
            'climate': 0.05,
            'occupancy': 0.05,
            'priorities': 'eventos y festivales culturales'
        },
        5: {  # "Combinado"
            'climate': 0.25,
            'places': 0.25,
            'occupancy': 0.25,
            'events': 0.25,
            'priorities': 'análisis integral multi-criterio'
        }
    }
    
    def __init__(self):
        """Initialize simplified orchestrator"""
        self.db_manager = None
        self.forecasting_engine = None
        self.weather_manager = None
        self.events_manager = None
        self.llm_multilingual = None
        
        # Groq API configuration
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.groq_api_url = "https://api.groq.com/openai/v1/chat/completions"
        
        logger.info("🚀 SimplifiedTUIOrchestrator initialized")
    
    async def initialize(self):
        """Initialize core components - only what we need"""
        logger.info("🚀 Initializing Simplified TUI Orchestrator...")
        
        try:
            # MongoDB connection
            self.db_manager = MongoDBManager()
            # MongoDBManager connects automatically in constructor
            logger.info("✅ MongoDB Manager initialized")
            
            # Forecasting engine (Prophet models)
            self.forecasting_engine = TUIAgentForecastingEngine()
            logger.info("✅ Forecasting Engine initialized")
            
            # Weather manager
            self.weather_manager = WeatherManager()
            logger.info("✅ Weather Manager initialized")
            
            # Events manager
            self.events_manager = EventsManager()
            logger.info("✅ Events Manager initialized")
            
            # Multilingual system
            self.llm_multilingual = LLMMultilingualSystem()
            logger.info("✅ LLM Multilingual System initialized")
            
            logger.info("🎯 SimplifiedTUIOrchestrator ready - all components active")
            return True
            
        except Exception as e:
            logger.error(f"❌ Initialization failed: {e}")
            return False
    
    async def process_query(self, user_message: str) -> str:
        """
        Main processing pipeline - Simple and direct
        
        1. Basic detection (language, entities, scenario)
        2. Prioritized data collection (NO excessive filtering)
        3. Smart Groq response generation
        """
        try:
            logger.info(f"🔍 Processing query: {user_message[:100]}...")
            
            # 1. Basic detection - reuse existing LLM system
            entities = self.llm_multilingual.detect_language_and_extract_entities(user_message)
            scenario = self._detect_scenario_simple(user_message, entities)
            
            logger.info(f"🎯 Detected scenario: {scenario['name']} | Language: {entities['language']}")
            
            # 2. Resolve provinces (include ALL if Spain mentioned)
            provinces = self._resolve_provinces(entities['locations'])
            
            # 3. Prioritized data collection - NO excessive filtering
            raw_data = await self._collect_prioritized_data(
                provinces=provinces,
                scenario_weights=self.SCENARIO_WEIGHTS[scenario['id']],
                target_month=entities['month'],
                language=entities['language']
            )
            
            logger.info(f"📊 Collected data for {len(provinces)} provinces with {scenario['name']} priorities")
            
            # 4. Smart Groq response generation
            response = await self._generate_smart_response(
                user_query=user_message,
                scenario=scenario,
                data=raw_data,
                language=entities['language']
            )
            
            logger.info("✅ Query processed successfully")
            return response
            
        except Exception as e:
            logger.error(f"❌ Query processing failed: {e}")
            return self._generate_error_response(str(e), entities.get('language', 'es') if 'entities' in locals() else 'es')
    
    def _detect_scenario_simple(self, user_message: str, entities: Dict) -> Dict:
        """Simple scenario detection - just for prioritization weights"""
        message_lower = user_message.lower()
        
        # Scenario detection logic
        if any(keyword in message_lower for keyword in ['sin multitud', 'auténtico', 'local', 'evitar turista']):
            return {'id': 1, 'name': 'Sin multitudes / Auténticos', 'weights': self.SCENARIO_WEIGHTS[1]}
        
        elif any(keyword in message_lower for keyword in ['clima', 'temperatura', 'tiempo', 'calor', 'frío']):
            return {'id': 2, 'name': 'Clima específico', 'weights': self.SCENARIO_WEIGHTS[2]}
        
        elif any(keyword in message_lower for keyword in ['playa', 'montaña', 'museo', 'iglesia', 'parque']):
            return {'id': 3, 'name': 'Tipos de lugares', 'weights': self.SCENARIO_WEIGHTS[3]}
        
        elif any(keyword in message_lower for keyword in ['festival', 'evento', 'fiesta', 'celebraci']):
            return {'id': 4, 'name': 'Eventos culturales', 'weights': self.SCENARIO_WEIGHTS[4]}
        
        else:
            return {'id': 5, 'name': 'Análisis combinado', 'weights': self.SCENARIO_WEIGHTS[5]}
    
    def _resolve_provinces(self, locations: List[str]) -> List[str]:
        """
        Resolve provinces - Include ALL Spanish provinces if Spain mentioned
        NO excessive filtering - let Groq decide relevance
        """
        if not locations:
            # Default: Top 10 most popular provinces for performance
            return ['Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Bilbao', 
                   'Zaragoza', 'Málaga', 'Murcia', 'Palma', 'Granada']
        
        # Check if Spain is mentioned -> return more provinces
        spain_keywords = ['españa', 'spain', 'spanish', 'español', 'espagne']
        if any(keyword.lower() in ' '.join(locations).lower() for keyword in spain_keywords):
            # Return expanded list of Spanish provinces
            return ['Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Bilbao', 'Zaragoza', 
                   'Málaga', 'Murcia', 'Palma', 'Granada', 'Córdoba', 'Alicante', 
                   'Valladolid', 'Gijón', 'Hospitalet', 'Vitoria', 'Coruña', 'Elche',
                   'Oviedo', 'Badalona', 'Cartagena', 'Terrassa', 'Jerez', 'Sabadell']
        
        # Otherwise, try to match locations to Spanish provinces
        matched_provinces = []
        for location in locations:
            # Simple matching - can be improved later if needed
            if location.strip():
                matched_provinces.append(location.strip().title())
        
        return matched_provinces if matched_provinces else ['Madrid', 'Barcelona', 'Valencia']
    
    async def _collect_prioritized_data(self, provinces: List[str], scenario_weights: Dict, 
                                       target_month: Optional[int], language: str) -> Dict:
        """
        Collect data based on scenario priorities
        NO excessive filtering - Groq will decide what's relevant
        """
        collected_data = {
            'user_scenario': scenario_weights,
            'target_month': target_month,
            'month_name': self._get_month_name(target_month, language),
            'provinces_analyzed': len(provinces),
            'data_by_province': []
        }
        
        # Limit provinces for Groq API token constraints
        for province in provinces[:6]:  # Reduced from 12 to 6 for Groq limits
            province_data = {'province': province}
            
            try:
                # PLACES - Only basic quality filter, NO complex scoring
                if scenario_weights['places'] >= 0.2:
                    places = self.db_manager.get_places_by_province(province, limit=25)
                    if places:
                        # Simple quality filter only - handle both string and numeric ratings
                        quality_places = []
                        for p in places:
                            rating = p.get('rating', 0)
                            try:
                                if float(rating) >= 3.0:
                                    quality_places.append(p)
                            except (ValueError, TypeError):
                                # Include places without valid ratings
                                if rating == 0:
                                    quality_places.append(p)
                        province_data['places'] = {
                            'total_available': len(places),
                            'quality_places': quality_places[:8],  # Reduced from 12 to 8 for token limits
                            'average_rating': self._safe_average_rating(quality_places),
                            'source': 'MongoDB places collection'
                        }
                
                # WEATHER - Always include basic data
                weather = self.weather_manager.get_weather_forecast(province)
                if weather:
                    province_data['weather'] = {
                        'temperature': weather.get('avg_temp'),
                        'climate_type': weather.get('climate_type', 'templado'),
                        'description': weather.get('description', ''),
                        'source': 'MongoDB weather collection'
                    }
                
                # OCCUPANCY - Prophet forecast if relevant
                if scenario_weights['occupancy'] >= 0.2:
                    forecast = self.forecasting_engine.predict_demand(province, target_month=target_month)
                    if forecast and forecast.get('status') == 'success':
                        summary = forecast['summary']
                        province_data['occupancy'] = {
                            'forecast_percentage': summary.get('avg_occupancy'),
                            'trend': summary.get('trend', 'unknown'),
                            'confidence': summary.get('confidence', 'medium'),
                            'source': 'Prophet ML model'
                        }
                
                # EVENTS - Filtered by target month
                if scenario_weights['events'] >= 0.1 and target_month:
                    events = self.events_manager.get_events_by_province(province)
                    if events:
                        # Filter events by target month
                        monthly_events = []
                        for event in events:
                            event_months = event.get('dates', {}).get('months', [])
                            if target_month in event_months:
                                monthly_events.append({
                                    'name': event.get('name'),
                                    'cultural_score': event.get('cultural_score', 0),
                                    'description': event.get('description', ''),
                                    'month_confirmed': target_month
                                })
                        
                        province_data['events'] = {
                            'events_this_month': monthly_events,
                            'total_events_year': len(events),
                            'cultural_events_count': len(monthly_events),
                            'source': 'MongoDB events collection'
                        }
                
            except Exception as e:
                logger.warning(f"⚠️  Data collection error for {province}: {e}")
                province_data['error'] = f"Partial data available: {str(e)}"
            
            collected_data['data_by_province'].append(province_data)
        
        return collected_data
    
    def _get_month_name(self, month_num: Optional[int], language: str) -> str:
        """Get month name in specified language"""
        if not month_num:
            return "mes no especificado"
        
        month_names = {
            'es': ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
                   'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
            'en': ['January', 'February', 'March', 'April', 'May', 'June',
                   'July', 'August', 'September', 'October', 'November', 'December'],
            'fr': ['janvier', 'février', 'mars', 'avril', 'mai', 'juin',
                   'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
        }
        
        try:
            return month_names.get(language, month_names['es'])[month_num - 1]
        except (IndexError, TypeError):
            return "mes no especificado"
    
    async def _generate_smart_response(self, user_query: str, scenario: Dict, 
                                     data: Dict, language: str) -> str:
        """
        Generate smart response using Groq with intelligent prompting
        ONE prompt that provides full context and lets Groq handle complexity
        """
        language_names = {
            'es': 'español',
            'en': 'English', 
            'fr': 'français',
            'de': 'Deutsch',
            'it': 'italiano'
        }
        
        # Smart prompt with full context
        smart_prompt = f"""**Tu rol:** Eres un experto consultor de turismo para España con acceso a datos reales y actualizados.

**Query del usuario:** "{user_query}"

**Contexto del escenario detectado:**
- Tipo: {scenario['name']} 
- Prioridades: {scenario['weights']['priorities']}
- El usuario valora especialmente: {', '.join([k for k, v in scenario['weights'].items() if isinstance(v, (int, float)) and v >= 0.3 and k != 'priorities'])}

**Datos reales disponibles (resumen optimizado):**
{self._create_compact_data_summary(data)}

**INSTRUCCIONES CRÍTICAS:**
1. **Idioma:** Responde exclusivamente en {language_names.get(language, 'español')}
2. **Datos únicamente:** Usa SOLO los datos proporcionados, NO inventes información
3. **Priorización inteligente:** Considera las prioridades del escenario en tu análisis
4. **Coherencia lógica:** 
   - Si busca "sin multitudes" → recomienda provincias con BAJA ocupación
   - Si busca "clima" → enfatiza datos de temperatura y clima
   - Si busca "eventos de {data.get('month_name', 'mes específico')}" → solo menciona eventos confirmados para ese mes
5. **Formato Telegram:** 
   - Usa emojis apropiados (🌟 🌤️ 👥 🏛️ 🎪)
   - Máximo 500 palabras
   - Estructura clara con títulos breves
6. **Especificidad:** Usa nombres reales, temperaturas exactas, porcentajes reales de los datos
7. **CRÍTICO - Respuestas completas:** 
   - NO hagas preguntas al usuario (como "¿Necesitas más información?" o "¿Quieres saber más?")
   - NO invites a continuar la conversación
   - Proporciona información COMPLETA y AUTOCONTENIDA
   - Termina con recomendaciones finales, no con preguntas

**Genera una respuesta natural, útil, completa y basada en evidencia:**"""

        try:
            response = await self._call_groq_api(smart_prompt)
            return self._clean_response_for_telegram(response)
            
        except Exception as e:
            logger.error(f"❌ Groq generation failed: {e}")
            return self._generate_fallback_response(user_query, data, language)
    
    async def _call_groq_api(self, prompt: str) -> str:
        """Call Groq API for response generation"""
        if not self.groq_api_key:
            raise Exception("GROQ_API_KEY not configured")
        
        import aiohttp
        
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 1024
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.groq_api_url, headers=headers, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['choices'][0]['message']['content']
                else:
                    raise Exception(f"Groq API error: {response.status} - {await response.text()}")
    
    def _clean_response_for_telegram(self, response: str) -> str:
        """Clean response for Telegram formatting"""
        # Remove HTML tags if any
        import re
        cleaned = re.sub(r'<[^>]+>', '', response)
        
        # Ensure proper line breaks
        cleaned = cleaned.replace('\n\n\n', '\n\n')
        
        # Trim excessive whitespace
        cleaned = '\n'.join(line.strip() for line in cleaned.split('\n'))
        
        return cleaned
    
    def _create_compact_data_summary(self, data: Dict) -> str:
        """Create a compact, token-efficient summary of data for Groq"""
        summary = []
        
        # Basic info
        month_info = f"Mes objetivo: {data.get('month_name', 'N/A')}"
        provinces_count = f"Provincias analizadas: {data.get('provinces_analyzed', 0)}"
        summary.append(f"{month_info} | {provinces_count}")
        
        # Compact province data
        for i, prov_data in enumerate(data.get('data_by_province', [])[:6]):  # Max 6 provinces
            province = prov_data.get('province', f'Provincia_{i+1}')
            compact_info = [f"📍 {province}:"]
            
            # Places (compact)
            places = prov_data.get('places', {})
            if places:
                count = places.get('total_available', 0)
                avg_rating = places.get('average_rating', 0)
                quality_places = places.get('quality_places', [])[:3]  # Max 3 places
                places_names = [p.get('name', 'Sin nombre')[:30] for p in quality_places]
                compact_info.append(f"Lugares({count}): {', '.join(places_names)} | Rating: {avg_rating:.1f}")
            
            # Weather (compact)
            weather = prov_data.get('weather', {})
            if weather:
                temp = weather.get('temperature', 0)
                climate = weather.get('climate_type', 'N/A')
                compact_info.append(f"Clima: {temp}°C, {climate}")
            
            # Forecasting (compact)
            forecast = prov_data.get('forecasting', {})
            if forecast:
                occupancy = forecast.get('occupancy_percentage', 0)
                trend = forecast.get('trend', 'estable')
                compact_info.append(f"Ocupación: {occupancy:.1f}%, {trend}")
            
            # Events (compact)  
            events = prov_data.get('events', {})
            if events:
                event_count = events.get('cultural_events_count', 0)
                if event_count > 0:
                    events_list = events.get('events_this_month', [])[:2]  # Max 2 events
                    event_names = [e.get('name', 'Evento')[:25] for e in events_list]
                    compact_info.append(f"Eventos({event_count}): {', '.join(event_names)}")
            
            summary.append(' | '.join(compact_info))
        
        return '\n'.join(summary).strip()
    
    def _generate_fallback_response(self, user_query: str, data: Dict, language: str) -> str:
        """Generate fallback response if Groq fails"""
        fallback_messages = {
            'es': f"🤖 Sistema en mantenimiento. Encontré datos para {data.get('provinces_analyzed', 0)} provincias, pero no puedo procesarlos ahora.",
            'en': f"🤖 System maintenance. Found data for {data.get('provinces_analyzed', 0)} provinces, but cannot process them now.",
            'fr': f"🤖 Maintenance système. Données trouvées pour {data.get('provinces_analyzed', 0)} provinces, mais traitement impossible.",
        }
        
        return fallback_messages.get(language, fallback_messages['es'])
    
    def _safe_average_rating(self, places: List[Dict]) -> float:
        """Calculate average rating safely handling different data types"""
        if not places:
            return 0.0
        
        valid_ratings = []
        for place in places:
            rating = place.get('rating', 0)
            if rating:
                try:
                    valid_ratings.append(float(rating))
                except (ValueError, TypeError):
                    continue
        
        return sum(valid_ratings) / len(valid_ratings) if valid_ratings else 0.0
    
    def _generate_error_response(self, error: str, language: str) -> str:
        """Generate error response in user's language"""
        error_messages = {
            'es': f"❌ Error procesando consulta: {error}",
            'en': f"❌ Error processing query: {error}",
            'fr': f"❌ Erreur lors du traitement: {error}",
        }
        
        return error_messages.get(language, error_messages['es'])
    
    async def shutdown(self):
        """Shutdown orchestrator gracefully"""
        logger.info("🔄 Shutting down SimplifiedTUIOrchestrator...")
        # SimplifiedOrchestrator doesn't need complex shutdown
        # Components will be garbage collected
        logger.info("✅ SimplifiedTUIOrchestrator shutdown complete")