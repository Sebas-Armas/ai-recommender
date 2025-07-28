"""
Servicios del bot de Telegram - Conexin con APIs de ML
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional
import httpx
from datetime import datetime, timedelta

from config.settings import settings

logger = logging.getLogger(__name__)

class BotServices:
    """Servicios para conectar el bot con las APIs de ML"""
    
    def __init__(self):
        self.forecasting_api_url = f"http://localhost:8001"  # API de Forecasting
        self.sentiment_api_url = f"http://localhost:8002"    # API de Sentiment
        self.recommender_api_url = f"http://localhost:8003"  # API de Recommender
        self.client = None
        
    async def initialize(self):
        """Inicializa los servicios del bot"""
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info("Servicios del bot inicializados")
    
    async def close(self):
        """Cierra las conexiones"""
        if self.client:
            await self.client.aclose()
    
    async def get_travel_recommendations(self, query_text: str) -> Optional[List[Dict]]:
        """
        Obtiene recomendaciones de viaje basadas en la consulta del usuario
        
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
                # Fallback a simulaciones
                recommendations = self._simulate_recommendations(query_text, sentiment_analysis)
            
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
    
    async def get_destination_sentiment(self, destination: str) -> Optional[Dict]:
        """Obtiene anlisis de sentimiento de un destino especfico"""
        try:
            if not self.client:
                return None
            
            response = await self.client.get(
                f"{self.sentiment_api_url}/destination/{destination}"
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"No se encontr sentiment para destino {destination}")
                return None
                
        except Exception as e:
            logger.error(f"Error obteniendo sentiment de destino: {e}")
            return None
    
    async def _get_api_recommendations(self, query_text: str, sentiment_analysis: Optional[Dict] = None) -> Optional[List[Dict]]:
        """Obtiene recomendaciones de la API del motor de recomendaciones"""
        try:
            if not self.client:
                return None
            
            # Parsear query para extraer preferencias
            preferences = self._parse_query_to_preferences(query_text)
            
            # Aadir informacin de sentiment si est disponible
            if sentiment_analysis and sentiment_analysis.get('sentiment') == 'NEGATIVE':
                # Para usuarios con sentiment negativo, sugerir experiencias ms relajantes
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
    
    def _parse_query_to_preferences(self, query_text: str) -> Dict:
        """Parsea el texto de consulta para extraer preferencias"""
        query_lower = query_text.lower()
        preferences = {}
        
        # Detectar categoras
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
        
        # Detectar destinos
        destination_keywords = {
            'madrid': ['madrid'],
            'barcelona': ['barcelona'],
            'sevilla': ['sevilla'],
            'valencia': ['valencia'],
            'bilbao': ['bilbao'],
            'granada': ['granada']
        }
        
        detected_destinations = []
        for destination, keywords in destination_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                detected_destinations.append(destination)
        
        if detected_destinations:
            preferences['destinations'] = detected_destinations
        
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
    
    async def get_destination_info(self, destination: str) -> Optional[Dict]:
        """Obtiene informacin detallada de un destino"""
        try:
            # Simulacin de informacin de destino
            destinations_info = {
                "madrid": {
                    "name": "Madrid",
                    "description": "La vibrante capital de Espaa",
                    "highlights": ["Museo del Prado", "Parque del Retiro", "Gran Va"],
                    "best_months": ["Marzo", "Abril", "Mayo", "Septiembre", "Octubre"],
                    "average_rating": 4.5
                },
                "barcelona": {
                    "name": "Barcelona",
                    "description": "Ciudad cosmopolita con arquitectura nica",
                    "highlights": ["Sagrada Familia", "Park Gell", "Las Ramblas"],
                    "best_months": ["Abril", "Mayo", "Junio", "Septiembre"],
                    "average_rating": 4.7
                },
                "sevilla": {
                    "name": "Sevilla",
                    "description": "Cuna del flamenco y la cultura andaluza",
                    "highlights": ["Catedral", "Alczar", "Barrio Santa Cruz"],
                    "best_months": ["Marzo", "Abril", "Mayo", "Octubre", "Noviembre"],
                    "average_rating": 4.6
                }
            }
            
            return destinations_info.get(destination.lower())
            
        except Exception as e:
            logger.error(f"Error obteniendo info de destino: {e}")
            return None
    
    async def get_experiences_by_category(self, category: str) -> Optional[List[Dict]]:
        """Obtiene experiencias por categora"""
        try:
            # Simulacin de experiencias por categora
            categories_data = {
                "cultura": [
                    {"name": "Visita guiada Museo del Prado", "location": "Madrid", "price": "15", "rating": 4.8},
                    {"name": "Tour arquitectnico Gaud", "location": "Barcelona", "price": "25", "rating": 4.9},
                    {"name": "Espectculo de flamenco", "location": "Sevilla", "price": "35", "rating": 4.7}
                ],
                "naturaleza": [
                    {"name": "Senderismo en Picos de Europa", "location": "Asturias", "price": "45", "rating": 4.6},
                    {"name": "Kayak en Costa Brava", "location": "Girona", "price": "40", "rating": 4.5},
                    {"name": "Observacin de aves Doana", "location": "Huelva", "price": "30", "rating": 4.4}
                ],
                "aventura": [
                    {"name": "Parapente en Sierra Nevada", "location": "Granada", "price": "80", "rating": 4.8},
                    {"name": "Surf en San Sebastin", "location": "Guipzcoa", "price": "50", "rating": 4.6},
                    {"name": "Escalada en Montserrat", "location": "Barcelona", "price": "60", "rating": 4.7}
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
            
            # Llamar a la API real de forecasting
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
                    "confidence": 0.8,  # Configuracin fija
                    "predicted_value": forecast_data["predicted_value"],
                    "alternative_dates": forecast_data.get("alternative_dates", [])
                }
            else:
                # Fallback a simulacin si la API no est disponible
                logger.warning(f"API forecasting no disponible: {response.status_code}")
                return self._simulate_forecast(destination, date)
            
        except Exception as e:
            logger.error(f"Error obteniendo forecast: {e}")
            # Fallback a simulacin
            return self._simulate_forecast(destination, date)
    
    def _simulate_forecast(self, destination: str, date: str) -> Dict:
        """Simulacin de forecast cuando la API no est disponible"""
        return {
            "destination": destination,
            "date": date,
            "demand_level": "Alto",  # Alto, Medio, Bajo
            "confidence": 0.85,
            "alternative_dates": [
                {"date": "2024-08-15", "demand_level": "Medio"},
                {"date": "2024-08-22", "demand_level": "Bajo"}
            ]
        }
    
    def _simulate_recommendations(self, query_text: str, sentiment_analysis: Optional[Dict] = None) -> List[Dict]:
        """Simula recomendaciones basadas en keywords en la consulta"""
        
        query_lower = query_text.lower()
        recommendations = []
        
        # Personalizar basado en el sentimiento de la consulta
        sentiment_modifier = ""
        if sentiment_analysis:
            sentiment = sentiment_analysis.get('sentiment', '').upper()
            if sentiment == 'POSITIVE':
                sentiment_modifier = " (Te recomendamos experiencias premium por tu actitud positiva)"
            elif sentiment == 'NEGATIVE':
                sentiment_modifier = " (Seleccionamos opciones relajantes para mejorar tu experiencia)"
        
        # Detectar palabras clave y generar recomendaciones
        if any(word in query_lower for word in ["playa", "costa", "mar", "sol"]):
            recommendations.append({
                "type": "destination",
                "name": "Costa del Sol",
                "description": "Perfecto para disfrutar del sol y la playa",
                "price_range": "25-80",
                "rating": 4.5,
                "reason": "Detectamos tu inters en playas"
            })
            
        if any(word in query_lower for word in ["cultura", "museo", "arte", "historia"]):
            recommendations.append({
                "type": "experience",
                "name": "Tour cultural por Madrid",
                "description": "Descubre la riqueza cultural de la capital",
                "price_range": "15-35",
                "rating": 4.7,
                "reason": "Basado en tu inters cultural"
            })
            
        if any(word in query_lower for word in ["aventura", "deporte", "activo", "escalada"]):
            recommendations.append({
                "type": "experience",
                "name": "Aventura en Picos de Europa",
                "description": "Actividades de aventura en la naturaleza",
                "price_range": "40-100",
                "rating": 4.6,
                "reason": "Para los amantes de la aventura"
            })
            
        if any(word in query_lower for word in ["familia", "nios", "infantil"]):
            recommendations.append({
                "type": "experience",
                "name": "Parque temtico PortAventura",
                "description": "Diversin garantizada para toda la familia",
                "price_range": "45-65",
                "rating": 4.4,
                "reason": "Ideal para familias con nios"
            })
        
        # Si no hay keywords especficas, dar recomendaciones generales
        if not recommendations:
            recommendations = [
                {
                    "type": "destination",
                    "name": "Barcelona",
                    "description": "Ciudad cosmopolita con algo para todos",
                    "price_range": "20-60",
                    "rating": 4.6,
                    "reason": "Destino popular y verstil"
                },
                {
                    "type": "experience",
                    "name": "Cata de vinos en La Rioja",
                    "description": "Experimenta la tradicin vincola espaola",
                    "price_range": "30-75",
                    "rating": 4.5,
                    "reason": "Experiencia nica espaola"
                }
            ]
        
        return recommendations[:3]  # Mximo 3 recomendaciones