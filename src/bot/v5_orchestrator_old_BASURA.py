"""
TUI Agent V5 Bot Orchestrator
Integration of V5 components with Telegram bot functionality
"""
import logging
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
import aiohttp

# V5 Components direct imports
from src.absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer
from src.forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
from src.forecasting_v5.anti_saturation_engine_v3 import AntiSaturationEngineV3
from src.external_data_v5.pipeline.coordinator import DataCoordinator
from src.i18n.llm_multilingual import LLMMultilingualSystem

logger = logging.getLogger(__name__)

class TUIAgentV5Orchestrator:
    """
    V5 Bot Orchestrator - Unified interface for all V5 components
    Combines ABSA, Forecasting, Events, Weather, and Multilingual capabilities
    """
    
    def __init__(self):
        """Initialize V5 orchestrator with all components"""
        self.api_base_url = "http://127.0.0.1:8080/v5"
        self.session = None
        self.components_status = {}
        
        # Direct component instances for local processing
        self.absa_analyzer = None
        self.forecasting_engine = None
        self.anti_saturation_v3 = None
        self.data_coordinator = None
        self.multilingual_system = None
        
        # Configuration
        self.use_api_endpoints = True  # Use API by default
        self.fallback_to_local = True  # Fallback to local components if API fails
        
        logger.info("🚀 TUI Agent V5 Orchestrator initialized")
    
    async def initialize(self):
        """Initialize all V5 components and check system health"""
        logger.info("🔧 Initializing V5 Bot Orchestrator...")
        
        # Create HTTP session
        self.session = aiohttp.ClientSession()
        
        # Check API health first
        if self.use_api_endpoints:
            try:
                await self._check_api_health()
                logger.info("✅ V5 API endpoints available")
            except Exception as e:
                logger.warning(f"⚠️ V5 API not available: {e}")
                self.use_api_endpoints = False
        
        # Initialize local components if needed
        if not self.use_api_endpoints or self.fallback_to_local:
            await self._initialize_local_components()
        
        # Initialize multilingual system (always local)
        try:
            self.multilingual_system = LLMMultilingualSystem()
            await self.multilingual_system.initialize()
            logger.info("✅ Multilingual system initialized")
        except Exception as e:
            logger.error(f"❌ Multilingual system failed: {e}")
            self.multilingual_system = None
        
        logger.info("🎉 V5 Bot Orchestrator ready!")
        return True
    
    async def _check_api_health(self):
        """Check if V5 API endpoints are healthy"""
        try:
            async with self.session.get(f"{self.api_base_url}/health", timeout=5) as response:
                if response.status == 200:
                    health_data = await response.json()
                    self.components_status = health_data.get("components", {})
                    logger.info(f"✅ API Health: {health_data['status']}")
                    return True
                else:
                    raise Exception(f"API health check failed: {response.status}")
        except Exception as e:
            logger.error(f"❌ API health check failed: {e}")
            raise
    
    async def _initialize_local_components(self):
        """Initialize local V5 components for fallback"""
        logger.info("🔧 Initializing local V5 components...")
        
        # ABSA Analyzer
        try:
            self.absa_analyzer = HybridABSAAnalyzer()
            self.absa_analyzer.initialize()
            logger.info("✅ Local ABSA analyzer initialized")
        except Exception as e:
            logger.error(f"❌ Local ABSA failed: {e}")
            self.absa_analyzer = None
        
        # Forecasting Engine
        try:
            self.forecasting_engine = TUIAgentForecastingEngine()
            logger.info("✅ Local forecasting engine initialized")
        except Exception as e:
            logger.error(f"❌ Local forecasting failed: {e}")
            self.forecasting_engine = None
        
        # V3.0 Anti-Saturation Engine
        try:
            self.anti_saturation_v3 = AntiSaturationEngineV3()
            logger.info("✅ Anti-Saturation Engine V3.0 initialized")
        except Exception as e:
            logger.error(f"❌ Anti-Saturation Engine V3.0 failed: {e}")
            self.anti_saturation_v3 = None

        # Data Coordinator
        try:
            self.data_coordinator = DataCoordinator()
            logger.info("✅ Local data coordinator initialized")
        except Exception as e:
            logger.error(f"❌ Local data coordinator failed: {e}")
            self.data_coordinator = None
    
    async def process_user_message(self, message: str, user_id: str) -> Dict[str, Any]:
        """
        Process user message with full V5 capabilities
        Auto-detects language, analyzes sentiment, provides recommendations
        """
        start_time = datetime.now()
        
        try:
            # Step 1: Language detection
            language = await self._detect_language(message)
            logger.info(f"🌍 Detected language: {language}")
            
            # Step 2: Sentiment analysis with ABSA
            sentiment_analysis = await self._analyze_sentiment(message, language)
            
            # Step 3: Extract location/province from message
            provinces = await self._detect_provinces(message, language)
            
            # Step 4: Get contextual data (weather, events, forecasting)
            context_data = {}
            if provinces:
                context_data = await self._get_province_context(provinces[0])
            
            # Step 5: Generate intelligent response
            response = await self._generate_response(
                message, language, sentiment_analysis, provinces, context_data
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "response": response,
                "language": language,
                "sentiment": sentiment_analysis,
                "provinces": provinces,
                "context": context_data,
                "processing_time": processing_time,
                "components_used": self._get_components_used()
            }
            
        except Exception as e:
            logger.error(f"❌ Error processing message: {e}")
            return {
                "response": "Lo siento, ha ocurrido un error procesando tu mensaje. ¿Puedes intentarlo de nuevo?",
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _detect_language(self, text: str) -> str:
        """Detect language using multilingual system"""
        if self.multilingual_system:
            try:
                detection = await self.multilingual_system.detect_language(text)
                return detection.get("language", "es")
            except Exception as e:
                logger.warning(f"Language detection failed: {e}")
        return "es"  # Default to Spanish
    
    async def _analyze_sentiment(self, text: str, language: str) -> Dict[str, Any]:
        """Analyze sentiment using V5 ABSA system"""
        if self.use_api_endpoints:
            try:
                async with self.session.post(
                    f"{self.api_base_url}/absa/analyze",
                    json={"texts": [text], "language": language},
                    timeout=10
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("results", [{}])[0] if data.get("results") else {}
            except Exception as e:
                logger.warning(f"API sentiment analysis failed: {e}")
        
        # Fallback to local ABSA
        if self.absa_analyzer:
            try:
                return self.absa_analyzer.analyze_text(text, language)
            except Exception as e:
                logger.warning(f"Local sentiment analysis failed: {e}")
        
        return {"sentiment": "neutral", "confidence": 0.5}
    
    async def _detect_provinces(self, text: str, language: str) -> List[str]:
        """Detect Spanish provinces mentioned in text"""
        if self.multilingual_system:
            try:
                provinces = await self.multilingual_system.detect_provinces_any_language(text)
                return provinces[:3]  # Limit to top 3
            except Exception as e:
                logger.warning(f"Province detection failed: {e}")
        
        # Simple fallback detection
        spanish_provinces = ["madrid", "barcelona", "valencia", "sevilla", "bilbao", "canarias", "mallorca"]
        text_lower = text.lower()
        detected = [prov for prov in spanish_provinces if prov in text_lower]
        return detected[:3]
    
    async def _get_province_context(self, province: str) -> Dict[str, Any]:
        """Get weather, events, and forecasting data for province"""
        context = {"weather": [], "events": [], "forecasting": []}
        
        if self.use_api_endpoints:
            try:
                async with self.session.get(
                    f"{self.api_base_url}/province/{province}/data",
                    timeout=10
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        context = {
                            "weather": data.get("weather_data", []),
                            "events": data.get("events_data", []),
                            "forecasting": data.get("forecasting_data", [])
                        }
                        return context
            except Exception as e:
                logger.warning(f"API province context failed: {e}")
        
        # Fallback to local coordinator
        if self.data_coordinator:
            try:
                local_data = self.data_coordinator.get_complete_data(province)
                context.update(local_data)
            except Exception as e:
                logger.warning(f"Local province context failed: {e}")
        
        return context
    
    async def _generate_response(self, message: str, language: str, sentiment: Dict, 
                               provinces: List[str], context: Dict) -> str:
        """Generate intelligent response using all available data"""
        
        # Base response templates by language
        responses = {
            "es": {
                "greeting": "¡Hola! Soy tu asistente de viajes TUI. ¿En qué puedo ayudarte?",
                "location_found": f"He detectado que te interesa {', '.join(provinces)}. Te puedo ayudar con información turística.",
                "general_help": "Puedo ayudarte con recomendaciones de viaje, previsiones turísticas y análisis de sentimiento de destinos."
            },
            "en": {
                "greeting": "Hello! I'm your TUI travel assistant. How can I help you?",
                "location_found": f"I detected you're interested in {', '.join(provinces)}. I can help with tourist information.",
                "general_help": "I can help you with travel recommendations, tourism forecasts and destination sentiment analysis."
            },
            "fr": {
                "greeting": "Bonjour! Je suis votre assistant voyage TUI. Comment puis-je vous aider?",
                "location_found": f"J'ai détecté que vous vous intéressez à {', '.join(provinces)}. Je peux vous aider avec l'information touristique.",
                "general_help": "Je peux vous aider avec des recommandations de voyage, des prévisions touristiques et l'analyse de sentiment des destinations."
            }
        }
        
        # Get appropriate language responses
        lang_responses = responses.get(language, responses["es"])
        
        # Determine response type
        if any(greeting in message.lower() for greeting in ["hola", "hello", "bonjour", "hi"]):
            response = lang_responses["greeting"]
        elif provinces:
            response = lang_responses["location_found"]
            
            # Add context information if available
            if context.get("weather"):
                if language == "es":
                    response += f" El clima actual está disponible."
                else:
                    response += f" Current weather information is available."
            
            if context.get("events"):
                if language == "es":
                    response += f" Hay eventos turísticos programados."
                else:
                    response += f" There are touristic events scheduled."
        else:
            response = lang_responses["general_help"]
        
        # Add sentiment context
        if sentiment.get("sentiment") == "positive":
            if language == "es":
                response += " ¡Me alegra tu entusiasmo por viajar!"
            else:
                response += " I'm glad to see your enthusiasm for traveling!"
        
        return response

    async def get_anti_saturation_recommendations(self,
                                                provincia: str = None,
                                                mes: str = None,
                                                clima: str = None,
                                                experiencia: str = None,
                                                tolerance: str = "normal") -> Dict[str, Any]:
        """New method for V3.0 anti-saturation recommendations"""
        if not self.anti_saturation_v3:
            return {
                "status": "error",
                "message": "Anti-saturation engine not available",
                "recommendations": []
            }

        try:
            result = self.anti_saturation_v3.recommend_anti_saturation(
                provincia, mes, clima, experiencia, tolerance
            )
            logger.info(f"✅ V3.0 recommendation generated: scenario {result.get('scenario', 'unknown')}")
            return result
        except Exception as e:
            logger.error(f"❌ V3.0 recommendation failed: {e}")
            return {
                "status": "error",
                "message": f"Recommendation failed: {str(e)}",
                "recommendations": []
            }

    def _get_components_used(self) -> Dict[str, bool]:
        """Get status of components used in last request"""
        return {
            "multilingual_system": self.multilingual_system is not None,
            "absa_analyzer": self.absa_analyzer is not None or self.use_api_endpoints,
            "forecasting_engine": self.forecasting_engine is not None or self.use_api_endpoints,
            "anti_saturation_v3": self.anti_saturation_v3 is not None,
            "data_coordinator": self.data_coordinator is not None or self.use_api_endpoints,
            "api_endpoints": self.use_api_endpoints
        }
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "orchestrator": "operational",
            "api_mode": self.use_api_endpoints,
            "local_fallback": self.fallback_to_local,
            "components": self._get_components_used(),
            "last_api_check": self.components_status
        }
        
        if self.use_api_endpoints:
            try:
                await self._check_api_health()
                status["api_health"] = "healthy"
            except:
                status["api_health"] = "degraded"
        
        return status
    
    async def shutdown(self):
        """Clean shutdown of orchestrator"""
        if self.session:
            await self.session.close()
        
        logger.info("🔒 V5 Bot Orchestrator shutdown completed")

# Utility function for bot integration
async def create_v5_orchestrator() -> TUIAgentV5Orchestrator:
    """Factory function to create and initialize V5 orchestrator"""
    orchestrator = TUIAgentV5Orchestrator()
    await orchestrator.initialize()
    return orchestrator