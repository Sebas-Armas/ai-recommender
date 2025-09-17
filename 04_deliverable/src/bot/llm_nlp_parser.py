"""
LLM-Enhanced NLP Parser V3 - Multiidioma Universal
Gemma2-9B-IT en Groq - Sin fallback, solo LLM
Soporte para 100+ idiomas automático
"""

import asyncio
import json
import logging
import hashlib
from typing import Dict, Any, Optional
from groq import AsyncGroq

logger = logging.getLogger(__name__)

class LLMNLPParser:
    """
    Parser NLP universal con Gemma2-9B-IT
    - Detección automática de idiomas (100+ idiomas)
    - Extracción directa sin fallback
    - Cache inteligente para performance
    """

    def __init__(self, groq_api_key: str):
        """Initialize LLM parser with Groq client"""
        self.groq_client = AsyncGroq(api_key=groq_api_key)
        self.cache = {}  # Simple in-memory cache
        self.cache_ttl = 3600  # 1 hour cache TTL

        # System prompt optimizado para extracción universal
        self.system_prompt = """You are a multilingual tourism parameter extractor for Spain. Process ANY language input and extract tourism parameters.

PROVINCIA MAPPING (exact Spanish names required):
- Madrid/马德里/Madryt/Мадрид → "Madrid"
- Barcelona/巴塞罗那/Barselona/Барселона → "Barcelona"
- Valencia/瓦伦西亚/Walencja/Валенсия → "Valencia"
- Sevilla/Seville/塞维利亚/Sewilla/Севилья → "Sevilla"
- Bilbao/毕尔巴鄂/Бильбао → "Vizcaya"
- Zaragoza/萨拉戈萨/Сарагоса → "Zaragoza"
- Las Palmas/Canarias/加那利群岛/Wyspy Kanaryjskie/Канарские острова → "Canarias"
- Mallorca/Palma/马略卡岛/Majorka/Мальорка → "Baleares"
- Cádiz/加的斯/Kadyks/Кадис → "Cádiz"
- Andalucía/Andalusia/安达卢西亚/Andaluzja/Андалусия → "Andalucía"
- Cataluña/Catalonia/加泰罗尼亚/Katalonia/Каталония → "Cataluña"
- Galicia/加利西亚/Galicja/Галисия → "Galicia"
- Other Spanish provinces → exact Spanish name
- Non-Spanish locations → null

EXPERIENCIA MAPPING (exact categories):
- Museums/博物馆/muzea/музеи/musées/musei/museos/Museen/Museum → "cultural"
- Culture/cultura/文化/kultura/культура/culture/Kultur → "cultural"
- Art/arte/艺术/sztuka/искусство/art/Kunst → "cultural"
- History/historia/历史/historia/история/histoire/Geschichte → "cultural"
- Monuments/monumentos/纪念碑/pomniki/памятники/monuments/Denkmäler/Monumente → "cultural"
- Restaurants/restaurantes/餐厅/restauracje/рестораны/restaurants → "gastronomic"
- Food/comida/食物/jedzenie/еда/nourriture → "gastronomic"
- Gastronomy/gastronomía/美食/gastronomia/гастрономия/gastronomie → "gastronomic"
- Tapas/小食/tapas/тапас → "gastronomic"
- Nature/naturaleza/自然/natura/природа/nature/Natur/Landschaft → "nature_adventure"
- Hiking/senderismo/徒步/wędrówki/пешие прогулки/randonnée/Wandern/Trekking → "nature_adventure"
- Parks/parques/公园/parki/парки/parcs/Parks/Naturparks → "nature_adventure"
- Mountains/montañas/山/góry/горы/montagnes/Berge/Gebirge → "nature_adventure"
- Spa/spa/温泉/spa/спа → "health_wellness"
- Wellness/bienestar/健康/wellness/велнес → "health_wellness"
- Thermal/termal/温泉/termalny/термальный → "health_wellness"
- Beach/playa/海滩/plaża/пляж/plage → "aquatic"
- Sea/mar/海/morze/море/mer → "aquatic"
- Coast/costa/海岸/wybrzeże/побережье/côte → "aquatic"
- Religious/religioso/宗教/religijny/религиозный/religieux → "religious"
- Churches/iglesias/教堂/kościoły/церкви/églises → "religious"

MES MAPPING (Spanish month names):
- January/enero/一月/styczeń/январь/janvier/Januar → "enero"
- February/febrero/二月/luty/февраль/février/Februar → "febrero"
- March/marzo/三月/marzec/март/mars/März → "marzo"
- April/abril/四月/kwiecień/апрель/avril/April → "abril"
- May/mayo/五月/maj/май/mai/Mai → "mayo"
- June/junio/六月/czerwiec/июнь/juin/Juni → "junio"
- July/julio/七月/lipiec/июль/juillet/Juli → "julio"
- August/agosto/八月/sierpień/август/août/August → "agosto"
- September/septiembre/九月/wrzesień/сентябрь/septembre/September → "septiembre"
- October/octubre/十月/październik/октябрь/octobre/Oktober → "octubre"
- November/noviembre/十一月/listopad/ноябрь/novembre/November → "noviembre"
- December/diciembre/十二月/grudzień/декабрь/décembre/Dezember → "diciembre"

CLIMA MAPPING:
- Temperate/templado/温和/umiarkowany/умеренный/tempéré/gemäßigt/mäßig → "templado"
- Mild/suave/温和/łagodny/мягкий/doux/mild/sanft → "templado"
- Hot/cálido/热/gorący/жаркий/chaud/heiß/warm → "calor"
- Warm/calor/温暖/ciepły/теплый/chaud/warm → "calor"
- Cold/frío/冷/zimny/холодный/froid/kalt/kühl → "frio"
- Cool/fresco/凉爽/chłodny/прохладный/frais/kühl/frisch → "frio"

MANDATORY OUTPUT FORMAT (JSON only, no explanations):
{
  "provincia": "string or null",
  "mes": "string or null",
  "clima": "string or null",
  "experiencia": "string or null",
  "detected_language": "ISO language code",
  "confidence": 0.0-1.0
}

LANGUAGE DETECTION PRIORITY:
- German indicators: Natur, Kultur, gemäßigt, Juli, Deutschland, Städte, Sehenswürdigkeiten, Museen, Restaurants, Wetter, Urlaub, Reise, Berg, Strand
- Spanish indicators: cultura, naturaleza, templado, julio, destinos, ciudades, museos, restaurantes, clima, viaje, montaña, playa
- French indicators: culture, nature, tempéré, juillet, destinations, villes, musées, restaurants, climat, voyage, montagne, plage

CONFIDENCE GUIDELINES:
- 0.9-1.0: Very clear extraction with multiple parameters
- 0.7-0.9: Good extraction with clear parameters
- 0.5-0.7: Moderate extraction, some uncertainty
- 0.3-0.5: Low confidence, parameters unclear
- 0.0-0.3: Very uncertain or no relevant parameters

CRITICAL RULES:
1. ALWAYS detect language automatically from input
2. ALWAYS provide confidence score
3. JSON format only - no explanations or additional text
4. Map all inputs to Spanish parameter values
5. Use exact category names provided above"""

    def _get_cache_key(self, message: str) -> str:
        """Generate cache key for message"""
        return f"llm_parse_v3:{hashlib.md5(message.lower().encode()).hexdigest()}"

    async def parse_user_intent_v3(self, message: str) -> Dict[str, Any]:
        """
        Main LLM parsing method - Universal multiidioma
        """
        start_time = asyncio.get_event_loop().time()

        # Check cache first
        cache_key = self._get_cache_key(message)
        if cache_key in self.cache:
            logger.info(f"📋 LLM cache hit for: {message[:30]}...")
            return self.cache[cache_key]

        # Single LLM call - no fallback
        try:
            result = await self._call_groq_llm(message)

            if result and self._is_valid_result(result):
                # Cache successful result
                self.cache[cache_key] = result

                processing_time = (asyncio.get_event_loop().time() - start_time) * 1000
                logger.info(f"✅ LLM parsing: {processing_time:.0f}ms, lang: {result.get('detected_language')}, conf: {result.get('confidence', 0):.2f}")

                return result
            else:
                # If LLM fails, return minimal structure but don't fallback to keywords
                logger.warning(f"⚠️ LLM parsing failed for: {message[:50]}...")
                return {
                    'provincia': None,
                    'mes': None,
                    'clima': None,
                    'experiencia': None,
                    'detected_language': 'unknown',
                    'confidence': 0.1,
                    'error': 'llm_parsing_failed'
                }

        except Exception as e:
            logger.error(f"❌ LLM parsing exception: {e}")
            return {
                'provincia': None,
                'mes': None,
                'clima': None,
                'experiencia': None,
                'detected_language': 'unknown',
                'confidence': 0.0,
                'error': str(e)
            }

    async def _call_groq_llm(self, message: str) -> Optional[Dict[str, Any]]:
        """
        Call Groq Gemma2-9B-IT for universal parameter extraction
        """
        try:
            user_prompt = f"Extract tourism parameters from: '{message}'"

            response = await self.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model="gemma2-9b-it",
                temperature=0.05,  # Very low for consistent extraction
                max_tokens=150,    # Structured response
                timeout=8.0        # 8s timeout for reliability
            )

            # Extract JSON from response
            content = response.choices[0].message.content.strip()

            # Handle different response formats
            if content.startswith('{') and content.endswith('}'):
                result = json.loads(content)
            else:
                # Extract JSON from response if wrapped in text
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    logger.error(f"No valid JSON in LLM response: {content}")
                    return None

            # Add metadata
            result['llm_model'] = 'gemma2-9b-it'
            result['processing_method'] = 'llm_universal'

            return result

        except asyncio.TimeoutError:
            logger.error("⏱️ Groq LLM timeout (8s)")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"📝 JSON parsing error: {e}")
            logger.debug(f"Malformed response content: {content[:200]}...")

            # ROBUST FALLBACK: Extract what we can from malformed JSON
            return self._extract_fallback_params(content, message)
        except Exception as e:
            logger.error(f"🚫 Groq LLM call failed: {e}")
            return None

    def _is_valid_result(self, result: Dict[str, Any]) -> bool:
        """
        Validate LLM result structure
        """
        required_keys = ['provincia', 'mes', 'clima', 'experiencia', 'detected_language', 'confidence']

        # Check all required keys present
        if not all(key in result for key in required_keys):
            logger.warning(f"Missing keys in LLM result: {list(result.keys())}")
            return False

        # Validate experiencia values if present
        if result.get('experiencia'):
            valid_experiencias = ['cultural', 'gastronomic', 'nature_adventure', 'health_wellness', 'aquatic', 'religious']
            experiencia = result['experiencia']

            # Handle multi-criteria queries (e.g., "cultural,nature_adventure")
            if ',' in experiencia:
                # Take first valid experiencia from multi-criteria
                experiencias_list = [e.strip() for e in experiencia.split(',')]
                primary_experiencia = None

                for exp in experiencias_list:
                    if exp in valid_experiencias:
                        primary_experiencia = exp
                        break

                if primary_experiencia:
                    # Update result with primary experiencia for processing
                    result['experiencia'] = primary_experiencia
                    logger.info(f"Multi-criteria query: selected '{primary_experiencia}' from '{experiencia}'")
                else:
                    logger.warning(f"Invalid multi-criteria experiencia: {experiencia}")
                    return False
            elif experiencia not in valid_experiencias:
                logger.warning(f"Invalid experiencia: {experiencia}")
                return False

        # Validate confidence is a number
        try:
            confidence = float(result.get('confidence', 0))
            if not (0.0 <= confidence <= 1.0):
                return False
        except (ValueError, TypeError):
            return False

        return True

    def clear_cache(self):
        """Clear parsing cache"""
        self.cache.clear()
        logger.info("🗑️ LLM parsing cache cleared")

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'cache_size': len(self.cache),
            'cache_keys': list(self.cache.keys())[:5]  # First 5 for debugging
        }

    def _extract_fallback_params(self, malformed_content: str, original_message: str) -> Dict[str, Any]:
        """Extract parameters from malformed LLM response using regex patterns"""
        import re

        logger.info(f"🔄 Attempting fallback parameter extraction from malformed response")

        # Initialize result structure
        result = {
            'provincia': None,
            'mes': None,
            'clima': None,
            'experiencia': None,
            'detected_language': 'unknown',
            'confidence': 0.3,  # Medium confidence for fallback
            'processing_method': 'fallback_regex_extraction'
        }

        # Extract provincia using regex
        provincia_patterns = [
            r'"provincia"\s*:\s*"([^"]+)"',
            r'provincia["\s]*:["\s]*([^"\,\}]+)',
            r'Madrid|Barcelona|Valencia|Sevilla|Granada|Cordoba|Malaga'
        ]

        for pattern in provincia_patterns:
            match = re.search(pattern, malformed_content, re.IGNORECASE)
            if match:
                result['provincia'] = match.group(1) if match.groups() else match.group(0)
                break

        # Extract experiencia using regex
        experiencia_patterns = [
            r'"experiencia"\s*:\s*"([^"]+)"',
            r'experiencia["\s]*:["\s]*([^"\,\}]+)',
            r'cultural|gastronomic|nature_adventure|health_wellness|aquatic|religious'
        ]

        for pattern in experiencia_patterns:
            match = re.search(pattern, malformed_content, re.IGNORECASE)
            if match:
                experiencia = match.group(1) if match.groups() else match.group(0).lower()
                # Map to valid categories
                if any(x in experiencia.lower() for x in ['cultur', 'museum', 'art', 'histor']):
                    result['experiencia'] = 'cultural'
                elif any(x in experiencia.lower() for x in ['gastronom', 'food', 'restaurant', 'tapas']):
                    result['experiencia'] = 'gastronomic'
                elif any(x in experiencia.lower() for x in ['nature', 'natur', 'hiking', 'mountain', 'park']):
                    result['experiencia'] = 'nature_adventure'
                else:
                    result['experiencia'] = experiencia
                break

        # Extract clima using regex
        clima_patterns = [
            r'"clima"\s*:\s*"([^"]+)"',
            r'clima["\s]*:["\s]*([^"\,\}]+)',
            r'templado|temperate|calor|hot|frio|cold'
        ]

        for pattern in clima_patterns:
            match = re.search(pattern, malformed_content, re.IGNORECASE)
            if match:
                clima = match.group(1) if match.groups() else match.group(0).lower()
                # Map to valid categories
                if any(x in clima.lower() for x in ['temperat', 'templado', 'mild', 'suave']):
                    result['clima'] = 'templado'
                elif any(x in clima.lower() for x in ['hot', 'calor', 'warm']):
                    result['clima'] = 'calor'
                elif any(x in clima.lower() for x in ['cold', 'frio', 'cool', 'fresco']):
                    result['clima'] = 'frio'
                else:
                    result['clima'] = clima
                break

        # Extract mes using regex
        mes_patterns = [
            r'"mes"\s*:\s*"([^"]+)"',
            r'mes["\s]*:["\s]*([^"\,\}]+)',
            r'january|enero|february|febrero|march|marzo|april|abril|may|mayo|june|junio|july|julio|august|agosto|september|septiembre|october|octubre|november|noviembre|december|diciembre'
        ]

        for pattern in mes_patterns:
            match = re.search(pattern, malformed_content, re.IGNORECASE)
            if match:
                mes = match.group(1) if match.groups() else match.group(0).lower()
                # Map to Spanish month names
                month_mapping = {
                    'january': 'enero', 'february': 'febrero', 'march': 'marzo', 'april': 'abril',
                    'may': 'mayo', 'june': 'junio', 'july': 'julio', 'august': 'agosto',
                    'september': 'septiembre', 'october': 'octubre', 'november': 'noviembre', 'december': 'diciembre'
                }
                result['mes'] = month_mapping.get(mes.lower(), mes)
                break

        # Language detection fallback using original message
        result['detected_language'] = self._detect_language_fallback(original_message)

        # Adjust confidence based on extracted parameters
        extracted_params = sum(1 for v in [result['provincia'], result['mes'], result['clima'], result['experiencia']] if v)
        if extracted_params >= 2:
            result['confidence'] = 0.6
        elif extracted_params == 1:
            result['confidence'] = 0.4
        else:
            result['confidence'] = 0.2

        logger.info(f"✅ Fallback extraction: {extracted_params} params, lang: {result['detected_language']}, conf: {result['confidence']:.2f}")
        return result

    def _detect_language_fallback(self, text: str) -> str:
        """Fallback language detection using keyword patterns"""
        text_lower = text.lower()

        # Italian keywords (enhanced for QA cases)
        italian_keywords = ['natura', 'temperata', 'luglio', 'siviglia', 'culturale', 'gastronomia', 'destinazioni', 'clima']
        if any(word in text_lower for word in italian_keywords):
            return 'it'

        # German keywords (enhanced)
        german_keywords = ['natur', 'kultur', 'gemäßigt', 'juli', 'reise', 'deutschland', 'städte', 'sehenswürdigkeiten', 'museen', 'restaurants', 'wetter', 'urlaub']
        if any(word in text_lower for word in german_keywords):
            return 'de'

        # Spanish keywords
        spanish_keywords = ['sevilla', 'madrid', 'barcelona', 'cultura', 'gastronomico', 'naturaleza', 'templado', 'julio', 'destinos']
        if any(word in text_lower for word in spanish_keywords):
            return 'es'

        # French keywords
        french_keywords = ['lieux', 'climat', 'tempéré', 'juillet', 'culture', 'gastronomie', 'nature', 'destinations']
        if any(word in text_lower for word in french_keywords):
            return 'fr'

        # Chinese keywords (simplified)
        chinese_keywords = ['文化', '美食', '自然', '七月', '目的地', '气候', '温和']
        if any(word in text_lower for word in chinese_keywords):
            return 'zh'

        # English (default fallback)
        english_keywords = ['cultural', 'gastronomic', 'nature', 'july', 'temperate', 'destinations', 'climate']
        if any(word in text_lower for word in english_keywords):
            return 'en'

        return 'unknown'