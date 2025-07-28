"""
Servicios del bot de Telegram - Conexin con APIs de ML
VERSIN 2.0: Soporte completo de todas las provincias espaolas + deteccin destinos NO espaoles
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional
import httpx
from datetime import datetime, timedelta

from config.settings import settings

logger = logging.getLogger(__name__)

class BotServices:
    """Servicios para conectar el bot con las APIs de ML - VERSIN 2.0"""
    
    def __init__(self):
        self.forecasting_api_url = f"http://localhost:8001"  # API de Forecasting
        self.sentiment_api_url = f"http://localhost:8002"    # API de Sentiment
        self.recommender_api_url = f"http://localhost:8003"  # API de Recommender
        self.client = None
        self.version = "2.0.0-bugfix"
        
    async def initialize(self):
        """Inicializa los servicios del bot"""
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info(f"Servicios del bot inicializados - Versin {self.version}")
    
    async def close(self):
        """Cierra las conexiones"""
        if self.client:
            await self.client.aclose()
    
    async def get_travel_recommendations(self, query_text: str) -> Optional[List[Dict]]:
        """
        Obtiene recomendaciones de viaje basadas en la consulta del usuario
        VERSIN 2.0: Manejo mejorado de destinos espaoles y NO espaoles
        
        Args:
            query_text: Texto de la consulta del usuario
            
        Returns:
            Lista de recomendaciones o None si hay error
        """
        try:
            # Analizar sentimiento de la consulta para personalizacin
            sentiment_analysis = await self._analyze_query_sentiment(query_text)
            
            await asyncio.sleep(1)  # Simular procesamiento
            
            # Intentar obtener recomendaciones de la API real
            api_recommendations = await self._get_api_recommendations(query_text, sentiment_analysis)
            
            if api_recommendations:
                recommendations = api_recommendations
            else:
                # Fallback a simulaciones MEJORADAS v2.0
                recommendations = self._simulate_recommendations_v2(query_text, sentiment_analysis)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error obteniendo recomendaciones: {e}")
            return None
    
    async def _analyze_query_sentiment(self, query_text: str) -> Optional[Dict]:
        """Analiza el sentimiento de la consulta del usuario"""
        try:
            if not self.client:
                return None
            
            response = await self.client.post(
                f"{self.sentiment_api_url}/analyze",
                json={"text": query_text}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"API sentiment no disponible: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error analizando sentimiento de consulta: {e}")
            return None
    
    async def _get_api_recommendations(self, query_text: str, sentiment_analysis: Optional[Dict] = None) -> Optional[List[Dict]]:
        """Obtiene recomendaciones de la API del motor de recomendaciones"""
        try:
            if not self.client:
                return None
            
            # Parsear query para extraer preferencias - VERSIN 2.0 MEJORADA
            preferences = self._parse_query_to_preferences_v2(query_text)
            
            # Manejar destinos NO espaoles
            if preferences.get('requires_international_notice'):
                return self._handle_non_spanish_destinations(preferences)
            
            # Aadir informacin de sentiment si est disponible
            if sentiment_analysis and sentiment_analysis.get('sentiment') == 'NEGATIVE':
                preferences['categories'] = preferences.get('categories', []) + ['naturaleza', 'spa', 'relajante']
            
            request_data = {
                "preferences": preferences,
                "n_recommendations": 3,
                "recommendation_type": "hybrid"
            }
            
            response = await self.client.post(
                f"{self.recommender_api_url}/recommend",
                json=request_data
            )
            
            if response.status_code == 200:
                api_response = response.json()
                
                # Convertir al formato esperado por el bot
                recommendations = []
                for rec_item in api_response.get('recommendations', []):
                    recommendations.append({
                        'type': 'experience',
                        'name': rec_item['name'],
                        'description': rec_item['explanation'],
                        'price_range': f"{rec_item['price']:.0f}",
                        'rating': rec_item['rating'],
                        'reason': f"Destino: {rec_item['destination']}"
                    })
                
                return recommendations
            else:
                logger.warning(f"API recomendaciones no disponible: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error obteniendo recomendaciones de API: {e}")
            return None
    
    def _parse_query_to_preferences_v2(self, query_text: str) -> Dict:
        """
        VERSIN 2.0: Parsea consulta con TODAS las provincias espaolas + deteccin NO espaoles
        """
        query_lower = query_text.lower()
        preferences = {}
        
        # Detectar categoras (sin cambios)
        category_keywords = {
            'cultura': ['cultura', 'museo', 'arte', 'historia', 'monumento'],
            'naturaleza': ['naturaleza', 'parque', 'senderismo', 'montaa', 'bosque'],
            'aventura': ['aventura', 'deporte', 'escalada', 'surf', 'parapente'],
            'playa': ['playa', 'costa', 'mar', 'sol', 'arena'],
            'gastronomia': ['comida', 'restaurante', 'gastronomia', 'cocina', 'tapas']
        }
        
        detected_categories = []
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                detected_categories.append(category)
        
        if detected_categories:
            preferences['categories'] = detected_categories
        
        # VERSIN 2.0: TODAS LAS PROVINCIAS ESPAOLAS (50+)
        destination_keywords = {
            # ANDALUCA (8 provincias)
            'almeria': ['almera', 'almeria'], 'cadiz': ['cdiz', 'cadiz'], 'cordoba': ['crdoba', 'cordoba'],
            'granada': ['granada'], 'huelva': ['huelva'], 'jaen': ['jan', 'jaen'], 
            'malaga': ['mlaga', 'malaga'], 'sevilla': ['sevilla'],
            
            # ARAGN (3 provincias)
            'huesca': ['huesca'], 'teruel': ['teruel'], 'zaragoza': ['zaragoza'],
            
            # ASTURIAS (1 provincia)
            'asturias': ['asturias', 'principado de asturias', 'oviedo', 'gijn', 'gijon'],
            
            # ISLAS BALEARES
            'baleares': ['baleares', 'islas baleares', 'illes balears'],
            'mallorca': ['mallorca', 'palma de mallorca', 'palma'],
            'ibiza': ['ibiza', 'eivissa'], 'menorca': ['menorca'], 'formentera': ['formentera'],
            
            # CANARIAS
            'canarias': ['canarias', 'islas canarias'],
            'las_palmas': ['las palmas', 'gran canaria'], 'santa_cruz_tenerife': ['santa cruz de tenerife'],
            'tenerife': ['tenerife'], 'gran_canaria': ['gran canaria'], 'lanzarote': ['lanzarote'],
            'fuerteventura': ['fuerteventura'], 'la_palma': ['la palma'], 
            'la_gomera': ['la gomera'], 'el_hierro': ['el hierro'],
            
            # CANTABRIA (1 provincia)
            'cantabria': ['cantabria', 'santander'],
            
            # CASTILLA-LA MANCHA (5 provincias)
            'albacete': ['albacete'], 'ciudad_real': ['ciudad real'], 'cuenca': ['cuenca'],
            'guadalajara': ['guadalajara'], 'toledo': ['toledo'],
            
            # CASTILLA Y LEN (9 provincias)
            'avila': ['vila', 'avila'], 'burgos': ['burgos'], 'leon': ['len', 'leon'],
            'palencia': ['palencia'], 'salamanca': ['salamanca'], 'segovia': ['segovia'],
            'soria': ['soria'], 'valladolid': ['valladolid'], 'zamora': ['zamora'],
            
            # CATALUA (4 provincias)
            'barcelona': ['barcelona'], 'girona': ['girona', 'gerona'],
            'lleida': ['lleida', 'lrida'], 'tarragona': ['tarragona'],
            
            # EXTREMADURA (2 provincias)
            'badajoz': ['badajoz'], 'caceres': ['cceres', 'caceres'],
            
            # GALICIA (4 provincias)
            'a_coruna': ['a corua', 'la corua', 'corua'], 'lugo': ['lugo'],
            'ourense': ['ourense', 'orense'], 
            'pontevedra': ['pontevedra', 'vigo', 'santiago', 'santiago de compostela'],
            
            # LA RIOJA (1 provincia)
            'la_rioja': ['la rioja', 'rioja', 'logroo'],
            
            # MADRID (1 provincia)
            'madrid': ['madrid'],
            
            # MURCIA (1 provincia)
            'murcia': ['murcia', 'cartagena'],
            
            # NAVARRA (1 provincia)
            'navarra': ['navarra', 'pamplona'],
            
            # PAS VASCO (3 provincias)
            'alava': ['lava', 'alava', 'vitoria', 'vitoria-gasteiz'],
            'gipuzkoa': ['gipuzkoa', 'guipzcoa', 'san sebastin', 'donostia'],
            'bizkaia': ['bizkaia', 'vizcaya', 'bilbao'],
            
            # COMUNIDAD VALENCIANA (3 provincias)
            'alicante': ['alicante'], 'castellon': ['castelln', 'castellon'], 'valencia': ['valencia'],
            
            # CIUDADES AUTNOMAS (2)
            'ceuta': ['ceuta'], 'melilla': ['melilla']
        }
        
        # DESTINOS NO ESPAOLES - Para deteccin
        non_spanish_destinations = {
            'francia': ['francia', 'paris', 'lyon', 'marsella', 'niza', 'toulouse'],
            'italia': ['italia', 'roma', 'milan', 'venecia', 'florencia', 'napoles'],
            'portugal': ['portugal', 'lisboa', 'porto', 'oporto'],
            'alemania': ['alemania', 'berlin', 'munich', 'hamburgo', 'colonia'],
            'reino_unido': ['reino unido', 'londres', 'inglaterra', 'escocia', 'manchester'],
            'grecia': ['grecia', 'atenas', 'santorini', 'mykonos'],
            'holanda': ['holanda', 'pases bajos', 'amsterdam', 'rotterdam'],
            'suiza': ['suiza', 'zurich', 'ginebra', 'berna'],
            'austria': ['austria', 'viena', 'salzburgo'],
            'belgica': ['blgica', 'belgica', 'bruselas', 'brujas'],
            'mexico': ['mxico', 'mexico', 'cancn', 'ciudad de mxico', 'playa del carmen'],
            'estados_unidos': ['estados unidos', 'nueva york', 'california', 'florida', 'las vegas'],
            'canada': ['canad', 'canada', 'toronto', 'vancouver', 'montreal'],
            'argentina': ['argentina', 'buenos aires', 'bariloche'],
            'colombia': ['colombia', 'bogot', 'medelln', 'cartagena'],
            'peru': ['per', 'peru', 'lima', 'cusco', 'machu picchu'],
            'chile': ['chile', 'santiago', 'valparaso'],
            'brasil': ['brasil', 'rio de janeiro', 'sao paulo', 'salvador'],
            'japon': ['japn', 'japon', 'tokio', 'kioto', 'osaka'],
            'china': ['china', 'pekin', 'shanghai', 'hong kong'],
            'tailandia': ['tailandia', 'bangkok', 'phuket', 'chiang mai'],
            'india': ['india', 'nueva delhi', 'mumbai', 'goa'],
            'singapur': ['singapur'],
            'australia': ['australia', 'sydney', 'melbourne'],
            'nueva_zelanda': ['nueva zelanda', 'auckland', 'wellington'],
            'sudafrica': ['sudfrica', 'sudafrica', 'ciudad del cabo', 'johannesburgo'],
            'marruecos': ['marruecos', 'marrakech', 'casablanca', 'fez'],
            'egipto': ['egipto', 'el cairo', 'luxor'],
            'turquia': ['turqua', 'turquia', 'estambul', 'ankara'],
            'dubai': ['dubai', 'emiratos rabes', 'abu dhabi'],
            'israel': ['israel', 'jerusaln', 'tel aviv']
        }
        
        detected_destinations = []
        detected_non_spanish = []
        
        # Detectar destinos espaoles
        for destination, keywords in destination_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                detected_destinations.append(destination)
        
        # Detectar destinos NO espaoles
        for country, keywords in non_spanish_destinations.items():
            if any(keyword in query_lower for keyword in keywords):
                detected_non_spanish.append(country)
        
        # Manejar destinos espaoles
        if detected_destinations:
            preferences['destinations'] = detected_destinations
        
        # NUEVA FUNCIONALIDAD v2.0: Manejar destinos NO espaoles
        if detected_non_spanish:
            preferences['non_spanish_destinations'] = detected_non_spanish
            preferences['requires_international_notice'] = True
        
        # Detectar presupuesto
        if any(word in query_lower for word in ['barato', 'economico', 'budget']):
            preferences['max_price'] = 50.0
        elif any(word in query_lower for word in ['caro', 'lujo', 'premium']):
            preferences['min_rating'] = 4.5
        
        # Detectar tipo de viajero
        if any(word in query_lower for word in ['familia', 'nios', 'hijos']):
            preferences['traveler_type'] = 'familia'
        elif any(word in query_lower for word in ['pareja', 'romantico']):
            preferences['traveler_type'] = 'pareja'
        elif any(word in query_lower for word in ['solo', 'individual']):
            preferences['traveler_type'] = 'solo'
        
        return preferences
    
    def _handle_non_spanish_destinations(self, preferences: Dict) -> List[Dict]:
        """NUEVA FUNCIONALIDAD v2.0: Maneja consultas de destinos NO espaoles"""
        non_spanish = preferences.get('non_spanish_destinations', [])
        
        # Crear respuesta informativa
        destinations_text = ', '.join([dest.replace('_', ' ').title() for dest in non_spanish])
        
        return [{
            'type': 'info_notice',
            'name': f'Destino internacional detectado: {destinations_text}',
            'description': 'Soy un asistente especializado en turismo por Espaa. Para destinos internacionales, te recomiendo consultar con agencias especializadas en viajes internacionales.',
            'price_range': 'N/A',
            'rating': 0,
            'reason': 'TUI Travel Agent est especializado en destinos espaoles'
        }, {
            'type': 'alternative',
            'name': 'Alternativa: Destinos espaoles similares',
            'description': 'Te puedo recomendar destinos espaoles con caractersticas parecidas',
            'price_range': '15-80',
            'rating': 4.5,
            'reason': 'Consulta mejorada hacia destinos nacionales'
        }]
    
    def _simulate_recommendations_v2(self, query_text: str, sentiment_analysis: Optional[Dict] = None) -> List[Dict]:
        """VERSIN 2.0: Simulacin mejorada con manejo de destinos no reconocidos"""
        
        query_lower = query_text.lower()
        recommendations = []
        
        # Parsear preferencias usando v2.0
        preferences = self._parse_query_to_preferences_v2(query_text)
        
        # NUEVA FUNCIONALIDAD: Manejar destinos NO espaoles
        if preferences.get('requires_international_notice'):
            return self._handle_non_spanish_destinations(preferences)
        
        # NUEVA FUNCIONALIDAD: Detectar si hay texto que parece un destino pero no se reconoci
        if not preferences.get('destinations') and not preferences.get('categories'):
            possible_destination = self._extract_possible_destination(query_text)
            if possible_destination:
                return [{
                    'type': 'clarification',
                    'name': f'No reconozco "{possible_destination}"',
                    'description': f'Te refieres a alguna provincia espaola? Puedo ayudarte con cualquiera de las 50 provincias de Espaa.',
                    'price_range': 'N/A',
                    'rating': 0,
                    'reason': 'Solicitud de aclaracin - destino no reconocido'
                }]
        
        # Personalizar basado en sentimiento
        sentiment_modifier = ""
        if sentiment_analysis:
            sentiment = sentiment_analysis.get('sentiment', '').upper()
            if sentiment == 'POSITIVE':
                sentiment_modifier = " (Experiencias premium por tu actitud positiva)"
            elif sentiment == 'NEGATIVE':
                sentiment_modifier = " (Opciones relajantes para mejorar tu experiencia)"
        
        # Lgica de recomendaciones mejorada
        if any(word in query_lower for word in ["playa", "costa", "mar", "sol"]):
            recommendations.append({
                "type": "experience",
                "name": "Playas de las Islas Canarias",
                "description": f"Disfruta del paraso en Tenerife y Gran Canaria{sentiment_modifier}",
                "price_range": "25-80",
                "rating": 4.7,
                "reason": "Detectamos tu inters en playas"
            })
            
        if any(word in query_lower for word in ["cultura", "museo", "arte", "historia"]):
            recommendations.append({
                "type": "experience",
                "name": "Ruta cultural Andaluca",
                "description": f"Granada, Crdoba y Sevilla te esperan{sentiment_modifier}",
                "price_range": "15-45",
                "rating": 4.8,
                "reason": "Basado en tu inters cultural"
            })
            
        if any(word in query_lower for word in ["aventura", "deporte", "activo", "escalada"]):
            recommendations.append({
                "type": "experience", 
                "name": "Aventura en Picos de Europa",
                "description": f"Asturias, Cantabria y Len ofrecen aventura nica{sentiment_modifier}",
                "price_range": "40-100",
                "rating": 4.6,
                "reason": "Para los amantes de la aventura"
            })
            
        if any(word in query_lower for word in ["familia", "nios", "infantil"]):
            recommendations.append({
                "type": "experience",
                "name": "Diversin familiar Valencia",
                "description": f"Ciudad de las Artes y las Ciencias + playas{sentiment_modifier}",
                "price_range": "20-65", 
                "rating": 4.5,
                "reason": "Ideal para familias con nios"
            })
        
        # Si no hay keywords especficas, recomendaciones generales MEJORADAS
        if not recommendations:
            recommendations = [
                {
                    "type": "destination",
                    "name": "Madrid - Capital cultural",
                    "description": f"Museos, gastronoma y vida nocturna{sentiment_modifier}",
                    "price_range": "20-70",
                    "rating": 4.6,
                    "reason": "Capital con diversidad de experiencias"
                },
                {
                    "type": "destination", 
                    "name": "Barcelona - Modernismo nico",
                    "description": f"Gaud, playa urbana y cultura mediterrnea{sentiment_modifier}",
                    "price_range": "25-80",
                    "rating": 4.7,
                    "reason": "Ciudad cosmopolita con encanto nico"
                },
                {
                    "type": "experience",
                    "name": "Andaluca - Flamenco y tradicin",
                    "description": f"Sevilla, Granada y Crdoba{sentiment_modifier}",
                    "price_range": "18-60",
                    "rating": 4.8,
                    "reason": "Experiencia autntica espaola"
                }
            ]
        
        return recommendations[:3]  # Mximo 3 recomendaciones
    
    def _extract_possible_destination(self, query_text: str) -> Optional[str]:
        """Extrae posibles nombres de destinos del texto para casos no reconocidos"""
        # Palabras que sugieren un destino
        destination_indicators = ['en', 'a', 'de', 'por', 'hacia', 'viaje', 'ir', 'viajar', 'visitar']
        
        words = query_text.split()
        for i, word in enumerate(words):
            if word.lower() in destination_indicators and i + 1 < len(words):
                next_word = words[i + 1].strip('.,!?')
                if len(next_word) > 3 and next_word[0].isupper():
                    return next_word
        
        # Si no encuentra con indicadores, buscar palabras capitalizadas
        for word in words:
            clean_word = word.strip('.,!?')
            if len(clean_word) > 3 and clean_word[0].isupper() and clean_word.isalpha():
                return clean_word
        
        return None
    
    # Resto de mtodos sin cambios importantes...
    async def get_destination_info(self, destination: str) -> Optional[Dict]:
        """Obtiene informacin detallada de un destino"""
        try:
            # Informacin expandida para v2.0
            destinations_info = {
                "madrid": {
                    "name": "Madrid", "description": "La vibrante capital de Espaa",
                    "highlights": ["Museo del Prado", "Parque del Retiro", "Gran Va"],
                    "best_months": ["Marzo", "Abril", "Mayo", "Septiembre", "Octubre"],
                    "average_rating": 4.5
                },
                "barcelona": {
                    "name": "Barcelona", "description": "Ciudad cosmopolita con arquitectura nica",
                    "highlights": ["Sagrada Familia", "Park Gell", "Las Ramblas"],
                    "best_months": ["Abril", "Mayo", "Junio", "Septiembre"],
                    "average_rating": 4.7
                },
                "sevilla": {
                    "name": "Sevilla", "description": "Cuna del flamenco y la cultura andaluza",
                    "highlights": ["Catedral", "Alczar", "Barrio Santa Cruz"],
                    "best_months": ["Marzo", "Abril", "Mayo", "Octubre", "Noviembre"],
                    "average_rating": 4.6
                },
                "tenerife": {
                    "name": "Tenerife", "description": "La isla de la eterna primavera",
                    "highlights": ["Teide", "Playas del sur", "La Laguna"],
                    "best_months": ["Todo el ao"],
                    "average_rating": 4.8
                },
                "mallorca": {
                    "name": "Mallorca", "description": "Perla del Mediterrneo",
                    "highlights": ["Serra de Tramuntana", "Palma", "Calas"],
                    "best_months": ["Mayo", "Junio", "Septiembre", "Octubre"],
                    "average_rating": 4.7
                }
            }
            
            return destinations_info.get(destination.lower())
            
        except Exception as e:
            logger.error(f"Error obteniendo info de destino: {e}")
            return None
    
    async def get_experiences_by_category(self, category: str) -> Optional[List[Dict]]:
        """Obtiene experiencias por categora - VERSIN 2.0 ampliada"""
        try:
            categories_data = {
                "cultura": [
                    {"name": "Museo del Prado", "location": "Madrid", "price": "15", "rating": 4.8},
                    {"name": "Alhambra", "location": "Granada", "price": "14", "rating": 4.9},
                    {"name": "Sagrada Familia", "location": "Barcelona", "price": "26", "rating": 4.7},
                    {"name": "Mezquita", "location": "Crdoba", "price": "12", "rating": 4.8},
                    {"name": "Guggenheim", "location": "Bilbao", "price": "18", "rating": 4.6}
                ],
                "naturaleza": [
                    {"name": "Teide Nacional", "location": "Tenerife", "price": "30", "rating": 4.8},
                    {"name": "Picos de Europa", "location": "Asturias", "price": "45", "rating": 4.6},
                    {"name": "Ordesa", "location": "Huesca", "price": "35", "rating": 4.7},
                    {"name": "Doana", "location": "Huelva", "price": "25", "rating": 4.5}
                ],
                "playa": [
                    {"name": "Maspalomas", "location": "Gran Canaria", "price": "Free", "rating": 4.6},
                    {"name": "Es Trenc", "location": "Mallorca", "price": "Free", "rating": 4.7},
                    {"name": "La Concha", "location": "San Sebastin", "price": "Free", "rating": 4.8},
                    {"name": "Cabo de Gata", "location": "Almera", "price": "Free", "rating": 4.5}
                ]
            }
            
            return categories_data.get(category.lower(), [])
            
        except Exception as e:
            logger.error(f"Error obteniendo experiencias: {e}")
            return None
    
    async def get_demand_forecast(self, destination: str, date: str) -> Optional[Dict]:
        """Obtiene prediccin de demanda para un destino y fecha"""
        try:
            if not self.client:
                return None
            
            response = await self.client.post(
                f"{self.forecasting_api_url}/demand-level",
                json={
                    "destination": destination if destination != "General" else None,
                    "date": date
                }
            )
            
            if response.status_code == 200:
                forecast_data = response.json()
                return {
                    "destination": forecast_data["destination"],
                    "date": forecast_data["date"],
                    "demand_level": forecast_data["demand_level"],
                    "confidence": 0.8,
                    "predicted_value": forecast_data["predicted_value"],
                    "alternative_dates": forecast_data.get("alternative_dates", [])
                }
            else:
                logger.warning(f"API forecasting no disponible: {response.status_code}")
                return self._simulate_forecast(destination, date)
            
        except Exception as e:
            logger.error(f"Error obteniendo forecast: {e}")
            return self._simulate_forecast(destination, date)
    
    def _simulate_forecast(self, destination: str, date: str) -> Dict:
        """Simulacin de forecast cuando la API no est disponible"""
        return {
            "destination": destination,
            "date": date,
            "demand_level": "Alto",
            "confidence": 0.85,
            "alternative_dates": [
                {"date": "2024-08-15", "demand_level": "Medio"},
                {"date": "2024-08-22", "demand_level": "Bajo"}
            ]
        }