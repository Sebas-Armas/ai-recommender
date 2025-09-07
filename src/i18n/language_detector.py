#!/usr/bin/env python3
"""
Detector de idioma para TUI Agent v3.1.0
Detecta automáticamente el idioma del usuario (ES/EN/FR)
"""

import re
import logging
from typing import Dict, Optional, Tuple
from collections import Counter

logger = logging.getLogger(__name__)

class LanguageDetector:
    """
    Detector de idioma universal usando Google Gemini
    Soporta todos los idiomas que maneja el LLM (50+ idiomas)
    Optimizado para contexto turístico de España
    """
    
    # Palabras clave por idioma (contexto turístico)
    LANGUAGE_KEYWORDS = {
        "es": {
            # Palabras comunes españolas
            "common": ["el", "la", "de", "en", "a", "un", "es", "se", "no", "te", "lo", "le", "da", "su", "por", "son", "con", "para", "una", "del", "todo", "está", "le", "ha", "me", "si", "sin", "sobre", "este", "ya", "entre", "cuando", "todo", "esta", "ser", "son", "dos", "también", "fue", "había", "muy", "hasta", "desde", "está", "estoy", "tiene", "más"],
            # Turismo en español
            "tourism": ["viaje", "turismo", "hotel", "restaurante", "museo", "playa", "montaña", "ciudad", "pueblo", "vacaciones", "cultura", "historia", "gastronomía", "aventura", "naturaleza", "ocio", "experiencia", "actividad", "visita", "excursión", "patrimonio", "flamenco", "tapas", "paella", "fiesta", "siesta", "corrida", "catedral", "palacio", "castillo", "parque", "mercado", "compras", "artesanía"],
            # Provincias y lugares españoles
            "places": ["madrid", "barcelona", "sevilla", "valencia", "málaga", "bilbao", "murcia", "palma", "zaragoza", "córdoba", "granada", "cádiz", "toledo", "salamanca", "burgos", "león", "oviedo", "pamplona", "vitoria", "logroño", "santander", "canarias", "baleares", "cataluña", "andalucía", "valencia", "galicia", "asturias", "cantabria", "rioja", "navarra", "aragón", "extremadura", "castilla", "murcia", "ceuta", "melilla"]
        },
        
        "en": {
            # Palabras comunes inglesas
            "common": ["the", "be", "to", "of", "and", "a", "in", "that", "have", "i", "it", "for", "not", "on", "with", "he", "as", "you", "do", "at", "this", "but", "his", "by", "from", "they", "she", "or", "an", "will", "my", "one", "all", "would", "there", "their", "what", "so", "up", "out", "if", "about", "who", "get", "which", "go", "me", "when", "make", "can", "like", "time", "no", "just", "him", "know", "take", "people", "into", "year", "your", "good", "some", "could", "them", "see", "other", "than", "then", "now", "look", "only", "come", "its", "over", "think", "also", "back", "after", "use", "two", "how", "our", "work", "first", "well", "way", "even", "new", "want", "because", "any", "these", "give", "day", "most", "us"],
            # Turismo en inglés
            "tourism": ["travel", "tourism", "hotel", "restaurant", "museum", "beach", "mountain", "city", "town", "vacation", "holiday", "culture", "history", "food", "adventure", "nature", "leisure", "experience", "activity", "visit", "trip", "heritage", "sightseeing", "tour", "guide", "attraction", "monument", "cathedral", "palace", "castle", "park", "market", "shopping", "craft"],
            # España en inglés
            "places": ["spain", "spanish", "madrid", "barcelona", "seville", "valencia", "malaga", "bilbao", "murcia", "palma", "zaragoza", "cordoba", "granada", "cadiz", "toledo", "salamanca", "burgos", "leon", "oviedo", "pamplona", "vitoria", "logroño", "santander", "canary", "balearic", "catalonia", "andalusia", "galicia", "asturias", "cantabria", "rioja", "navarre", "aragon", "extremadura", "castile", "ceuta", "melilla"]
        },
        
        "fr": {
            # Palabras comunes francesas
            "common": ["le", "de", "un", "à", "être", "et", "en", "avoir", "que", "pour", "dans", "ce", "il", "une", "sur", "avec", "ne", "se", "pas", "tout", "plus", "par", "grand", "mais", "si", "ou", "son", "du", "comme", "dire", "lui", "nous", "vous", "elle", "la", "les", "des", "au", "aux", "mes", "tes", "ses", "nos", "vos", "leurs", "cette", "ces", "celui", "celle", "ceux", "celles", "dont", "très", "bien", "encore", "peu", "beaucoup", "trop", "assez", "hier", "aujourd", "demain"],
            # Turismo en francés
            "tourism": ["voyage", "tourisme", "hôtel", "restaurant", "musée", "plage", "montagne", "ville", "village", "vacances", "culture", "histoire", "gastronomie", "aventure", "nature", "loisir", "expérience", "activité", "visite", "excursion", "patrimoine", "cathédrale", "palais", "château", "parc", "marché", "shopping", "artisanat"],
            # España en francés
            "places": ["espagne", "espagnol", "madrid", "barcelone", "séville", "valence", "malaga", "bilbao", "murcie", "palma", "saragosse", "cordoue", "grenade", "cadix", "tolède", "salamanque", "burgos", "leon", "oviedo", "pampelune", "vitoria", "logroño", "santander", "canaries", "baléares", "catalogne", "andalousie", "galice", "asturies", "cantabrie", "rioja", "navarre", "aragon", "estrémadure", "castille", "ceuta", "melilla"]
        }
    }
    
    # Patrones específicos por idioma
    LANGUAGE_PATTERNS = {
        "es": [
            r'\b(ñ|á|é|í|ó|ú)\b',  # Acentos españoles
            r'\b(que|para|con|por|desde|hasta)\b',  # Preposiciones
            r'\b(busco|quiero|necesito|me gusta)\b',  # Verbos comunes
            r'\b(en españa|de españa|español)\b'  # Referencias a España
        ],
        "en": [
            r'\b(the|and|or|but|if|when|where)\b',  # Artículos y conjunciones
            r'\b(looking|want|need|like|love)\b',  # Verbos comunes
            r'\b(in spain|to spain|spanish)\b'  # Referencias a España
        ],
        "fr": [
            r'\b(ç|à|è|é|ê|ë|î|ï|ô|ù|û|ü)\b',  # Acentos franceses
            r'\b(avec|dans|pour|par|depuis|jusqu)\b',  # Preposiciones
            r'\b(cherche|veux|besoin|aime)\b',  # Verbos comunes
            r'\b(en espagne|à espagne|espagnol)\b'  # Referencias a España
        ]
    }
    
    def __init__(self):
        """Inicializar detector de idioma"""
        self.compiled_patterns = {}
        for lang, patterns in self.LANGUAGE_PATTERNS.items():
            self.compiled_patterns[lang] = [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
    
    def detect_language(self, text: str) -> Tuple[str, float]:
        """
        Detectar idioma de un texto
        
        Args:
            text: Texto a analizar
            
        Returns:
            Tupla (idioma_detectado, confianza)
        """
        if not text or len(text.strip()) < 3:
            return "es", 0.0  # Default español
        
        text_lower = text.lower()
        scores = {"es": 0.0, "en": 0.0, "fr": 0.0}
        
        # 1. Análisis por palabras clave
        words = re.findall(r'\b\w+\b', text_lower)
        total_words = len(words)
        
        if total_words == 0:
            return "es", 0.0
        
        for lang, categories in self.LANGUAGE_KEYWORDS.items():
            matches = 0
            for category, keywords in categories.items():
                for word in words:
                    if word in keywords:
                        # Peso diferente por categoría
                        weight = {"common": 1.0, "tourism": 2.0, "places": 3.0}.get(category, 1.0)
                        matches += weight
            
            scores[lang] += matches / total_words
        
        # 2. Análisis por patrones
        for lang, patterns in self.compiled_patterns.items():
            pattern_matches = 0
            for pattern in patterns:
                pattern_matches += len(pattern.findall(text_lower))
            
            # Normalizar por longitud del texto
            scores[lang] += pattern_matches / max(len(text_lower), 1) * 10
        
        # 3. Determinar idioma con mayor puntuación
        if all(score == 0 for score in scores.values()):
            return "es", 0.0  # Default español si no hay coincidencias
        
        detected_lang = max(scores, key=scores.get)
        confidence = scores[detected_lang] / (sum(scores.values()) + 0.001)  # Evitar división por 0
        
        # Ajustar confianza
        confidence = min(confidence, 1.0)
        
        logger.info(f"Idioma detectado: {detected_lang} (confianza: {confidence:.2f}) - Scores: {scores}")
        
        return detected_lang, confidence
    
    def detect_language_simple(self, text: str) -> str:
        """
        Detectar idioma de forma simple (solo el idioma)
        
        Args:
            text: Texto a analizar
            
        Returns:
            Código de idioma detectado
        """
        language, _ = self.detect_language(text)
        return language


# Instancia global del detector
_global_detector = None

def detect_language(text: str) -> Tuple[str, float]:
    """
    Detectar idioma usando instancia global
    
    Args:
        text: Texto a analizar
        
    Returns:
        Tupla (idioma, confianza)
    """
    global _global_detector
    if _global_detector is None:
        _global_detector = LanguageDetector()
    return _global_detector.detect_language(text)

def detect_language_simple(text: str) -> str:
    """
    Detectar idioma simple usando instancia global
    
    Args:
        text: Texto a analizar
        
    Returns:
        Código de idioma
    """
    language, _ = detect_language(text)
    return language