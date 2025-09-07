# Internationalization system for TUI Agent v3.1.0
# Universal language support using Google Gemini LLM (50+ languages)

from .llm_multilingual import (
    LLMMultilingualSystem,
    get_multilingual_system,
    detect_language,
    translate_text,
    detect_provinces_any_language
)

# Legacy imports for backward compatibility
from .translator import Translator, get_translator
from .language_detector import LanguageDetector

__all__ = [
    # New LLM-based system (recommended)
    "LLMMultilingualSystem",
    "get_multilingual_system",
    "detect_language",
    "translate_text", 
    "detect_provinces_any_language",
    
    # Legacy system (backward compatibility)
    "Translator",
    "get_translator",
    "LanguageDetector"
]