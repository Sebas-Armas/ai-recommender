#!/usr/bin/env python3
"""
🌡️ TUI Agent - Normalizador de Tipos de Clima
📅 Fecha: 13 Septiembre 2025
🎯 Objetivo: Normalizar input de usuario sobre tipos de clima a categorías estándar

Sistema simplificado alineado con objetivo TFM: clima como filtro adicional sin afectar rankings
"""

import re
from typing import Optional, List, Dict, Any
import logging

class ClimateNormalizer:
    """
    Normalizador de tipos de clima para sistema anti-saturación
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Mapeo de input usuario → categorías estándar
        self.climate_mappings = {
            # Temperaturas CÁLIDAS
            "calor": ["calor", "cálido", "hot", "warm", "caliente", "cálida", "cálidos", "caluroso", "calurosa"],

            # Temperaturas TEMPLADAS
            "templado": ["templado", "templada", "templados", "suave", "suaves", "mild", "moderate", "moderado", "moderada", "agradable"],

            # Temperaturas FRESCAS
            "fresco": ["fresco", "fresca", "frescos", "frío", "fría", "fríos", "cool", "cold", "frescor"],

            # Precipitación SECA
            "seco": ["seco", "seca", "secos", "árido", "árida", "áridos", "dry", "arid", "desértico", "poca lluvia"],

            # Precipitación HÚMEDA
            "húmedo": ["húmedo", "húmeda", "húmedos", "lluvioso", "lluviosa", "wet", "rainy", "mucha lluvia", "precipitación"]
        }

        # Sinónimos adicionales y variaciones
        self.additional_synonyms = {
            # Regionales españoles
            "bochorno": "calor",
            "fresquito": "fresco",
            "calorcito": "calor",
            "lluvias": "húmedo",
            "sequía": "seco",

            # Inglés común
            "sunny": "calor",
            "chilly": "fresco",
            "humid": "húmedo",
            "moisture": "húmedo",
            "drought": "seco"
        }

        # Combinaciones válidas de clima
        self.valid_combinations = [
            ["calor", "seco"],      # Mediterráneo seco, Andalucía verano
            ["calor", "húmedo"],    # Tropical, Valencia verano
            ["templado", "seco"],   # Continental seco, Madrid
            ["templado", "húmedo"], # Oceánico templado, norte primavera
            ["fresco", "húmedo"],   # Oceánico clásico, Galicia/Asturias
            ["fresco", "seco"]      # Continental frío, montaña invierno
        ]

    def normalize_climate_input(self, user_input: str) -> Optional[str]:
        """
        Normalizar input de usuario a categoría climática estándar

        Args:
            user_input: Input del usuario (ej: "cálido", "clima seco", "hace calor")

        Returns:
            Categoría climática normalizada o None si no se reconoce
        """
        if not user_input or not isinstance(user_input, str):
            return None

        # Limpiar y normalizar input
        cleaned_input = self._clean_climate_input(user_input)

        if not cleaned_input:
            return None

        # Buscar en mapeos principales
        normalized = self._find_in_mappings(cleaned_input)
        if normalized:
            return normalized

        # Buscar en sinónimos adicionales
        normalized = self._find_in_synonyms(cleaned_input)
        if normalized:
            return normalized

        # Buscar patrones complejos
        normalized = self._extract_climate_patterns(cleaned_input)
        if normalized:
            return normalized

        return None

    def detect_climate_preferences(self, user_input: str) -> List[str]:
        """
        Detectar múltiples preferencias climáticas en el input

        Args:
            user_input: Input del usuario (ej: "busco clima cálido y seco")

        Returns:
            Lista de categorías climáticas detectadas
        """
        if not user_input:
            return []

        detected_climates = []
        cleaned_input = self._clean_climate_input(user_input)

        # Buscar todas las categorías mencionadas
        for category, keywords in self.climate_mappings.items():
            for keyword in keywords:
                if keyword.lower() in cleaned_input.lower():
                    if category not in detected_climates:
                        detected_climates.append(category)

        # Validar combinaciones
        return self._validate_climate_combination(detected_climates)

    def get_climate_suggestions(self, partial_input: str) -> List[Dict[str, Any]]:
        """
        Obtener sugerencias de clima basadas en input parcial

        Args:
            partial_input: Input parcial del usuario

        Returns:
            Lista de sugerencias con ejemplos
        """
        if not partial_input or len(partial_input) < 2:
            return self._get_all_climate_options()

        suggestions = []
        partial_lower = partial_input.lower()

        for category, keywords in self.climate_mappings.items():
            # Buscar coincidencias parciales
            matches = [kw for kw in keywords if partial_lower in kw.lower()]

            if matches:
                suggestion = {
                    "category": category,
                    "matched_keywords": matches[:3],  # Máximo 3 ejemplos
                    "description": self._get_climate_description(category),
                    "example_provinces": self._get_example_provinces(category)
                }
                suggestions.append(suggestion)

        return suggestions

    def _clean_climate_input(self, user_input: str) -> str:
        """Limpiar y normalizar input del usuario"""
        if not user_input:
            return ""

        # Convertir a minúsculas
        cleaned = user_input.lower().strip()

        # Eliminar caracteres especiales excepto espacios y guiones
        cleaned = re.sub(r'[^\w\s\-]', ' ', cleaned)

        # Normalizar espacios múltiples
        cleaned = re.sub(r'\s+', ' ', cleaned)

        # Eliminar palabras comunes no relevantes
        stop_words = ['busco', 'quiero', 'necesito', 'clima', 'tiempo', 'hace', 'con', 'sin', 'muy', 'poco', 'mucho']
        words = cleaned.split()
        filtered_words = [w for w in words if w not in stop_words]

        return ' '.join(filtered_words)

    def _find_in_mappings(self, cleaned_input: str) -> Optional[str]:
        """Buscar coincidencia exacta en mapeos principales"""
        for category, keywords in self.climate_mappings.items():
            for keyword in keywords:
                if keyword.lower() == cleaned_input.lower() or keyword.lower() in cleaned_input.lower():
                    return category
        return None

    def _find_in_synonyms(self, cleaned_input: str) -> Optional[str]:
        """Buscar en sinónimos adicionales"""
        for synonym, category in self.additional_synonyms.items():
            if synonym.lower() in cleaned_input.lower():
                return category
        return None

    def _extract_climate_patterns(self, cleaned_input: str) -> Optional[str]:
        """Extraer patrones climáticos complejos"""
        # Patrones de temperatura
        temp_patterns = [
            (r'\b(no hace frío|sin frío)\b', 'calor'),
            (r'\b(no hace calor|sin calor)\b', 'fresco'),
            (r'\b(poca lluvia|sin lluvia)\b', 'seco'),
            (r'\b(mucha lluvia|con lluvia)\b', 'húmedo'),
            (r'\b(buen tiempo)\b', 'templado'),
            (r'\b(mal tiempo)\b', 'húmedo')
        ]

        for pattern, category in temp_patterns:
            if re.search(pattern, cleaned_input, re.IGNORECASE):
                return category

        return None

    def _validate_climate_combination(self, detected_climates: List[str]) -> List[str]:
        """Validar que las combinaciones climáticas sean lógicas"""
        if len(detected_climates) <= 1:
            return detected_climates

        # Verificar si la combinación es válida
        for valid_combo in self.valid_combinations:
            if all(climate in valid_combo for climate in detected_climates):
                return detected_climates

        # Si no es válida, tomar solo la primera detectada
        self.logger.warning(f"Combinación climática no válida: {detected_climates}. Usando: {detected_climates[0]}")
        return [detected_climates[0]]

    def _get_climate_description(self, category: str) -> str:
        """Obtener descripción de categoría climática"""
        descriptions = {
            "calor": "Temperaturas cálidas (>18°C) - ideal para playa y actividades de verano",
            "templado": "Temperaturas suaves (15-18°C) - perfecto para turismo urbano y senderismo",
            "fresco": "Temperaturas frescas (<15°C) - ideal para montaña y turismo rural",
            "seco": "Poca precipitación (<300mm) - clima árido con pocos días de lluvia",
            "húmedo": "Mucha precipitación (>800mm) - clima oceánico con verdor y naturaleza"
        }
        return descriptions.get(category, "Clima específico")

    def _get_example_provinces(self, category: str) -> List[str]:
        """Obtener provincias ejemplo para cada categoría"""
        examples = {
            "calor": ["Sevilla", "Málaga", "Almería", "Murcia"],
            "templado": ["Madrid", "Barcelona", "Valencia", "Zaragoza"],
            "fresco": ["León", "Burgos", "Soria", "Teruel"],
            "seco": ["Almería", "Murcia", "Guadalajara", "Ciudad Real"],
            "húmedo": ["A Coruña", "Asturias", "Cantabria", "Guipúzcoa"]
        }
        return examples.get(category, [])

    def _get_all_climate_options(self) -> List[Dict[str, Any]]:
        """Obtener todas las opciones climáticas disponibles"""
        options = []
        for category in self.climate_mappings.keys():
            option = {
                "category": category,
                "matched_keywords": self.climate_mappings[category][:3],
                "description": self._get_climate_description(category),
                "example_provinces": self._get_example_provinces(category)
            }
            options.append(option)
        return options

    def get_climate_tags_for_query(self, user_input: str) -> List[str]:
        """
        Obtener tags de clima para usar en queries MongoDB

        Args:
            user_input: Input del usuario

        Returns:
            Lista de tags para usar en: {"clima_data.clima_tags": {"$in": tags}}
        """
        detected = self.detect_climate_preferences(user_input)

        if not detected:
            # Si no se detecta nada específico, retornar lista vacía (sin filtro)
            return []

        return detected

# Funciones de utilidad para usar directamente
def normalize_climate(user_input: str) -> Optional[str]:
    """Función simple para normalizar clima"""
    normalizer = ClimateNormalizer()
    return normalizer.normalize_climate_input(user_input)

def get_climate_tags(user_input: str) -> List[str]:
    """Función simple para obtener tags de clima"""
    normalizer = ClimateNormalizer()
    return normalizer.get_climate_tags_for_query(user_input)

def suggest_climates(partial_input: str) -> List[Dict[str, Any]]:
    """Función simple para obtener sugerencias"""
    normalizer = ClimateNormalizer()
    return normalizer.get_climate_suggestions(partial_input)