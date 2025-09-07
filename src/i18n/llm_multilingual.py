#!/usr/bin/env python3
"""
Sistema Multiidioma LLM para TUI Agent v3.1.0
Aprovecha Google Gemini para soporte universal de idiomas (50+ idiomas)
Especializado en turismo de España con todas las provincias
"""

import os
import logging
from typing import Dict, Optional, Tuple, List, Any
import google.generativeai as genai
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

class LLMMultilingualSystem:
    """
    Sistema multiidioma que usa Google Gemini para:
    - Detectar idioma automáticamente (50+ idiomas)
    - Traducir respuestas al idioma del usuario
    - Mantener contexto turístico de España
    - Reconocer provincias en cualquier idioma
    """
    
    # Idiomas principales con soporte completo
    PRIMARY_LANGUAGES = [
        "es", "en", "fr", "de", "it", "pt", "ru", "zh", "ja", "ko", 
        "ar", "hi", "th", "vi", "tr", "pl", "nl", "sv", "da", "no"
    ]
    
    # Mapeo de códigos de idioma a nombres
    LANGUAGE_NAMES = {
        "es": "Español", "en": "English", "fr": "Français", "de": "Deutsch",
        "it": "Italiano", "pt": "Português", "ru": "Русский", "zh": "中文",
        "ja": "日本語", "ko": "한국어", "ar": "العربية", "hi": "हिन्दी",
        "th": "ไทย", "vi": "Tiếng Việt", "tr": "Türkçe", "pl": "Polski",
        "nl": "Nederlands", "sv": "Svenska", "da": "Dansk", "no": "Norsk"
    }
    
    def __init__(self):
        """Inicializar sistema multiidioma LLM"""
        # Cargar configuración
        load_dotenv()
        
        # Configurar Gemini
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key or self.gemini_api_key == "your_gemini_api_key_here":
            logger.warning("GEMINI_API_KEY no configurada - sistema multiidioma en modo simulación")
            self.gemini_available = False
        else:
            genai.configure(api_key=self.gemini_api_key)
            self.gemini_available = True
        
        # Configurar modelo
        if self.gemini_available:
            self.model = genai.GenerativeModel("gemini-1.5-flash-latest")
        
        # Prompts del sistema
        self.system_prompts = {
            "detect_language": """
Analiza el siguiente texto y detecta el idioma. Responde SOLO con el código ISO 639-1 del idioma (ej: es, en, fr, de, it, pt, ru, zh, ja, ko, ar, hi, etc.).

Si no puedes determinar el idioma con certeza, responde 'es' (español por defecto).

Texto a analizar: "{text}"

Respuesta (solo código de idioma):""",
            
            "translate_response": """
Eres un asistente turístico especializado en España. Traduce la siguiente respuesta del español al idioma solicitado, manteniendo:

1. Nombres de provincias españolas en su forma original (Madrid, Barcelona, Sevilla, etc.)
2. Nombres de lugares históricos y monumentos en su forma original
3. Términos gastronómicos típicos españoles (paella, tapas, jamón, etc.)
4. Contexto cultural y turístico apropiado para el idioma destino

Idioma destino: {target_language} ({language_name})
Texto a traducir: "{text}"

Traducción:""",
            
            "detect_provinces_multilingual": """
Eres un experto en geografía española. Analiza el siguiente texto en cualquier idioma y identifica las provincias españolas mencionadas.

IMPORTANTE: Reconoce nombres de provincias en cualquier idioma:
- Español: Madrid, Barcelona, Sevilla, Canarias, etc.
- Inglés: Madrid, Barcelona, Seville, Canary Islands, etc.  
- Francés: Madrid, Barcelone, Séville, Canaries, etc.
- Alemán: Madrid, Barcelona, Sevilla, Kanarische Inseln, etc.
- Y otros idiomas...

Responde con una lista de códigos ISO de provincia (ES-M, ES-B, ES-SE, ES-TF, ES-GC, etc.) separados por comas.
Si no encuentras provincias, responde "NONE".

Texto a analizar: "{text}"

Códigos de provincia encontrados:"""
        }
    
    def detect_language(self, text: str) -> Dict[str, Any]:
        """
        Detectar idioma usando Gemini
        
        Args:
            text: Texto a analizar
            
        Returns:
            Dict con 'language' y 'confidence'
        """
        if not text or len(text.strip()) < 2:
            return {"language": "es", "confidence": 0.0}
        
        if not self.gemini_available:
            lang, conf = self._detect_language_fallback(text)
            return {"language": lang, "confidence": conf}
        
        try:
            prompt = self.system_prompts["detect_language"].format(text=text)
            response = self.model.generate_content(prompt)
            
            detected_lang = response.text.strip().lower()
            
            # Validar que sea un código de idioma válido
            if len(detected_lang) == 2 and detected_lang.isalpha():
                confidence = 0.9  # Alta confianza con LLM
                logger.info(f"Idioma detectado por LLM: {detected_lang}")
                return {"language": detected_lang, "confidence": confidence}
            else:
                logger.warning(f"Respuesta LLM inválida para detección: {detected_lang}")
                return {"language": "es", "confidence": 0.5}
                
        except Exception as e:
            logger.error(f"Error detectando idioma con LLM: {e}")
            lang, conf = self._detect_language_fallback(text)
            return {"language": lang, "confidence": conf}
    
    def _detect_language_fallback(self, text: str) -> Tuple[str, float]:
        """Sistema de fallback para detección de idioma"""
        text_lower = text.lower()
        
        # Detección simple por palabras clave
        if any(word in text_lower for word in ["the", "and", "or", "but", "with", "from"]):
            return "en", 0.7
        elif any(word in text_lower for word in ["le", "la", "les", "de", "du", "avec", "pour"]):
            return "fr", 0.7
        elif any(word in text_lower for word in ["der", "die", "das", "und", "oder", "mit", "von"]):
            return "de", 0.7
        elif any(word in text_lower for word in ["il", "la", "le", "di", "del", "con", "per"]):
            return "it", 0.7
        else:
            return "es", 0.6  # Default español
    
    def translate_to_language(self, text: str, target_language: str) -> str:
        """
        Traducir texto al idioma objetivo usando Gemini
        
        Args:
            text: Texto a traducir (en español)
            target_language: Código de idioma destino
            
        Returns:
            Texto traducido
        """
        # Si el idioma destino es español, no traducir
        if target_language == "es":
            return text
        
        if not self.gemini_available:
            return f"[{target_language.upper()}] {text}"  # Fallback
        
        try:
            language_name = self.LANGUAGE_NAMES.get(target_language, target_language)
            prompt = self.system_prompts["translate_response"].format(
                target_language=target_language,
                language_name=language_name,
                text=text
            )
            
            response = self.model.generate_content(prompt)
            translated_text = response.text.strip()
            
            logger.info(f"Texto traducido a {target_language}: {len(translated_text)} caracteres")
            return translated_text
            
        except Exception as e:
            logger.error(f"Error traduciendo a {target_language}: {e}")
            return f"[{target_language.upper()}] {text}"  # Fallback
    
    def detect_provinces_multilingual(self, text: str) -> List[str]:
        """
        Detectar provincias españolas en texto multiidioma usando Gemini
        
        Args:
            text: Texto en cualquier idioma
            
        Returns:
            Lista de códigos de provincia (ej: ['ES-M', 'ES-B'])
        """
        if not text or len(text.strip()) < 2:
            return []
        
        if not self.gemini_available:
            return self._detect_provinces_fallback(text)
        
        try:
            prompt = self.system_prompts["detect_provinces_multilingual"].format(text=text)
            response = self.model.generate_content(prompt)
            
            result = response.text.strip()
            
            if result == "NONE":
                return []
            
            # Parsear códigos de provincia
            province_codes = []
            for code in result.split(","):
                code = code.strip().upper()
                if code.startswith("ES-") and len(code) >= 4:
                    province_codes.append(code)
            
            logger.info(f"Provincias detectadas por LLM: {province_codes}")
            return province_codes
            
        except Exception as e:
            logger.error(f"Error detectando provincias con LLM: {e}")
            return self._detect_provinces_fallback(text)
    
    def _detect_provinces_fallback(self, text: str) -> List[str]:
        """Sistema de fallback para detección de provincias"""
        # Mapeo básico de nombres a códigos
        province_mapping = {
            "madrid": "ES-M", "barcelona": "ES-B", "sevilla": "ES-SE", "seville": "ES-SE",
            "valencia": "ES-V", "málaga": "ES-MA", "malaga": "ES-MA", "bilbao": "ES-BI",
            "canarias": ["ES-TF", "ES-GC"], "canary": ["ES-TF", "ES-GC"], "canaries": ["ES-TF", "ES-GC"],
            "tenerife": "ES-TF", "gran canaria": "ES-GC", "mallorca": "ES-PM", "palma": "ES-PM",
            "ibiza": "ES-PM", "menorca": "ES-PM"
        }
        
        text_lower = text.lower()
        found_codes = []
        
        for name, codes in province_mapping.items():
            if name in text_lower:
                if isinstance(codes, list):
                    found_codes.extend(codes)
                else:
                    found_codes.append(codes)
        
        return list(set(found_codes))  # Eliminar duplicados
    
    def get_supported_languages(self) -> List[str]:
        """Obtener lista de idiomas soportados"""
        if self.gemini_available:
            # Con Gemini, soportamos muchos más idiomas
            return list(self.LANGUAGE_NAMES.keys())
        else:
            # Sin Gemini, solo los básicos
            return ["es", "en", "fr", "de", "it"]
    
    def is_language_supported(self, language_code: str) -> bool:
        """Verificar si un idioma está soportado"""
        return language_code in self.get_supported_languages()
    
    def detect_provinces_any_language(self, text: str) -> List[str]:
        """Detectar provincias en cualquier idioma usando LLM (método de instancia)"""
        return self.detect_provinces_multilingual(text)
    
    def translate_text(self, text: str, target_lang: str = 'es', context: str = 'tourism') -> str:
        """Traducir texto usando LLM (método de instancia)"""
        return self.translate_to_language(text, target_lang)


# Instancia global del sistema multiidioma
_global_multilingual_system = None

def get_multilingual_system() -> LLMMultilingualSystem:
    """Obtener instancia global del sistema multiidioma"""
    global _global_multilingual_system
    if _global_multilingual_system is None:
        _global_multilingual_system = LLMMultilingualSystem()
    return _global_multilingual_system

# Funciones de conveniencia
def detect_language(text: str) -> Dict[str, Any]:
    """Detectar idioma usando el sistema LLM"""
    system = get_multilingual_system()
    return system.detect_language(text)

def translate_text(text: str, target_language: str) -> str:
    """Traducir texto usando el sistema LLM"""
    system = get_multilingual_system()
    return system.translate_to_language(text, target_language)

def detect_provinces_any_language(text: str) -> List[str]:
    """Detectar provincias en cualquier idioma usando LLM"""
    system = get_multilingual_system()
    return system.detect_provinces_multilingual(text)