#!/usr/bin/env python3
"""
HybridLanguageDetector - Sistema híbrido para TUI Agent v4.0
Combina Gemini API (primary) con HuggingFace local (fallback)
Optimizado para 8GB RAM sin GPU
"""

import os
import time
import logging
from typing import Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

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
class LanguageDetectionResult:
    """Resultado de detección de idioma"""
    language: str
    confidence: float
    source: str  # 'gemini' o 'huggingface'
    processing_time_ms: float
    model_name: Optional[str] = None


class HybridLanguageDetector:
    """
    Detector de idioma híbrido para TUI Agent v4.0
    
    ARQUITECTURA:
    1. Primary: Gemini API (95% accuracy, rápido)
    2. Fallback: HuggingFace papluca (94% accuracy, local)
    3. Auto-switching: Monitoreo de quotas automático
    """
    
    def __init__(self):
        """Inicializar detector híbrido"""
        load_dotenv()
        
        # Estadísticas de uso
        self.stats = {
            "gemini_calls": 0,
            "huggingface_calls": 0,
            "gemini_failures": 0,
            "total_processing_time": 0.0
        }
        
        # Estado Gemini
        self.gemini_available = False
        self.gemini_client = None
        self.last_gemini_failure = None
        self.gemini_cooldown_minutes = 5  # Esperar 5 min después de fallo
        
        # Modelo HuggingFace (lazy loading)
        self.hf_classifier = None
        self.hf_model_name = "papluca/xlm-roberta-base-language-detection"
        
        # Inicializar Gemini
        self._setup_gemini()
        
        logger.info("HybridLanguageDetector inicializado")
    
    def _setup_gemini(self):
        """Configurar cliente Gemini"""
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        
        if not gemini_api_key or gemini_api_key == "your_gemini_api_key_here":
            logger.warning("GEMINI_API_KEY no configurada - usando solo HuggingFace")
            self.gemini_available = False
            return
        
        try:
            genai.configure(api_key=gemini_api_key)
            self.gemini_client = genai.GenerativeModel("gemini-1.5-flash-latest")
            self.gemini_available = True
            logger.info("Gemini API configurada correctamente")
        except Exception as e:
            logger.error(f"Error configurando Gemini API: {e}")
            self.gemini_available = False
    
    def _load_huggingface_model(self):
        """Cargar modelo HuggingFace (lazy loading)"""
        if self.hf_classifier is not None:
            return
        
        try:
            logger.info(f"Cargando modelo HuggingFace: {self.hf_model_name}")
            start_time = time.time()
            
            # Forzar CPU y optimizar para memoria
            self.hf_classifier = pipeline(
                'text-classification',
                model=self.hf_model_name,
                device=-1,  # Forzar CPU
                return_all_scores=False  # Solo mejor resultado
            )
            
            load_time = time.time() - start_time
            logger.info(f"Modelo HuggingFace cargado en {load_time:.2f} segundos")
            
        except Exception as e:
            logger.error(f"Error cargando modelo HuggingFace: {e}")
            raise RuntimeError(f"No se pudo cargar modelo HuggingFace: {e}")
    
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
    
    def _detect_with_gemini(self, text: str) -> LanguageDetectionResult:
        """Detectar idioma usando Gemini API"""
        start_time = time.time()
        
        prompt = f"""Detect the language of this text and respond with ONLY the ISO 639-1 language code (2 letters).

Examples: es, en, fr, de, it, pt, ru, ar, zh, ja, ko, hi, th, vi, tr, pl, nl, sv, da, no

Text to analyze: "{text}"

Language code:"""
        
        try:
            response = self.gemini_client.generate_content(prompt)
            detected_lang = response.text.strip().lower()
            
            # Validar respuesta
            if len(detected_lang) == 2 and detected_lang.isalpha():
                processing_time = (time.time() - start_time) * 1000
                self.stats["gemini_calls"] += 1
                self.stats["total_processing_time"] += processing_time
                
                return LanguageDetectionResult(
                    language=detected_lang,
                    confidence=0.95,  # Gemini alta confianza
                    source="gemini",
                    processing_time_ms=processing_time,
                    model_name="gemini-1.5-flash-latest"
                )
            else:
                raise ValueError(f"Respuesta Gemini inválida: {detected_lang}")
                
        except Exception as e:
            # Marcar fallo y activar cooldown
            self.last_gemini_failure = datetime.now()
            self.stats["gemini_failures"] += 1
            logger.warning(f"Gemini API falló: {e}")
            raise e
    
    def _detect_with_huggingface(self, text: str) -> LanguageDetectionResult:
        """Detectar idioma usando modelo HuggingFace local"""
        start_time = time.time()
        
        # Cargar modelo si no está cargado
        if self.hf_classifier is None:
            self._load_huggingface_model()
        
        try:
            # Truncar texto para optimizar memoria
            text_truncated = text[:512]
            
            result = self.hf_classifier(text_truncated)
            
            processing_time = (time.time() - start_time) * 1000
            self.stats["huggingface_calls"] += 1
            self.stats["total_processing_time"] += processing_time
            
            return LanguageDetectionResult(
                language=result[0]['label'],
                confidence=result[0]['score'],
                source="huggingface",
                processing_time_ms=processing_time,
                model_name=self.hf_model_name
            )
            
        except Exception as e:
            logger.error(f"Error HuggingFace detection: {e}")
            # Fallback a detección básica por keywords
            return self._detect_basic_keywords(text)
    
    def _detect_basic_keywords(self, text: str) -> LanguageDetectionResult:
        """Fallback básico por keywords (último recurso)"""
        start_time = time.time()
        text_lower = text.lower()
        
        # Keywords básicos para idiomas principales
        language_keywords = {
            "en": ["the", "and", "or", "but", "with", "from", "this", "that", "have", "are"],
            "fr": ["le", "la", "les", "de", "du", "avec", "pour", "dans", "sur", "est"],
            "de": ["der", "die", "das", "und", "oder", "mit", "von", "zu", "ist", "sind"],
            "it": ["il", "la", "le", "di", "del", "con", "per", "da", "in", "che"],
            "pt": ["o", "a", "os", "de", "do", "com", "para", "em", "por", "que"]
        }
        
        scores = {}
        for lang, keywords in language_keywords.items():
            score = sum(1 for word in keywords if word in text_lower)
            if score > 0:
                scores[lang] = score / len(keywords)
        
        if scores:
            best_lang = max(scores, key=scores.get)
            confidence = min(0.8, scores[best_lang])
        else:
            best_lang = "es"  # Default español
            confidence = 0.5
        
        processing_time = (time.time() - start_time) * 1000
        
        return LanguageDetectionResult(
            language=best_lang,
            confidence=confidence,
            source="keywords_fallback",
            processing_time_ms=processing_time,
            model_name="basic_keywords"
        )
    
    def detect_language(self, text: str) -> LanguageDetectionResult:
        """
        Detectar idioma con sistema híbrido inteligente
        
        Args:
            text: Texto a analizar
            
        Returns:
            LanguageDetectionResult con idioma, confianza y metadatos
        """
        if not text or len(text.strip()) < 2:
            return LanguageDetectionResult(
                language="es",
                confidence=0.0,
                source="default",
                processing_time_ms=0.0
            )
        
        # 1. Intentar Gemini primero (mejor calidad)
        if self._is_gemini_available():
            try:
                result = self._detect_with_gemini(text)
                logger.info(f"Gemini detection: {result.language} ({result.confidence:.3f})")
                return result
            except Exception as e:
                logger.warning(f"Gemini falló, usando HuggingFace: {e}")
        
        # 2. Fallback a HuggingFace (muy buena calidad)
        try:
            result = self._detect_with_huggingface(text)
            logger.info(f"HuggingFace detection: {result.language} ({result.confidence:.3f})")
            return result
        except Exception as e:
            logger.error(f"HuggingFace falló, usando keywords: {e}")
        
        # 3. Último recurso: keywords básicos
        result = self._detect_basic_keywords(text)
        logger.warning(f"Keywords fallback: {result.language} ({result.confidence:.3f})")
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de uso del detector"""
        total_calls = self.stats["gemini_calls"] + self.stats["huggingface_calls"]
        
        return {
            "total_calls": total_calls,
            "gemini_calls": self.stats["gemini_calls"],
            "huggingface_calls": self.stats["huggingface_calls"],
            "gemini_success_rate": (
                (self.stats["gemini_calls"] / (self.stats["gemini_calls"] + self.stats["gemini_failures"]) * 100)
                if (self.stats["gemini_calls"] + self.stats["gemini_failures"]) > 0
                else 0
            ),
            "avg_processing_time_ms": (
                self.stats["total_processing_time"] / total_calls
                if total_calls > 0
                else 0
            ),
            "gemini_available": self.gemini_available,
            "hf_model_loaded": self.hf_classifier is not None,
            "last_gemini_failure": self.last_gemini_failure.isoformat() if self.last_gemini_failure else None
        }
    
    def force_gemini_reset(self):
        """Resetear estado de Gemini (para testing)"""
        self.last_gemini_failure = None
        logger.info("Gemini state reset - will try again")


# Función de conveniencia
def create_hybrid_detector() -> HybridLanguageDetector:
    """Crear detector híbrido"""
    return HybridLanguageDetector()


# Script de testing
if __name__ == "__main__":
    print("TESTING HYBRID LANGUAGE DETECTOR")
    print("=" * 50)
    
    detector = create_hybrid_detector()
    
    test_texts = [
        "Hola, quiero visitar Madrid este verano",
        "Hello, I want to visit Barcelona next month", 
        "Bonjour, je cherche un bon restaurant à Paris",
        "Guten Tag, ich möchte nach Sevilla reisen",
        "Ciao, vorrei visitare Roma il prossimo anno",
        "Olá, quero conhecer Lisboa em dezembro"
    ]
    
    print("\nTESTING DETECCIONES:")
    for text in test_texts:
        result = detector.detect_language(text)
        print(f"TEXT: '{text}'")
        print(f"   -> {result.language} | {result.confidence:.3f} | {result.source} | {result.processing_time_ms:.0f}ms")
        print()
    
    print("ESTADÍSTICAS FINALES:")
    stats = detector.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")