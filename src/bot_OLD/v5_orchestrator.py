"""
TUI Agent V5 Bot Orchestrator
Integration of V5 components with Telegram bot functionality
"""
import logging
import os
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import requests

# V5 Components direct imports
from src.absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer
from src.forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
from src.external_data_v5.pipeline.coordinator import DataCoordinator
from src.i18n.llm_multilingual import LLMMultilingualSystem
from src.scenario.combined_scenario_engine import CombinedScenarioEngine
from src.utils.enhanced_scenario_detector import EnhancedScenarioDetector

logger = logging.getLogger(__name__)

class TUIAgentV5Orchestrator:
    """
    V5 Bot Orchestrator - Unified interface for all V5 components
    Combines ABSA, Forecasting, Events, Weather, and Multilingual capabilities
    """
    
    def __init__(self):
        """Initialize V5 orchestrator with direct components"""
        self.components_status = {}
        
        # Direct component instances
        self.absa_analyzer = None
        self.forecasting_engine = None
        self.data_coordinator = None
        self.multilingual_system = None
        self.scenario_engine = None
        self.scenario_detector = None
        
        logger.info("🚀 TUI Agent V5 Orchestrator initialized")
    
    async def initialize(self):
        """Initialize all V5 components directly"""
        logger.info("🚀 Initializing V5 Bot Orchestrator with direct components...")
        
        # Initialize local components
        await self._initialize_local_components()
        
        # Initialize multilingual system
        try:
            self.multilingual_system = LLMMultilingualSystem()
            logger.info("✅ Multilingual system initialized")
        except Exception as e:
            logger.error(f"❌ Multilingual system failed: {e}")
            self.multilingual_system = None
        
        # Initialize Groq (faster + more free requests than Gemini)
        try:
            groq_api_key = os.getenv("GROQ_API_KEY")
            if groq_api_key and groq_api_key.startswith("gsk_"):
                self.groq_api_key = groq_api_key
                self.groq_url = "https://api.groq.com/openai/v1/chat/completions"
                logger.info("✅ Groq client initialized (6000 requests/day)")
            else:
                logger.warning("⚠️ GROQ_API_KEY not configured - using fallback responses")
                self.groq_api_key = None
        except Exception as e:
            logger.error(f"❌ Groq initialization failed: {e}")
            self.groq_api_key = None
        
        logger.info("🎉 V5 Bot Orchestrator ready!")
        return True
    
    
    async def _initialize_local_components(self):
        """Initialize V5 components"""
        logger.info("🔧 Initializing V5 components...")
        
        # ABSA Analyzer
        try:
            self.absa_analyzer = HybridABSAAnalyzer()
            logger.info("✅ ABSA analyzer initialized")
        except Exception as e:
            logger.error(f"❌ ABSA failed: {e}")
            self.absa_analyzer = None
        
        # Forecasting Engine
        try:
            self.forecasting_engine = TUIAgentForecastingEngine()
            logger.info("✅ Forecasting engine initialized")
        except Exception as e:
            logger.error(f"❌ Forecasting failed: {e}")
            self.forecasting_engine = None
        
        # Data Coordinator
        try:
            self.data_coordinator = DataCoordinator()
            logger.info("✅ Data coordinator initialized")
        except Exception as e:
            logger.error(f"❌ Data coordinator failed: {e}")
            self.data_coordinator = None
        
        # Scenario Engine - compartir instancia ABSA para evitar duplicación
        try:
            logger.info(f"🔄 Initializing Combined Scenario Engine...")
            logger.info(f"🔧 Forecasting engine available: {self.forecasting_engine is not None}")
            logger.info(f"🔧 ABSA analyzer available: {self.absa_analyzer is not None}")
            self.scenario_engine = CombinedScenarioEngine(
                forecasting_engine=self.forecasting_engine,
                absa_analyzer=self.absa_analyzer
            )
            logger.info(f"✅ Combined scenario engine initialized: {self.scenario_engine is not None}")
        except Exception as e:
            logger.error(f"❌ Scenario engine failed: {e}")
            import traceback
            logger.error(f"❌ Scenario engine traceback: {traceback.format_exc()}")
            self.scenario_engine = None
        
        # Enhanced Scenario Detector
        try:
            self.scenario_detector = EnhancedScenarioDetector()
            logger.info("✅ Enhanced scenario detector initialized")
        except Exception as e:
            logger.error(f"❌ Enhanced scenario detector failed: {e}")
            self.scenario_detector = None
    
    async def process_user_message(self, message: str, user_id: str) -> Dict[str, Any]:
        """
        Process user message with full V5 capabilities
        Auto-detects language, analyzes sentiment, provides recommendations
        """
        start_time = datetime.now()
        
        try:
            # Step 1: ULTRA-OPTIMIZED - Extraer TODO en una sola llamada LLM
            extraction = self.multilingual_system.detect_language_and_extract_entities(message)
            
            language = extraction['language']
            target_month = extraction.get('month')
            provinces = extraction.get('locations', [])  # ← ACTUALIZADO: usar locations (array)
            category = extraction.get('category')
            attributes = extraction.get('attributes', [])
            spanish_text = extraction.get('spanish_text', message)
            
            logger.info(f"🌍 Language detected: {language}")
            logger.info(f"📅 Month detected: {target_month}")
            logger.info(f"📍 Locations detected: {provinces} ({len(provinces)} provinces)")  # ← MEJORADO logging
            logger.info(f"🏷️ Category detected: {category}")
            logger.info(f"⭐ Attributes detected: {attributes}")
            
            # Step 2: Sentiment analysis with ABSA (usar texto en español)
            sentiment_analysis = await self._analyze_sentiment(spanish_text, language)
            
            # Step 4: Get contextual data (weather, events, forecasting) - MÚLTIPLES PROVINCIAS
            context_data = {}
            if provinces:
                # 🚀 FIX: Map "España" to ALL Spanish provinces BEFORE data fetching
                if provinces == ['España']:
                    if self.data_coordinator and hasattr(self.data_coordinator, 'db_manager'):
                        try:
                            all_provinces_data = self.data_coordinator.db_manager.get_all_provinces()
                            provinces = [p['province_name'] for p in all_provinces_data if p.get('province_name')]
                            logger.info(f"🇪🇸 España detected - mapped to ALL Spanish provinces: {len(provinces)} provinces")
                            logger.debug(f"📍 Provinces: {provinces[:10]}...")  # Show first 10 for brevity
                        except Exception as e:
                            logger.warning(f"⚠️ Could not fetch all provinces: {e}, using fallback")
                            provinces = ['Madrid', 'Barcelona', 'Sevilla', 'Valencia', 'Granada']
                    else:
                        logger.warning("⚠️ No DB manager available, using fallback provinces")  
                        provinces = ['Madrid', 'Barcelona', 'Sevilla', 'Valencia', 'Granada']
                
                # Obtener contexto para cada provincia (máximo 3)
                for province in provinces[:3]:
                    try:
                        province_context = await self._get_province_context(province)
                        context_data[province] = province_context
                        logger.info(f"📊 Context loaded for {province}")
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to load context for {province}: {e}")
                        context_data[province] = {"error": f"Context unavailable for {province}"}
            
            # Step 5: Enhanced scenario detection
            scenario_detection = await self._detect_scenario_enhanced(message)
            
            # Step 6: Generate intelligent response with target_month
            response = await self._generate_response(
                message, language, sentiment_analysis, provinces, context_data, scenario_detection, target_month
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "response": response,
                "language": language,
                "sentiment": sentiment_analysis,
                "provinces": provinces,
                "context": context_data,
                "scenario_detection": scenario_detection,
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
                # This method is NOT async, so don't await it
                detection = self.multilingual_system.detect_language(text)
                return detection.get("language", "es")
            except Exception as e:
                logger.warning(f"Language detection failed: {e}")
        return "es"  # Default to Spanish
    
    async def _analyze_sentiment(self, text: str, language: str) -> Dict[str, Any]:
        """Analyze sentiment using ABSA"""
        if self.absa_analyzer:
            try:
                logger.info(f"🧠 ABSA analyzing: {text[:50]}...")
                
                # Use analyze_aspects method with default tourism aspects
                aspects = self.absa_analyzer.get_tourism_aspects("general")
                aspect_results = self.absa_analyzer.analyze_aspects(text, aspects)
                
                # Calculate overall sentiment from aspect results
                sentiments = list(aspect_results.values())
                if sentiments:
                    positive_count = sentiments.count("positive")
                    negative_count = sentiments.count("negative")
                    if positive_count > negative_count:
                        overall_sentiment = "positive"
                    elif negative_count > positive_count:
                        overall_sentiment = "negative"
                    else:
                        overall_sentiment = "neutral"
                else:
                    overall_sentiment = "neutral"
                
                logger.info(f"✅ ABSA result: {overall_sentiment} ({len(sentiments)} aspects)")
                return {
                    "sentiment": overall_sentiment,
                    "confidence": 0.8 if sentiments else 0.5,
                    "aspects": aspect_results
                }
            except Exception as e:
                logger.error(f"❌ ABSA analysis failed: {e}")
        else:
            logger.warning("⚠️ ABSA analyzer not available")
        
        return {"sentiment": "neutral", "confidence": 0.5}
    
    async def _detect_provinces(self, text: str, language: str) -> List[str]:
        """Detect Spanish provinces mentioned in text"""
        if self.multilingual_system:
            try:
                # This method is NOT async, so don't await it
                province_codes = self.multilingual_system.detect_provinces_any_language(text)
                
                # Convert province codes to province names
                province_mapping = {
                    "ES-M": "Madrid", "ES-B": "Barcelona", "ES-V": "Valencia", 
                    "ES-SE": "Sevilla", "ES-BI": "Bilbao", "ES-TF": "Canarias", 
                    "ES-GC": "Canarias", "ES-PM": "Mallorca", "ES-MA": "Málaga"
                }
                
                province_names = []
                for code in province_codes:
                    if code in province_mapping:
                        name = province_mapping[code]
                        if name not in province_names:  # Avoid duplicates
                            province_names.append(name)
                
                return province_names[:3]  # Limit to top 3
            except Exception as e:
                logger.warning(f"Province detection failed: {e}")
        
        # Simple fallback detection with proper capitalization
        spanish_provinces = {
            "madrid": "Madrid", "barcelona": "Barcelona", "valencia": "Valencia", 
            "sevilla": "Sevilla", "bilbao": "Bilbao", "canarias": "Canarias", 
            "mallorca": "Mallorca", "malaga": "Málaga", "málaga": "Málaga"
        }
        text_lower = text.lower()
        detected = []
        for prov_lower, prov_proper in spanish_provinces.items():
            if prov_lower in text_lower:
                detected.append(prov_proper)
        
        return detected[:3]
    
    async def _get_province_context(self, province: str) -> Dict[str, Any]:
        """Get weather, events, and forecasting data for province"""
        context = {"weather": [], "events": [], "forecasting": []}
        
        if self.data_coordinator:
            try:
                logger.info(f"📊 Getting data for province: {province}")
                
                local_data = await self.data_coordinator.get_province_complete_data(province)
                
                # Handle ProvinceDataPackage object attributes
                if hasattr(local_data, 'weather_data'):
                    weather_data = local_data.weather_data if local_data.weather_data else []
                    events_data = local_data.events if local_data.events else []
                    forecasting_data = local_data.forecasting_data if local_data.forecasting_data else []
                    
                    context = {
                        "weather": weather_data,
                        "events": events_data,
                        "forecasting": [forecasting_data] if isinstance(forecasting_data, dict) else forecasting_data
                    }
                    
                    logger.info(f"✅ Data retrieved: {len(weather_data)} weather, {len(events_data)} events, forecasting: {bool(forecasting_data)}")
                else:
                    logger.warning(f"⚠️ Unexpected data type from coordinator: {type(local_data)}")
                    
            except Exception as e:
                logger.error(f"❌ Province context failed for {province}: {e}")
        else:
            logger.warning("⚠️ Data coordinator not available")
        
        return context
    
    async def _detect_scenario_enhanced(self, message: str) -> Dict[str, Any]:
        """Enhanced scenario detection using recovered NLP detector"""
        if self.scenario_detector:
            try:
                logger.info(f"🎯 Enhanced scenario detection for: {message[:50]}...")
                detection_result = self.scenario_detector.detect_scenario(message)
                logger.info(f"✅ Detected scenario {detection_result['scenario_id']}: {detection_result['scenario_name']} (confidence: {detection_result['confidence']:.2f})")
                return detection_result
            except Exception as e:
                logger.error(f"❌ Enhanced scenario detection failed: {e}")
        else:
            logger.warning("⚠️ Enhanced scenario detector not available")
        
        # Fallback to basic detection
        return {
            "scenario_id": 3,
            "scenario_name": "Tipo de lugares (fallback)",
            "confidence": 0.3,
            "all_scores": {},
            "detection_details": {},
            "query": message
        }
    
    def _get_scenario_template(self, scenario_id: int, language_name: str, format_mode: str = "detailed") -> str:
        """Get scenario-specific response template for enriched responses"""
        
        # Templates detallados que mantienen el contenido rico
        templates_detailed = {
            1: f"""**Instrucciones para ESCENARIO 1 - Lugares con Pocos Turistas (FORMATO DETALLADO):**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta detallada manteniendo toda la información técnica.
3. **Estructura HTML para Telegram:**

**<b>Lugares sin turistas en [PROVINCIA] para [MES]</b>**
=====================================================

**<b>Top Recomendación:</b>**
-------------------

### **<b>[PROVINCIA]</b> <b>holistic_score: [SCORE]</b>**

#### **<b>CLIMA</b>**
----------------
* **<b>Temperatura:</b>** [TEMP]°C (promedio de [mes])
* **<b>Tipo:</b>** [TIPO_CLIMA]

#### **<b>OCUPACIÓN</b>**
----------------
* **<b>Porcentaje:</b>** [PORCENTAJE]% (previsión de ocupación para [mes])
* **<b>Nivel:</b>** [NIVEL]

#### **<b>LUGARES</b>**
----------------
* **<b>[LUGAR1]:</b>** [RATING]/5 ([descripción])
* **<b>[LUGAR2]:</b>** [RATING]/5 ([descripción])

#### **<b>EVENTOS</b>**
----------------
* [Información de eventos o "No hay eventos destacados"]

#### **<b>JUSTIFICACIÓN INTEGRAL</b>**
---------------------------
[Provincia] es una excelente opción debido a [razones detalladas con datos específicos].

**<b>Análisis de componentes:</b>**
* **<b>Clima:</b>** fitness_score: [SCORE]/10 ([justificación])
* **<b>Lugares:</b>** fitness_score: [SCORE]/10 ([justificación])
* **<b>Ocupación:</b>** fitness_score: [SCORE]/10 ([justificación])
* **<b>Eventos:</b>** fitness_score: [SCORE]/10 ([justificación])

5. **FORMATO:** Usa etiquetas HTML: <b>texto</b>, <i>texto</i>. MANTÉN todos los datos técnicos.
6. **OBLIGATORIO:** INCLUIR scores, ratings exactos y análisis completo.""",

            3: f"""**Instrucciones para ESCENARIO 3 - Tipos de Lugares (FORMATO DETALLADO):**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta detallada con toda la información técnica.
3. **Estructura HTML completa:**

**<b>[CONSULTA_USUARIO]</b>**
=====================================================

**<b>Top Recomendación:</b>**
-------------------

### **<b>[PROVINCIA]</b> <b>holistic_score: [SCORE]</b>**

#### **<b>CLIMA</b>**
* **<b>Temperatura:</b>** [TEMP]°C
* **<b>Tipo:</b>** [TIPO]

#### **<b>OCUPACIÓN</b>**
* **<b>Porcentaje:</b>** [PORCENTAJE]%
* **<b>Nivel:</b>** [NIVEL]

#### **<b>LUGARES</b>**
* **<b>[LUGAR1]:</b>** [RATING]/5 ([descripción completa])
* **<b>[LUGAR2]:</b>** [RATING]/5 ([descripción completa])

#### **<b>EVENTOS</b>**
* [Lista completa de eventos disponibles]

#### **<b>JUSTIFICACIÓN INTEGRAL</b>**
[Análisis completo con datos específicos y métricas técnicas]

**<b>Análisis de componentes:</b>**
* **<b>Clima:</b>** fitness_score: [SCORE]/10
* **<b>Lugares:</b>** fitness_score: [SCORE]/10  
* **<b>Ocupación:</b>** fitness_score: [SCORE]/10
* **<b>Eventos:</b>** fitness_score: [SCORE]/10

4. **FORMATO:** HTML tags, mantener todos los scores y métricas.
5. **OBLIGATORIO:** Incluir holistic_score y análisis completo."""
        }
        
        # Templates simples para compatibilidad
        templates_simple = {
            1: f"""**Instrucciones para ESCENARIO 1 - Lugares con Pocos Turistas:**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta simple y amigable para chat de Telegram.
3. **Formato SIMPLE:** 
   - Solo emojis básicos
   - Sin códigos técnicos ni percentages exactos
   - Máximo 2-3 líneas por punto
4. **Estructura HTML para Telegram:**
   - 🌟 <b>Recomendación: [NOMBRE PROVINCIA/CIUDAD]</b>
   - 👥 <b>Turistas:</b> Pocos visitantes / Sin multitudes
   - 🌡️ <b>Tiempo:</b> [temperatura]°C - [clima simple]
   - 🏛️ <b>Qué ver:</b> [1-2 lugares específicos con nombre real]
   - ✨ <b>Por qué es perfecto:</b> [razón simple]
5. **FORMATO:** Usa etiquetas HTML: <b>texto</b> para negrita. NO uses **texto** ni *texto*.
6. **PROHIBIDO:** No uses términos técnicos como "fitness_score", "occupancy_level", porcentajes exactos.""",

            2: f"""**Instrucciones para ESCENARIO 2 - Clima Específico:**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta simple para chat de Telegram.
3. **Estructura:**
   - 🌟 **Mejor clima: [NOMBRE PROVINCIA]**
   - 🌡️ **Temperatura:** [temperatura]°C - [tipo clima simple]
   - ☀️ **Ideal para:** [actividades recomendadas]
   - 🏛️ **También puedes ver:** [1-2 lugares]
4. **PROHIBIDO:** No uses datos técnicos meteorológicos complejos.""",

            3: f"""**Instrucciones para ESCENARIO 3 - Tipos de Lugares:**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta simple para chat de Telegram.
3. **Estructura:**
   - 🌟 **Mejor zona: [NOMBRE PROVINCIA]**
   - 🏛️ **Lugares destacados:** [2-3 sitios con nombres reales]
   - ⭐ **Calidad:** [ratings simples: excelente/bueno/etc]
   - 💡 **Ideal para:** [tipo de experiencia]
4. **PROHIBIDO:** No uses ratings exactos ni datos técnicos.""",

            4: f"""**Instrucciones para ESCENARIO 4 - Tipos de Eventos:**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta simple para chat de Telegram.
3. **Estructura:**
   - 🌟 **Mejor zona de eventos: [NOMBRE PROVINCIA]**
   - 🎭 **Eventos destacados:** [1-2 eventos con nombres reales]
   - 📅 **Cuándo:** [mes/época simple]
   - 💡 **Por qué merece la pena:** [razón simple]
4. **PROHIBIDO:** No uses datos técnicos de impacto turístico.""",

            5: f"""**Instrucciones para ESCENARIO 5 - Búsqueda Combinada:**
1. **Idioma:** Responde exclusivamente en **{language_name}**.
2. **Estilo:** Respuesta amigable, clara y directa para chat de Telegram.
3. **Formato SIMPLE:** 
   - Emojis para destacar puntos importantes
   - Sin HTML, sin tablas complejas, sin códigos técnicos
   - Máximo 3-4 líneas por sección
4. **Estructura HTML para Telegram:**
   - 🌟 <b>Mejor opción: [NOMBRE PROVINCIA]</b>
   - 🌤️ <b>Clima:</b> [temperatura]°C - [descripción simple]
   - 👥 <b>Turistas:</b> [nivel simple: pocos/moderados/muchos]
   - 🏛️ <b>Lugares:</b> [1-2 sitios con nombre real]
   - 💡 <b>Por qué es ideal:</b> [razón simple y directa]
5. **FORMATO:** Usa etiquetas HTML: <b>texto</b> para negrita. NO uses **texto** ni *texto*.
6. **PROHIBIDO:** No uses `fitness_score`, `holistic_score`, análisis técnicos, ni formato complejo."""
        }
        
        # Seleccionar template según formato solicitado
        if format_mode == "detailed":
            return templates_detailed.get(scenario_id, templates_simple.get(scenario_id, templates_simple[5]))
        else:
            return templates_simple.get(scenario_id, templates_simple[5])
    
    async def _generate_groq_response(self, user_message: str, language: str, 
                                     scenario_data: Dict, recommendations: List[Dict], 
                                     provinces: List[str]) -> str:
        """Generate natural multiidioma response using Groq with scenario-specific templates"""
        
        if not self.groq_api_key:
            return self._generate_fallback_response(language, scenario_data, recommendations)
        
        try:
            # Serialize recommendations to structured JSON with custom serializer
            def json_serializer(obj):
                if isinstance(obj, bool):
                    return obj
                if hasattr(obj, '__dict__'):
                    return obj.__dict__
                return str(obj)
                
            recommendations_json = json.dumps(recommendations, indent=2, ensure_ascii=False, default=json_serializer)
            
            # PASO 1: Generar SIEMPRE en español primero (prompt limpio en español)
            scenario_id = scenario_data.get('scenario_id', 5)
            scenario_template = self._get_scenario_template(scenario_id, "Español", format_mode="detailed")
            
            prompt = f"""**Tu Rol:** Eres TUI Agent, un asistente de viajes experto en turismo para España. Tu tono es amigable, servicial y cercano.

**IMPORTANTE - FORMATO TELEGRAM:**
- Tu respuesta será enviada por un bot de Telegram, así que debe ser SIMPLE y LIMPIA
- NO uses HTML (<span>, <div>, etc.), NO uses tablas complejas
- NO uses códigos técnicos ni términos como "fitness_score", "holistic_score"
- Máximo 4-5 líneas por sección, emojis simples para destacar puntos
- Formato conversacional, como si fueras un amigo experto en viajes

**Tarea:** Genera una respuesta concisa basándote SOLO en los datos JSON proporcionados. No inventes información. Responde SIEMPRE en español.

**Contexto:**
- **Usuario pregunta:** "{user_message}"
- **Escenario:** {scenario_data.get('scenario_name', 'Consulta General')}
- **Provincias:** {', '.join(provinces) if provinces else 'No especificada'}

**[DATOS REALES]**
{recommendations_json}

{scenario_template}

**Tu respuesta amigable en español:**"""

            # Groq API call using OpenAI-compatible format
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": "llama-3.1-8b-instant",  # Fast and reliable model
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 1500
            }
            
            response = requests.post(self.groq_url, headers=headers, json=data, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                generated_text = result['choices'][0]['message']['content'].strip()
                # Clean Telegram-incompatible formatting - preservar contenido técnico
                cleaned_text = self._clean_telegram_format(generated_text, preserve_technical=True)
                
                # PASO 2: Si no es español, traducir la respuesta completa
                if language != "es":
                    logger.info(f"🌐 Translating complete response from Spanish to {language}")
                    translated_text = self.multilingual_system.translate_to_language(cleaned_text, language)
                    logger.info(f"✅ Response translated to {language} successfully")
                    return translated_text
                else:
                    logger.info(f"✅ Groq response generated in Spanish (ultra-fast)")
                    return cleaned_text
            else:
                logger.error(f"❌ Groq API error: {response.status_code} - {response.text}")
                return self._generate_fallback_response(language, scenario_data, recommendations)
                
        except Exception as e:
            logger.error(f"❌ Groq generation failed: {e}")
            return self._generate_fallback_response(language, scenario_data, recommendations)

    def _clean_telegram_format(self, text: str, preserve_technical: bool = True) -> str:
        """Convert response to proper Telegram HTML format"""
        import re
        
        # ⚠️ PLAIN TEXT ONLY - Remove ALL HTML/Markdown for stability
        if preserve_technical:
            # Strip ALL HTML tags completely
            text = re.sub(r'<[^>]*>', '', text)
            
            # Strip ALL markdown formatting to plain text
            text = re.sub(r'\*\*([^*]+?)\*\*', r'\1', text)  # **text** to text
            text = re.sub(r'_([^_]+?)_', r'\1', text)        # _text_ to text  
            text = re.sub(r'`([^`]+?)`', r'\1', text)        # `code` to code
            text = re.sub(r'\*([^*]+?)\*', r'\1', text)      # *text* to text
            
            # Clean headers and excess formatting
            text = re.sub(r'#{1,6}\s*', '', text)            # Remove markdown headers
            text = re.sub(r'={3,}', '', text)                # Remove === lines
            text = re.sub(r'-{3,}', '', text)                # Remove --- lines
            
            return text.strip()
        
        # Modo simple (comportamiento original)
        # Remove unwanted HTML tags and complex structures
        text = re.sub(r'<span[^>]*>', '', text)  # Remove span tags
        text = re.sub(r'</span>', '', text)
        text = re.sub(r'={3,}', '', text)  # Remove ===== lines
        text = re.sub(r'-{3,}', '', text)  # Remove ----- lines
        text = re.sub(r'#{1,6}\s*', '', text)  # Remove ### headers
        
        # Remove technical terms
        text = re.sub(r'fitness_score[:\s]*\d*\.?\d*', 'puntuación', text, flags=re.IGNORECASE)
        text = re.sub(r'holistic_score[:\s]*\d*\.?\d*', 'puntuación total', text, flags=re.IGNORECASE)
        text = re.sub(r'occupancy_level', 'nivel de ocupación', text, flags=re.IGNORECASE)
        text = re.sub(r'climate_type', 'tipo de clima', text, flags=re.IGNORECASE)
        
        # Convert Markdown-style formatting to HTML
        text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)  # **text** to <b>text</b>
        text = re.sub(r'\*([^*]+)\*', r'<b>\1</b>', text)  # *text* to <b>text</b>
        text = re.sub(r'_([^_]+)_', r'<i>\1</i>', text)  # _text_ to <i>text</i>
        
        # Clean up excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)  # Max 2 consecutive newlines
        text = re.sub(r'[ \t]{2,}', ' ', text)  # Multiple spaces to single
        text = re.sub(r'^\s+|\s+$', '', text, flags=re.MULTILINE)  # Trim lines
        
        return text.strip()

    def _generate_fallback_response(self, language: str, scenario_info: Dict, recommendations: List[Dict]) -> str:
        """Generate intelligent fallback response when Groq fails"""
        # Generar siempre en español primero
        if not recommendations:
            spanish_response = "Te ayudo a encontrar destinos auténticos españoles. Por favor, sé más específico sobre qué tipo de experiencia buscas."
        else:
            # Generate intelligent response from recommendations data in Spanish
            top_rec = recommendations[0]
            province = top_rec.get('province', 'una excelente provincia')
            score = top_rec.get('holistic_score', 0.5)
            
            # Extract key insights from data
            climate_fitness = top_rec.get('fitness_scores', {}).get('climate', 0)
            occupancy_fitness = top_rec.get('fitness_scores', {}).get('occupancy', 0)
            places_fitness = top_rec.get('fitness_scores', {}).get('places', 0)
            
            spanish_response = f"🌟 **Recomendación Principal: {province}**\n"
            spanish_response += f"📊 **Puntuación de Idoneidad: {score:.2f}/1.0**\n\n"
            
            if occupancy_fitness > 0.7:
                spanish_response += f"✅ **Pocos Turistas**: {province} ofrece experiencias auténticas con menos multitudes.\n"
            if climate_fitness > 0.6:
                spanish_response += f"🌤️ **Clima Excelente**: Condiciones meteorológicas ideales para tu visita.\n"
            if places_fitness > 0.6:
                spanish_response += f"🏛️ **Rico Patrimonio Cultural**: Atracciones destacadas y experiencias auténticas.\n"
                
            if len(recommendations) > 1:
                other_provinces = ', '.join([r.get('province', '') for r in recommendations[1:min(3, len(recommendations))]])
                spanish_response += f"\n**Otras excelentes opciones**: {other_provinces}"
        
        # Si no es español, traducir la respuesta completa
        if language != "es" and self.multilingual_system:
            try:
                translated_response = self.multilingual_system.translate_to_language(spanish_response, language)
                return translated_response
            except Exception as e:
                logger.error(f"❌ Translation failed in fallback: {e}")
                return spanish_response
        
        return spanish_response
    
    async def _generate_response(self, message: str, language: str, sentiment: Dict, 
                               provinces: List[str], context: Dict, scenario_detection: Dict = None, 
                               target_month: Optional[int] = None) -> str:
        """Generate intelligent response using enhanced detector + Groq"""
        
        # Handle PURE greetings first (not greetings + travel requests)
        travel_keywords = ["viajar", "viaje", "travel", "trip", "visitar", "visit", "ir", "go", "quiero", "want", "busco", "looking"]
        is_pure_greeting = (any(greeting in message.lower() for greeting in ["hola", "hello", "bonjour", "hi"]) and 
                           not any(keyword in message.lower() for keyword in travel_keywords))
        
        if is_pure_greeting:
            return await self._generate_groq_response(
                message, language, 
                {'scenario_name': 'Greeting', 'confidence': 1.0}, 
                [], provinces
            )
        
        # Use enhanced scenario detector
        if self.scenario_detector:
            try:
                # Detect scenario using enhanced detector
                scenario_detection = self.scenario_detector.detect_scenario(message)
                logger.info(f"🎯 Enhanced detector result: Scenario {scenario_detection['scenario_id']} - {scenario_detection['scenario_name']}")
                
                # Get recommendations using detected scenario
                logger.info(f"🧩 Scenario engine available: {self.scenario_engine is not None}")
                logger.info(f"📊 Debug checkpoint: About to process scenario recommendations")
                
                # Get recommendations using detected scenario
                if self.scenario_engine:
                    # Convert scenario detection to criteria
                    criteria = self._convert_scenario_to_criteria(scenario_detection)
                    logger.info(f"🔍 Search criteria: {criteria}")
                    
                    # Use provinces if detected, otherwise use top provinces
                    # Special case: if "España" detected, use ALL Spanish provinces instead
                    if provinces and provinces == ['España']:
                        if self.data_coordinator and hasattr(self.data_coordinator, 'db_manager'):
                            try:
                                all_provinces_data = self.data_coordinator.db_manager.get_all_provinces()
                                target_provinces = [p['province_name'] for p in all_provinces_data if p.get('province_name')]
                                logger.info(f"🇪🇸 España detected - using ALL Spanish provinces: {len(target_provinces)} provinces for analysis")
                            except Exception as e:
                                logger.warning(f"⚠️ Could not fetch all provinces for search: {e}, using fallback")
                                target_provinces = ['Madrid', 'Barcelona', 'Sevilla', 'Valencia', 'Granada']
                        else:
                            logger.warning("⚠️ No DB manager available for search, using fallback provinces")  
                            target_provinces = ['Madrid', 'Barcelona', 'Sevilla', 'Valencia', 'Granada']
                    else:
                        target_provinces = provinces if provinces else self._get_top_provinces_for_search()
                        logger.info(f"🎯 Target provinces for search: {target_provinces}")
                    
                    # Execute real scenario search with target month
                    logger.info(f"🚀 Executing combined search with {len(target_provinces)} provinces for month {target_month}...")
                    recommendations = self.scenario_engine.execute_combined_search(
                        provinces=target_provinces,
                        criteria=criteria,
                        top_n=3,
                        target_month=target_month
                    )
                    logger.info(f"✅ Got {len(recommendations) if recommendations else 0} recommendations from combined search")
                    
                else:
                    logger.error(f"❌ CRÍTICO: scenario_engine es None - no se pueden generar recomendaciones")
                    recommendations = []
                
                # Generate response with Groq using all collected data
                return await self._generate_groq_response(
                    message, language, scenario_detection, recommendations, provinces
                )
                
            except Exception as e:
                logger.error(f"❌ Enhanced scenario detection failed: {e}")
        
        # Fallback to basic response
        return await self._generate_groq_response(
            message, language, 
            {'scenario_name': 'General tourism', 'confidence': 0.3}, 
            [], provinces
        )
    
    async def _extract_search_criteria_enhanced(self, message: str, language: str, scenario_detection: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced search criteria extraction using recovered NLP detector"""
        if self.scenario_detector and scenario_detection:
            try:
                logger.info(f"🔍 Extracting enhanced criteria for scenario {scenario_detection['scenario_id']}")
                criteria = self.scenario_detector.extract_enhanced_criteria(message, scenario_detection)
                logger.info(f"✅ Enhanced criteria extracted: category={criteria['category']}, confidence={criteria['confidence']:.2f}")
                return criteria
            except Exception as e:
                logger.error(f"❌ Enhanced criteria extraction failed: {e}")
        
        # Fallback to basic extraction
        message_lower = message.lower()
        
        # Default criteria optimized for less crowded places
        criteria = {
            "category": "general",
            "climate_preference": "templado",
            "scenario_id": scenario_detection.get('scenario_id', 3) if scenario_detection else 3,
            "scenario_name": scenario_detection.get('scenario_name', 'Fallback') if scenario_detection else 'Fallback',
            "confidence": scenario_detection.get('confidence', 0.3) if scenario_detection else 0.3,
            "weights": {
                "climate": 0.20,
                "places": 0.30,
                "occupancy": 0.40,  # HIGH priority for less crowded
                "events": 0.10
            },
            "min_thresholds": {
                "climate_fitness": 0.3,
                "places_fitness": 0.4,
                "occupancy_fitness": 0.5,
                "events_fitness": 0.2
            },
            "filters": {}
        }
        
        # Basic category detection (fallback)
        if any(word in message_lower for word in ["gastronomía", "gastronomia", "comida", "restaurante"]):
            criteria["category"] = "gastronomía"
        elif any(word in message_lower for word in ["cultura", "histórico", "historia", "museo"]):
            criteria["category"] = "cultura"
        elif any(word in message_lower for word in ["naturaleza", "montaña", "parque"]):
            criteria["category"] = "naturaleza"
        elif any(word in message_lower for word in ["playa", "costa", "mar"]):
            criteria["category"] = "playa"
        elif any(word in message_lower for word in ["compras", "shopping", "tienda"]):
            criteria["category"] = "compras"
        elif any(word in message_lower for word in ["noche", "bar", "nightlife", "disco"]):
            criteria["category"] = "vida nocturna"
        
        # Basic climate preference detection (fallback)
        if any(word in message_lower for word in ["calor", "caliente", "cálido"]):
            criteria["climate_preference"] = "caliente"
        elif any(word in message_lower for word in ["frío", "frio", "fresco"]):
            criteria["climate_preference"] = "frío"
        
        # Basic emphasis on less crowded (fallback)
        if any(word in message_lower for word in ["menos", "poco", "sin multitudes", "tranquilo"]):
            criteria["weights"]["occupancy"] = 0.50
            criteria["weights"]["places"] = 0.25
            criteria["weights"]["climate"] = 0.15
            criteria["weights"]["events"] = 0.10
        
        return criteria
    
    def _get_top_provinces_for_search(self) -> List[str]:
        """Get top provinces for search when none specified"""
        if self.scenario_engine and hasattr(self.scenario_engine, 'available_provinces'):
            # Use top 10 provinces from forecasting engine
            return list(self.scenario_engine.available_provinces)[:10]
        else:
            # Fallback to major Spanish provinces
            return ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Málaga", "Granada", "Toledo", "Salamanca", "Córdoba"]

    def _convert_scenario_to_criteria(self, scenario_detection: Dict) -> Dict[str, Any]:
        """Convert scenario detection result to CombinedScenarioEngine criteria"""
        scenario_id = scenario_detection['scenario_id']
        
        # Base criteria with all required keys for CombinedScenarioEngine
        criteria = {
            "category": "general",
            "climate_preference": "templado",
            "climate": {
                "type": "templado",
                "max_rainfall": 500.0,
                "min_temperature": 15.0,
                "min_weather_score": 0.7
            },
            "places": {
                "category": "general",
                "min_rating": 3.0,
                "min_match_score": 0.5
            },
            "occupancy": {
                "max_occupancy": 70.0,
                "prefer_low_occupancy": True,
                "min_forecast_accuracy": 0.7,
                "preferred_trend": "stable"
            },
            "events": {
                "preferred_types": ["cultural", "tradicional"],
                "min_event_score": 6.0,
                "min_cultural_score": 6.0,
                "max_events": 10
            },
            "weights": {
                "climate": 0.20,
                "places": 0.30,
                "occupancy": 0.40,
                "events": 0.10
            }
        }
        
        # Adjust criteria based on detected scenario
        if scenario_id == 1:  # Lugares con pocos turistas
            criteria["weights"]["occupancy"] = 0.50
            criteria["weights"]["places"] = 0.25
            criteria["weights"]["climate"] = 0.15
            criteria["weights"]["events"] = 0.10
            # Preferir tendencia decreciente para lugares con pocos turistas
            criteria["occupancy"]["preferred_trend"] = "decreasing"
            criteria["occupancy"]["max_occupancy"] = 60.0  # Más restrictivo
            
        elif scenario_id == 2:  # Clima específico
            criteria["weights"]["climate"] = 0.60
            criteria["weights"]["places"] = 0.20
            criteria["weights"]["occupancy"] = 0.15
            criteria["weights"]["events"] = 0.05
            
        elif scenario_id == 3:  # Tipo de lugares específicos
            # Detect category from detection details
            matches = scenario_detection.get('detection_details', {}).get(3, {}).get('matches', [])
            for match in matches:
                if 'gastronomia' in match.lower() or 'comida' in match.lower() or 'restaurante' in match.lower():
                    criteria["category"] = "gastronomía"
                elif 'cultura' in match.lower() or 'museo' in match.lower() or 'historia' in match.lower():
                    criteria["category"] = "cultura"
                elif 'naturaleza' in match.lower() or 'montaña' in match.lower() or 'parque' in match.lower():
                    criteria["category"] = "naturaleza"
            
            criteria["weights"]["places"] = 0.50
            criteria["weights"]["occupancy"] = 0.30
            criteria["weights"]["climate"] = 0.15
            criteria["weights"]["events"] = 0.05
            
        elif scenario_id == 4:  # Tipo de eventos
            criteria["weights"]["events"] = 0.50
            criteria["weights"]["places"] = 0.25
            criteria["weights"]["occupancy"] = 0.15
            criteria["weights"]["climate"] = 0.10
            
        elif scenario_id == 5:  # Clima + lugares combinado
            criteria["weights"]["climate"] = 0.35
            criteria["weights"]["places"] = 0.35
            criteria["weights"]["occupancy"] = 0.20
            criteria["weights"]["events"] = 0.10
        
        return criteria
    
    async def _format_recommendations_response(self, recommendations: List[Dict], criteria: Dict, language: str, sentiment: Dict, scenario_detection: Dict = None) -> str:
        """Format recommendations into user-friendly response"""
        if not recommendations:
            if language == "es":
                return "Lo siento, no encontré recomendaciones que cumplan tus criterios específicos. ¿Podrías ser más específico sobre lo que buscas?"
            else:
                return "Sorry, I couldn't find recommendations that meet your specific criteria. Could you be more specific about what you're looking for?"
        
        response_parts = []
        
        # Enhanced Header with scenario detection info
        category = criteria.get("category", "general")
        scenario_name = criteria.get("scenario_name", "General")
        confidence = criteria.get("confidence", 0.5)
        
        if language == "es":
            response_parts.append(f"🎯 **{scenario_name}: {category.title()}** (lugares menos saturados)")
            response_parts.append(f"📊 *Análisis basado en {len(recommendations)} provincias con datos reales*")
            if confidence > 0.7:
                response_parts.append(f"✅ *Detección de intención: alta confianza ({confidence:.1%})*\n")
            elif confidence > 0.5:
                response_parts.append(f"⚡ *Detección de intención: confianza media ({confidence:.1%})*\n")
            else:
                response_parts.append(f"💡 *Detección de intención: baja confianza - sé más específico ({confidence:.1%})*\n")
        else:
            response_parts.append(f"🎯 **{scenario_name}: {category.title()}** (less crowded places)")
            response_parts.append(f"📊 *Analysis based on {len(recommendations)} provinces with real data*")
            if confidence > 0.7:
                response_parts.append(f"✅ *Intent detection: high confidence ({confidence:.1%})*\n")
            elif confidence > 0.5:
                response_parts.append(f"⚡ *Intent detection: medium confidence ({confidence:.1%})*\n")
            else:
                response_parts.append(f"💡 *Intent detection: low confidence - be more specific ({confidence:.1%})*\n")
        
        # Show top recommendations
        for i, rec in enumerate(recommendations[:3], 1):
            province = rec.get("province", "Unknown")
            score = rec.get("holistic_score", 0)
            
            if language == "es":
                response_parts.append(f"**{i}. {province}** (Puntuación: {score:.2f})")
            else:
                response_parts.append(f"**{i}. {province}** (Score: {score:.2f})")
            
            # Climate info
            climate_fitness = rec.get("climate_fitness", 0)
            if climate_fitness > 0:
                if language == "es":
                    response_parts.append(f"   🌤️ Clima favorable ({climate_fitness:.2f})")
                else:
                    response_parts.append(f"   🌤️ Favorable climate ({climate_fitness:.2f})")
            
            # Places info
            places_fitness = rec.get("places_fitness", 0)
            places_count = rec.get("places_count", 0)
            if places_fitness > 0:
                if language == "es":
                    response_parts.append(f"   🏛️ {places_count} lugares de {category} (calidad: {places_fitness:.2f})")
                else:
                    response_parts.append(f"   🏛️ {places_count} {category} places (quality: {places_fitness:.2f})")
            
            # Occupancy info
            occupancy_fitness = rec.get("occupancy_fitness", 0)
            if occupancy_fitness > 0:
                if language == "es":
                    response_parts.append(f"   📉 Baja ocupación turística ({occupancy_fitness:.2f})")
                else:
                    response_parts.append(f"   📉 Low tourist occupancy ({occupancy_fitness:.2f})")
            
            # Events info
            events_fitness = rec.get("events_fitness", 0)
            if events_fitness > 0:
                if language == "es":
                    response_parts.append(f"   🎭 Eventos culturales ({events_fitness:.2f})")
                else:
                    response_parts.append(f"   🎭 Cultural events ({events_fitness:.2f})")
            
            response_parts.append("")  # Empty line between recommendations
        
        # Add usage tips
        if sentiment.get("sentiment") == "positive":
            if language == "es":
                response_parts.append("✨ ¡Excelente elección! Estos destinos ofrecen experiencias auténticas sin multitudes.")
            else:
                response_parts.append("✨ Excellent choice! These destinations offer authentic experiences without crowds.")
        
        if language == "es":
            response_parts.append("💡 **Tip:** Puedes ser más específico: 'gastronomía en Valencia' o 'cultura sin multitudes'")
        else:
            response_parts.append("💡 **Tip:** You can be more specific: 'gastronomy in Valencia' or 'culture without crowds'")
        
        return "\n".join(response_parts)
    
    def _get_components_used(self) -> Dict[str, bool]:
        """Get status of components used in last request"""
        return {
            "multilingual_system": self.multilingual_system is not None,
            "absa_analyzer": self.absa_analyzer is not None,
            "forecasting_engine": self.forecasting_engine is not None,
            "data_coordinator": self.data_coordinator is not None,
            "scenario_engine": self.scenario_engine is not None,
            "enhanced_scenario_detector": self.scenario_detector is not None,
            "direct_mode": True
        }
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "orchestrator": "operational",
            "mode": "direct_components",
            "components": self._get_components_used(),
            "performance_mode": "optimized"
        }
        
        return status
    
    async def shutdown(self):
        """Clean shutdown of orchestrator"""
        logger.info("🔒 V5 Bot Orchestrator shutdown completed")

# Utility function for bot integration
async def create_v5_orchestrator() -> TUIAgentV5Orchestrator:
    """Factory function to create and initialize V5 orchestrator"""
    orchestrator = TUIAgentV5Orchestrator()
    await orchestrator.initialize()
    return orchestrator