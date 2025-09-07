#!/usr/bin/env python3
"""
Sistema de traducción para TUI Agent v3.1.0
Soporte para ES/EN/FR con todas las provincias españolas
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional, Any
import logging

logger = logging.getLogger(__name__)

class Translator:
    """
    Sistema de traducción multiidioma para TUI Agent
    Soporta español (ES), inglés (EN) y francés (FR)
    """
    
    SUPPORTED_LANGUAGES = ["es", "en", "fr"]
    DEFAULT_LANGUAGE = "es"
    
    def __init__(self, language: str = "es"):
        """
        Inicializar traductor
        
        Args:
            language: Código de idioma (es, en, fr)
        """
        self.language = language.lower()
        if self.language not in self.SUPPORTED_LANGUAGES:
            logger.warning(f"Idioma no soportado: {language}, usando {self.DEFAULT_LANGUAGE}")
            self.language = self.DEFAULT_LANGUAGE
        
        self.translations = {}
        self._load_translations()
    
    def _load_translations(self):
        """Cargar archivos de traducción"""
        locales_dir = Path(__file__).parent / "locales"
        
        for lang in self.SUPPORTED_LANGUAGES:
            translation_file = locales_dir / f"{lang}.json"
            try:
                if translation_file.exists():
                    with open(translation_file, 'r', encoding='utf-8') as f:
                        self.translations[lang] = json.load(f)
                        logger.info(f"Traducciones cargadas para {lang}: {len(self.translations[lang])} entradas")
                else:
                    logger.warning(f"Archivo de traducción no encontrado: {translation_file}")
                    self.translations[lang] = {}
            except Exception as e:
                logger.error(f"Error cargando traducciones para {lang}: {e}")
                self.translations[lang] = {}
    
    def t(self, key: str, **kwargs) -> str:
        """
        Traducir un texto dado su clave
        
        Args:
            key: Clave de traducción (ej: "bot.welcome_message")
            **kwargs: Variables para interpolación
            
        Returns:
            Texto traducido con variables interpoladas
        """
        # Obtener traducción del idioma actual
        translation = self._get_translation(key, self.language)
        
        # Si no existe, intentar con español como fallback
        if translation == key and self.language != "es":
            translation = self._get_translation(key, "es")
        
        # Interpolación de variables
        if kwargs:
            try:
                translation = translation.format(**kwargs)
            except (KeyError, ValueError) as e:
                logger.warning(f"Error interpolando variables en '{key}': {e}")
        
        return translation
    
    def _get_translation(self, key: str, language: str) -> str:
        """
        Obtener traducción anidada usando notación de puntos
        
        Args:
            key: Clave con notación de puntos (ej: "bot.messages.welcome")
            language: Código de idioma
            
        Returns:
            Traducción o la clave original si no se encuentra
        """
        try:
            # Navegar por el objeto JSON usando la notación de puntos
            result = self.translations.get(language, {})
            for part in key.split('.'):
                result = result[part]
            return result
        except (KeyError, TypeError):
            return key
    
    def set_language(self, language: str):
        """Cambiar idioma del traductor"""
        if language.lower() in self.SUPPORTED_LANGUAGES:
            self.language = language.lower()
            logger.info(f"Idioma cambiado a: {self.language}")
        else:
            logger.warning(f"Idioma no soportado: {language}")
    
    def get_language(self) -> str:
        """Obtener idioma actual"""
        return self.language
    
    def get_available_languages(self) -> list:
        """Obtener lista de idiomas disponibles"""
        return self.SUPPORTED_LANGUAGES.copy()
    
    def get_province_name(self, province_code: str) -> str:
        """
        Obtener nombre de provincia traducido
        
        Args:
            province_code: Código ISO de provincia (ej: "ES-M")
            
        Returns:
            Nombre de provincia en el idioma actual
        """
        key = f"provinces.{province_code}"
        return self.t(key)
    
    def get_category_name(self, category_id: str) -> str:
        """
        Obtener nombre de categoría traducido
        
        Args:
            category_id: ID de categoría (ej: "cultura")
            
        Returns:
            Nombre de categoría en el idioma actual
        """
        key = f"categories.{category_id}"
        return self.t(key)


# Instancia global del traductor
_global_translator = None

def get_translator(language: str = "es") -> Translator:
    """
    Obtener instancia global del traductor
    
    Args:
        language: Idioma deseado
        
    Returns:
        Instancia del traductor
    """
    global _global_translator
    if _global_translator is None or _global_translator.get_language() != language.lower():
        _global_translator = Translator(language)
    return _global_translator

def init_translator(language: str = "es") -> Translator:
    """
    Inicializar traductor global
    
    Args:
        language: Idioma por defecto
        
    Returns:
        Instancia del traductor inicializada
    """
    global _global_translator
    _global_translator = Translator(language)
    return _global_translator