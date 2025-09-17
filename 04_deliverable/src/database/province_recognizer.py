#!/usr/bin/env python3
"""
Dynamic province recognition for TUI Agent v3.0
Obtiene dinámicamente provincias y categorías desde MongoDB
"""
import os
import logging
from typing import List, Dict, Optional, Set
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from urllib.parse import quote_plus
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

class ProvinceRecognizer:
    """
    Reconocedor dinámico de provincias españolas desde MongoDB
    Reemplaza las listas hardcodeadas con datos dinámicos
    """
    
    def __init__(self, use_async: bool = False):
        """
        Inicializar reconocedor de provincias
        
        Args:
            use_async: Si True, usa AsyncIOMotorClient, sino MongoClient
        """
        # Load .env file
        env_path = Path(__file__).parent.parent.parent / '.env'
        load_dotenv(env_path)
        
        # Get MongoDB URI with proper encoding
        mongodb_uri = os.getenv("MONGODB_URI")
        if not mongodb_uri:
            raise ValueError("MONGODB_URI not found in .env file")
        
        # Encode credentials if they contain special characters
        if "://" in mongodb_uri and "@" in mongodb_uri:
            protocol_part, rest = mongodb_uri.split("://", 1)
            if "@" in rest:
                credentials_part, host_part = rest.rsplit("@", 1)
                if ":" in credentials_part:
                    username, password = credentials_part.split(":", 1)
                    username_encoded = quote_plus(username)
                    password_encoded = quote_plus(password)
                    mongodb_uri = f"{protocol_part}://{username_encoded}:{password_encoded}@{host_part}"
        
        self.use_async = use_async
        
        if use_async:
            self.client = AsyncIOMotorClient(mongodb_uri, serverSelectionTimeoutMS=5000)
        else:
            self.client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
        
        self.db = self.client.tui_agent
        
        # Cache para evitar consultas repetitivas
        self._provinces_cache = None
        self._categories_cache = None
        self._keywords_cache = None
    
    def get_all_provinces_sync(self) -> List[Dict]:
        """
        Obtener todas las provincias españolas desde MongoDB (versión sincrónica)
        
        Returns:
            Lista de diccionarios con información de provincias
        """
        if self._provinces_cache is not None:
            return self._provinces_cache
        
        try:
            provinces = list(self.db.provinces.find({}, {
                "province_code": 1,
                "province_name": 1,
                "autonomous_community": 1,
                "capital": 1,
                "_id": 0
            }))
            
            self._provinces_cache = provinces
            logger.info(f"[ProvinceRecognizer] Loaded {len(provinces)} provinces from MongoDB")
            return provinces
        
        except Exception as e:
            logger.error(f"[ProvinceRecognizer] Error loading provinces: {e}")
            # Fallback a lista básica si falla MongoDB
            return self._get_fallback_provinces()
    
    async def get_all_provinces_async(self) -> List[Dict]:
        """
        Obtener todas las provincias españolas desde MongoDB (versión asíncrona)
        """
        if self._provinces_cache is not None:
            return self._provinces_cache
        
        try:
            provinces = []
            async for province in self.db.provinces.find({}, {
                "province_code": 1,
                "province_name": 1,
                "autonomous_community": 1,
                "capital": 1,
                "_id": 0
            }):
                provinces.append(province)
            
            self._provinces_cache = provinces
            logger.info(f"[ProvinceRecognizer] Loaded {len(provinces)} provinces from MongoDB")
            return provinces
        
        except Exception as e:
            logger.error(f"[ProvinceRecognizer] Error loading provinces: {e}")
            return self._get_fallback_provinces()
    
    def get_categories_sync(self) -> List[Dict]:
        """
        Obtener todas las categorías de turismo desde MongoDB (versión sincrónica)
        """
        if self._categories_cache is not None:
            return self._categories_cache
        
        try:
            categories = list(self.db.categories.find({}, {
                "category_id": 1,
                "name": 1,
                "keywords": 1,
                "priority_provinces": 1,
                "_id": 0
            }))
            
            self._categories_cache = categories
            logger.info(f"[ProvinceRecognizer] Loaded {len(categories)} categories from MongoDB")
            return categories
        
        except Exception as e:
            logger.error(f"[ProvinceRecognizer] Error loading categories: {e}")
            return self._get_fallback_categories()
    
    def recognize_provinces_in_text(self, text: str) -> List[str]:
        """
        Reconocer provincias mencionadas en un texto
        
        Args:
            text: Texto del usuario
            
        Returns:
            Lista de códigos de provincia encontrados (ej: ['ES-M', 'ES-B'])
        """
        text_lower = text.lower()
        found_provinces = set()
        
        provinces = self.get_all_provinces_sync()
        
        for province in provinces:
            # Buscar por nombre de provincia
            province_name = province["province_name"].lower()
            if province_name in text_lower:
                found_provinces.add(province["province_code"])
                continue
            
            # Buscar por capital
            capital = province["capital"].lower()
            if capital in text_lower:
                found_provinces.add(province["province_code"])
                continue
            
            # Buscar variaciones comunes
            variations = self._get_province_variations(province)
            for variation in variations:
                if variation.lower() in text_lower:
                    found_provinces.add(province["province_code"])
                    break
        
        result = list(found_provinces)
        if result:
            logger.info(f"[ProvinceRecognizer] Found provinces in '{text}': {result}")
        
        return result
    
    def recognize_categories_in_text(self, text: str) -> List[str]:
        """
        Reconocer categorías de turismo mencionadas en un texto
        
        Args:
            text: Texto del usuario
            
        Returns:
            Lista de IDs de categoría encontrados (ej: ['cultura', 'naturaleza'])
        """
        text_lower = text.lower()
        found_categories = set()
        
        categories = self.get_categories_sync()
        
        for category in categories:
            # Buscar por keywords
            keywords = category.get("keywords", [])
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    found_categories.add(category["category_id"])
                    break
        
        result = list(found_categories)
        if result:
            logger.info(f"[ProvinceRecognizer] Found categories in '{text}': {result}")
        
        return result
    
    def get_province_info(self, province_code: str) -> Optional[Dict]:
        """
        Obtener información completa de una provincia por su código
        
        Args:
            province_code: Código ISO de provincia (ej: 'ES-M')
            
        Returns:
            Diccionario con información de la provincia o None si no existe
        """
        try:
            province = self.db.provinces.find_one({"province_code": province_code})
            return province
        except Exception as e:
            logger.error(f"[ProvinceRecognizer] Error getting province {province_code}: {e}")
            return None
    
    def is_spanish_territory(self, location_text: str) -> bool:
        """
        Verificar si una ubicación es territorio español
        
        Args:
            location_text: Texto de ubicación
            
        Returns:
            True si es territorio español, False si no
        """
        found_provinces = self.recognize_provinces_in_text(location_text)
        return len(found_provinces) > 0
    
    def get_province_suggestions(self, partial_text: str, limit: int = 5) -> List[Dict]:
        """
        Obtener sugerencias de provincias basadas en texto parcial
        
        Args:
            partial_text: Texto parcial para buscar
            limit: Número máximo de sugerencias
            
        Returns:
            Lista de provincias que coinciden parcialmente
        """
        partial_lower = partial_text.lower()
        suggestions = []
        
        provinces = self.get_all_provinces_sync()
        
        for province in provinces:
            # Buscar coincidencias parciales
            if (partial_lower in province["province_name"].lower() or 
                partial_lower in province["capital"].lower()):
                suggestions.append(province)
                
                if len(suggestions) >= limit:
                    break
        
        return suggestions
    
    def _get_province_variations(self, province: Dict) -> List[str]:
        """
        Generar variaciones comunes del nombre de una provincia
        """
        variations = []
        name = province["province_name"]
        
        # Variaciones especiales por provincia
        special_variations = {
            "Illes Balears": ["baleares", "mallorca", "ibiza", "menorca", "formentera"],
            "Las Palmas": ["canarias", "gran canaria", "lanzarote", "fuerteventura"],
            "Santa Cruz de Tenerife": ["canarias", "tenerife", "la palma", "la gomera", "el hierro"],
            "A Coruña": ["coruña", "la coruña"],
            "Araba/Álava": ["álava", "araba", "alava"],
            "Gipuzkoa": ["guipúzcoa"],
            "Bizkaia": ["vizcaya"],
            "Girona": ["gerona"],
            "Lleida": ["lérida"],
            "Castellón/Castelló": ["castellón", "castelló"]
        }
        
        if name in special_variations:
            variations.extend(special_variations[name])
        
        return variations
    
    def _get_fallback_provinces(self) -> List[Dict]:
        """
        Lista de fallback con provincias básicas si falla MongoDB
        """
        return [
            {"province_code": "ES-M", "province_name": "Madrid", "capital": "Madrid"},
            {"province_code": "ES-B", "province_name": "Barcelona", "capital": "Barcelona"},
            {"province_code": "ES-SE", "province_name": "Sevilla", "capital": "Sevilla"},
            {"province_code": "ES-V", "province_name": "Valencia", "capital": "Valencia"},
            {"province_code": "ES-MA", "province_name": "Málaga", "capital": "Málaga"},
            {"province_code": "ES-TF", "province_name": "Santa Cruz de Tenerife", "capital": "Santa Cruz de Tenerife"},
            {"province_code": "ES-GC", "province_name": "Las Palmas", "capital": "Las Palmas de Gran Canaria"},
            {"province_code": "ES-PM", "province_name": "Illes Balears", "capital": "Palma"}
        ]
    
    def _get_fallback_categories(self) -> List[Dict]:
        """
        Lista de fallback con categorías básicas si falla MongoDB
        """
        return [
            {"category_id": "cultura", "keywords": ["museo", "arte", "historia"]},
            {"category_id": "naturaleza", "keywords": ["playa", "montaña", "parque"]},
            {"category_id": "gastronomia", "keywords": ["restaurante", "comida", "tapas"]},
            {"category_id": "aventura", "keywords": ["deporte", "aventura", "escalada"]},
            {"category_id": "ocio", "keywords": ["entretenimiento", "diversión", "espectáculo"]}
        ]
    
    def close(self):
        """Cerrar conexión a MongoDB"""
        if self.client:
            self.client.close()


# Singleton global para uso en el bot
_global_recognizer = None

def get_province_recognizer() -> ProvinceRecognizer:
    """
    Obtener instancia global del reconocedor de provincias
    """
    global _global_recognizer
    if _global_recognizer is None:
        _global_recognizer = ProvinceRecognizer(use_async=False)
    return _global_recognizer