#!/usr/bin/env python3
"""
HybridTranslator - Sistema híbrido de traducción para TUI Agent v4.0
Combina Gemini API (primary) con Helsinki-NLP (fallback) + Template responses (basic)
Optimizado para 8GB RAM sin GPU
"""

import os
import time
import logging
from typing import Dict, Optional, Any, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import gc

# Gemini API
import google.generativeai as genai
from dotenv import load_dotenv

# HuggingFace transformers
from transformers import pipeline
import torch

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TranslationResult:
    """Resultado de traducción"""
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    confidence: float
    source: str  # 'gemini', 'helsinki', 'template'
    processing_time_ms: float
    model_name: Optional[str] = None


class TemplateResponseSystem:
    """Sistema de respuestas template multiidioma para fallback final"""
    
    def __init__(self):
        # Respuestas template básicas para turismo español
        self.templates = {
            "en": {
                "welcome": "Welcome to Spain! How can I help you with your trip?",
                "madrid_info": "Madrid is the capital of Spain with many museums and restaurants.",
                "barcelona_info": "Barcelona is famous for its architecture, beaches and culture.",
                "sevilla_info": "Sevilla is known for its flamenco, cathedral and historic center.",
                "valencia_info": "Valencia offers beaches, paella and the City of Arts and Sciences.",
                "bilbao_info": "Bilbao has the Guggenheim Museum and excellent gastronomy.",
                "error": "I'm sorry, I couldn't process your request. Please try in Spanish.",
                "general_help": "I can help you find hotels, restaurants and attractions in Spain.",
                "goodbye": "Thank you for visiting Spain! Have a great trip!"
            },
            "fr": {
                "welcome": "Bienvenue en Espagne! Comment puis-je vous aider avec votre voyage?",
                "madrid_info": "Madrid est la capitale de l'Espagne avec de nombreux musées et restaurants.",
                "barcelona_info": "Barcelone est célèbre pour son architecture, ses plages et sa culture.",
                "sevilla_info": "Séville est connue pour le flamenco, sa cathédrale et son centre historique.",
                "valencia_info": "Valence offre des plages, la paella et la Cité des Arts et des Sciences.",
                "bilbao_info": "Bilbao a le musée Guggenheim et une excellente gastronomie.",
                "error": "Désolé, je n'ai pas pu traiter votre demande. Essayez en espagnol.",
                "general_help": "Je peux vous aider à trouver hôtels, restaurants et attractions en Espagne.",
                "goodbye": "Merci de visiter l'Espagne! Bon voyage!"
            },
            "de": {
                "welcome": "Willkommen in Spanien! Wie kann ich Ihnen bei Ihrer Reise helfen?",
                "madrid_info": "Madrid ist Spaniens Hauptstadt mit vielen Museen und Restaurants.",
                "barcelona_info": "Barcelona ist berühmt für Architektur, Strände und Kultur.",
                "sevilla_info": "Sevilla ist bekannt für Flamenco, Kathedrale und historisches Zentrum.",
                "valencia_info": "Valencia bietet Strände, Paella und die Stadt der Künste und Wissenschaften.",
                "bilbao_info": "Bilbao hat das Guggenheim Museum und ausgezeichnete Gastronomie.",
                "error": "Entschuldigung, ich konnte Ihre Anfrage nicht bearbeiten. Versuchen Sie es auf Spanisch.",
                "general_help": "Ich kann Ihnen helfen, Hotels, Restaurants und Sehenswürdigkeiten in Spanien zu finden.",
                "goodbye": "Danke für Ihren Besuch in Spanien! Gute Reise!"
            },
            "it": {
                "welcome": "Benvenuto in Spagna! Come posso aiutarti con il tuo viaggio?",
                "madrid_info": "Madrid è la capitale della Spagna con molti musei e ristoranti.",
                "barcelona_info": "Barcellona è famosa per architettura, spiagge e cultura.",
                "sevilla_info": "Siviglia è conosciuta per il flamenco, cattedrale e centro storico.",
                "valencia_info": "Valencia offre spiagge, paella e la Città delle Arti e delle Scienze.",
                "bilbao_info": "Bilbao ha il Museo Guggenheim e ottima gastronomia.",
                "error": "Mi dispiace, non ho potuto elaborare la tua richiesta. Prova in spagnolo.",
                "general_help": "Posso aiutarti a trovare hotel, ristoranti e attrazioni in Spagna.",
                "goodbye": "Grazie per aver visitato la Spagna! Buon viaggio!"
            },
            "pt": {
                "welcome": "Bem-vindo à Espanha! Como posso ajudá-lo com sua viagem?",
                "madrid_info": "Madrid é a capital da Espanha com muitos museus e restaurantes.",
                "barcelona_info": "Barcelona é famosa por sua arquitetura, praias e cultura.",
                "sevilla_info": "Sevilha é conhecida pelo flamenco, catedral e centro histórico.",
                "valencia_info": "Valência oferece praias, paella e a Cidade das Artes e Ciências.",
                "bilbao_info": "Bilbau tem o Museu Guggenheim e excelente gastronomia.",
                "error": "Desculpe, não consegui processar seu pedido. Tente em espanhol.",
                "general_help": "Posso ajudá-lo a encontrar hotéis, restaurantes e atrações na Espanha.",
                "goodbye": "Obrigado por visitar a Espanha! Boa viagem!"
            }
        }
    
    def get_template_response(self, text: str, target_language: str) -> str:
        """Obter respuesta template basada en keywords del texto"""
        text_lower = text.lower()
        
        # Detectar intent por keywords
        if any(word in text_lower for word in ["hello", "hola", "bonjour", "ciao", "olá"]):
            intent = "welcome"
        elif "madrid" in text_lower:
            intent = "madrid_info"
        elif any(word in text_lower for word in ["barcelona", "barcelone"]):
            intent = "barcelona_info"
        elif any(word in text_lower for word in ["sevilla", "seville", "séville"]):
            intent = "sevilla_info"
        elif "valencia" in text_lower:
            intent = "valencia_info"
        elif "bilbao" in text_lower:
            intent = "bilbao_info"
        elif any(word in text_lower for word in ["bye", "adiós", "au revoir", "arrivederci"]):
            intent = "goodbye"
        else:
            intent = "general_help"
        
        # Obtener template del idioma objetivo
        if target_language in self.templates:
            return self.templates[target_language].get(intent, self.templates[target_language]["general_help"])
        else:
            # Fallback a inglés
            return self.templates["en"].get(intent, self.templates["en"]["general_help"])


class HybridTranslator:
    """
    Traductor híbrido para TUI Agent v4.0
    
    ARQUITECTURA:
    1. Primary: Gemini API (excellent quality, con límites)
    2. Fallback: Helsinki-NLP (good quality, local)
    3. Final: Template responses (basic but functional)
    """
    
    def __init__(self):
        """Inicializar traductor híbrido"""
        load_dotenv()
        
        # Estadísticas de uso
        self.stats = {
            "gemini_translations": 0,
            "helsinki_translations": 0,
            "template_responses": 0,
            "total_processing_time": 0.0,
            "gemini_failures": 0
        }
        
        # Estado Gemini
        self.gemini_available = False
        self.gemini_client = None
        self.last_gemini_failure = None
        self.gemini_cooldown_minutes = 5
        
        # Modelo Helsinki-NLP (lazy loading)
        self.helsinki_translator = None
        self.helsinki_model_name = "Helsinki-NLP/opus-mt-mul-en"
        
        # Sistema de templates
        self.template_system = TemplateResponseSystem()
        
        # Inicializar Gemini
        self._setup_gemini()
        
        logger.info("HybridTranslator inicializado")
    
    def _setup_gemini(self):
        """Configurar cliente Gemini"""
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        
        if not gemini_api_key or gemini_api_key == "your_gemini_api_key_here":
            logger.warning("GEMINI_API_KEY no configurada - usando solo Helsinki-NLP + Templates")
            self.gemini_available = False
            return
        
        try:
            genai.configure(api_key=gemini_api_key)
            self.gemini_client = genai.GenerativeModel("gemini-1.5-flash-latest")
            self.gemini_available = True
            logger.info("Gemini API configurada para traducción")
        except Exception as e:
            logger.error(f"Error configurando Gemini API: {e}")
            self.gemini_available = False
    
    def _load_helsinki_model(self):
        """Cargar modelo Helsinki-NLP (lazy loading)"""
        if self.helsinki_translator is not None:
            return
        
        try:
            logger.info(f"Cargando modelo Helsinki-NLP: {self.helsinki_model_name}")
            start_time = time.time()
            
            # Optimizar para CPU y memoria
            self.helsinki_translator = pipeline(
                'translation',
                model=self.helsinki_model_name,
                device=-1,  # CPU only
                max_length=512  # Limitar para optimizar memoria
            )
            
            load_time = time.time() - start_time
            logger.info(f"Modelo Helsinki-NLP cargado en {load_time:.2f} segundos")
            
        except Exception as e:
            logger.error(f"Error cargando modelo Helsinki-NLP: {e}")
            raise RuntimeError(f"No se pudo cargar Helsinki-NLP: {e}")
    
    def _is_gemini_available(self) -> bool:
        """Verificar si Gemini está disponible (con cooldown)"""
        if not self.gemini_available:
            return False
        
        # Verificar cooldown después de fallo
        if self.last_gemini_failure:
            cooldown_end = self.last_gemini_failure + timedelta(minutes=self.gemini_cooldown_minutes)
            if datetime.now() < cooldown_end:
                return False
        
        return True
    
    def _translate_with_gemini(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        """Traducir usando Gemini API"""
        start_time = time.time()
        
        # Mapeo de códigos a nombres de idioma
        language_names = {
            "es": "Spanish", "en": "English", "fr": "French", "de": "German",
            "it": "Italian", "pt": "Portuguese", "ru": "Russian", "ar": "Arabic",
            "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "hi": "Hindi"
        }
        
        source_name = language_names.get(source_lang, source_lang)
        target_name = language_names.get(target_lang, target_lang)
        
        prompt = f"""Translate the following text from {source_name} to {target_name}.

IMPORTANT: Preserve Spanish place names (Madrid, Barcelona, Sevilla, etc.) and cultural terms (paella, tapas, flamenco, etc.) in their original form.

Text to translate: "{text}"

Translation:"""
        
        try:
            response = self.gemini_client.generate_content(prompt)
            translated_text = response.text.strip()
            
            processing_time = (time.time() - start_time) * 1000
            self.stats["gemini_translations"] += 1
            self.stats["total_processing_time"] += processing_time
            
            return TranslationResult(
                original_text=text,
                translated_text=translated_text,
                source_language=source_lang,
                target_language=target_lang,
                confidence=0.95,  # Gemini alta confianza
                source="gemini",
                processing_time_ms=processing_time,
                model_name="gemini-1.5-flash-latest"
            )
            
        except Exception as e:
            # Marcar fallo y activar cooldown
            self.last_gemini_failure = datetime.now()
            self.stats["gemini_failures"] += 1
            logger.warning(f"Gemini translation falló: {e}")
            raise e
    
    def _translate_with_helsinki(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        """Traducir usando Helsinki-NLP"""
        start_time = time.time()
        
        # Helsinki-NLP solo traduce a inglés
        if target_lang != "en":
            raise ValueError(f"Helsinki-NLP solo soporta traducción a inglés, no a {target_lang}")
        
        # Cargar modelo si no está cargado
        if self.helsinki_translator is None:
            self._load_helsinki_model()
        
        try:
            # Truncar texto para optimizar memoria
            text_truncated = text[:300]  # Helsinki-NLP funciona mejor con textos cortos
            
            result = self.helsinki_translator(text_truncated)
            translated_text = result[0]['translation_text']
            
            processing_time = (time.time() - start_time) * 1000
            self.stats["helsinki_translations"] += 1
            self.stats["total_processing_time"] += processing_time
            
            return TranslationResult(
                original_text=text,
                translated_text=translated_text,
                source_language=source_lang,
                target_language=target_lang,
                confidence=0.8,  # Helsinki buena confianza
                source="helsinki",
                processing_time_ms=processing_time,
                model_name=self.helsinki_model_name
            )
            
        except Exception as e:
            logger.error(f"Error Helsinki translation: {e}")
            raise e
    
    def _get_template_response(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        """Obtener respuesta template (último recurso)"""
        start_time = time.time()
        
        template_response = self.template_system.get_template_response(text, target_lang)
        
        processing_time = (time.time() - start_time) * 1000
        self.stats["template_responses"] += 1
        self.stats["total_processing_time"] += processing_time
        
        return TranslationResult(
            original_text=text,
            translated_text=template_response,
            source_language=source_lang,
            target_language=target_lang,
            confidence=0.6,  # Template basic confidence
            source="template",
            processing_time_ms=processing_time,
            model_name="template_system"
        )
    
    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        """
        Traducir con sistema híbrido inteligente
        
        Args:
            text: Texto a traducir
            source_language: Idioma origen (código ISO)
            target_language: Idioma destino (código ISO)
            
        Returns:
            TranslationResult con traducción y metadatos
        """
        # Si idioma origen = destino, no traducir
        if source_language == target_language:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=source_language,
                target_language=target_language,
                confidence=1.0,
                source="no_translation_needed",
                processing_time_ms=0.0
            )
        
        if not text or len(text.strip()) < 2:
            return self._get_template_response("", source_language, target_language)
        
        # 1. Intentar Gemini primero (mejor calidad)
        if self._is_gemini_available():
            try:
                result = self._translate_with_gemini(text, source_language, target_language)
                logger.info(f"Gemini translation: {source_language} -> {target_language}")
                return result
            except Exception as e:
                logger.warning(f"Gemini translation falló, probando Helsinki: {e}")
        
        # 2. Fallback Helsinki-NLP (solo a inglés)
        if target_language == "en":
            try:
                result = self._translate_with_helsinki(text, source_language, target_language)
                logger.info(f"Helsinki translation: {source_language} -> {target_language}")
                return result
            except Exception as e:
                logger.warning(f"Helsinki translation falló, usando templates: {e}")
        
        # 3. Último recurso: Template responses
        result = self._get_template_response(text, source_language, target_language)
        logger.info(f"Template response: {source_language} -> {target_language}")
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de uso del traductor"""
        total_translations = (
            self.stats["gemini_translations"] + 
            self.stats["helsinki_translations"] + 
            self.stats["template_responses"]
        )
        
        return {
            "total_translations": total_translations,
            "gemini_translations": self.stats["gemini_translations"],
            "helsinki_translations": self.stats["helsinki_translations"],
            "template_responses": self.stats["template_responses"],
            "gemini_success_rate": (
                (self.stats["gemini_translations"] / (self.stats["gemini_translations"] + self.stats["gemini_failures"]) * 100)
                if (self.stats["gemini_translations"] + self.stats["gemini_failures"]) > 0
                else 0
            ),
            "avg_processing_time_ms": (
                self.stats["total_processing_time"] / total_translations
                if total_translations > 0
                else 0
            ),
            "gemini_available": self.gemini_available,
            "helsinki_model_loaded": self.helsinki_translator is not None,
            "last_gemini_failure": self.last_gemini_failure.isoformat() if self.last_gemini_failure else None
        }
    
    def cleanup_memory(self):
        """Limpiar memoria para optimizar uso RAM"""
        if self.helsinki_translator is not None:
            # Limpiar modelo Helsinki de memoria
            self.helsinki_translator = None
            gc.collect()
            logger.info("Memoria Helsinki-NLP liberada")


# Función de conveniencia
def create_hybrid_translator() -> HybridTranslator:
    """Crear traductor híbrido"""
    return HybridTranslator()


# Script de testing
if __name__ == "__main__":
    print("TESTING HYBRID TRANSLATOR")
    print("=" * 50)
    
    translator = create_hybrid_translator()
    
    test_translations = [
        {"text": "Hola, quiero visitar Madrid", "source": "es", "target": "en"},
        {"text": "Bonjour, je cherche un restaurant", "source": "fr", "target": "en"},
        {"text": "Guten Tag, ich möchte nach Sevilla", "source": "de", "target": "en"},
        {"text": "Hello, I want to visit Barcelona", "source": "en", "target": "fr"},
        {"text": "Hi, where is the best paella?", "source": "en", "target": "de"},
    ]
    
    print("\\nTESTING TRADUCCIONES:")
    for test in test_translations:
        result = translator.translate(
            test["text"], 
            test["source"], 
            test["target"]
        )
        
        print(f"ORIGINAL ({test['source']}): {result.original_text}")
        print(f"TRANSLATED ({test['target']}): {result.translated_text}")
        print(f"SOURCE: {result.source} | CONFIDENCE: {result.confidence:.3f} | TIME: {result.processing_time_ms:.0f}ms")
        print()
    
    print("ESTADÍSTICAS TRADUCTOR:")
    stats = translator.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")