#!/usr/bin/env python3
"""
Load Provinces Script - TUI Agent v3.0
Complete Spain coverage: 50 provinces + 2 autonomous cities

Purpose: Load all Spanish provinces into MongoDB with complete metadata
for 100% geographic coverage of Spain tourism destinations.

This script implements the province data from DATABASE_SCHEMA_GUIDE.md
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any
import os
import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Load .env from project root
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(env_path)
    print(f"[OK] Loaded .env from: {env_path}")
except ImportError:
    print("[WARNING] python-dotenv not installed, using system environment only")

from motor.motor_asyncio import AsyncIOMotorClient
from urllib.parse import quote_plus

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Spain provinces data - Complete 50 provinces + 2 autonomous cities
SPAIN_PROVINCES = [
    # ANDALUCÍA (8 provinces)
    {
        "province_code": "ES-AL",
        "province_name": "Almería", 
        "autonomous_community": "Andalucía",
        "capital": "Almería",
        "population": 727945,
        "area_km2": 8774,
        "coordinates": {"latitude": 36.8381, "longitude": -2.4597},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Cabo de Gata", "Alcazaba de Almería", "Desierto de Tabernas"],
            "climate_type": "mediterráneo_semiárido",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_almeria_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CA",
        "province_name": "Cádiz",
        "autonomous_community": "Andalucía", 
        "capital": "Cádiz",
        "population": 1245960,
        "area_km2": 7440,
        "coordinates": {"latitude": 36.5297, "longitude": -6.2921},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Playa de la Victoria", "Catedral de Cádiz", "Jerez de la Frontera"],
            "climate_type": "mediterráneo_oceánico",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_cadiz_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CO",
        "province_name": "Córdoba",
        "autonomous_community": "Andalucía",
        "capital": "Córdoba", 
        "population": 785240,
        "area_km2": 13771,
        "coordinates": {"latitude": 37.8882, "longitude": -4.7794},
        "tourism_data": {
            "peak_season": [3, 4, 5, 10, 11],
            "main_attractions": ["Mezquita-Catedral", "Alcázar de los Reyes Cristianos", "Medina Azahara"],
            "climate_type": "mediterráneo_continental",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_cordoba_v3",
            "data_coverage": 0.95,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-GR",
        "province_name": "Granada",
        "autonomous_community": "Andalucía",
        "capital": "Granada",
        "population": 918072,
        "area_km2": 12647,
        "coordinates": {"latitude": 37.1773, "longitude": -3.5986},
        "tourism_data": {
            "peak_season": [3, 4, 5, 9, 10, 11],
            "main_attractions": ["Alhambra", "Generalife", "Barrio del Albaicín", "Sierra Nevada"],
            "climate_type": "mediterráneo_continental",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_granada_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-H",
        "province_name": "Huelva",
        "autonomous_community": "Andalucía",
        "capital": "Huelva",
        "population": 521968,
        "area_km2": 10128,
        "coordinates": {"latitude": 37.2614, "longitude": -6.9447},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Doñana", "Minas de Riotinto", "Moguer"],
            "climate_type": "mediterráneo_oceánico",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_huelva_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-J",
        "province_name": "Jaén",
        "autonomous_community": "Andalucía",
        "capital": "Jaén",
        "population": 633564,
        "area_km2": 13496,
        "coordinates": {"latitude": 37.7796, "longitude": -3.7849},
        "tourism_data": {
            "peak_season": [3, 4, 5, 10, 11],
            "main_attractions": ["Úbeda", "Baeza", "Parque Natural de Cazorla"],
            "climate_type": "mediterráneo_continental",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_jaen_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-MA",
        "province_name": "Málaga",
        "autonomous_community": "Andalucía",
        "capital": "Málaga",
        "population": 1685920,
        "area_km2": 7308,
        "coordinates": {"latitude": 36.7213, "longitude": -4.4214},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9, 10],
            "main_attractions": ["Costa del Sol", "Museo Picasso", "Caminito del Rey", "Ronda"],
            "climate_type": "mediterráneo_subtropical",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_malaga_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-SE",
        "province_name": "Sevilla",
        "autonomous_community": "Andalucía",
        "capital": "Sevilla",
        "population": 1942389,
        "area_km2": 14036,
        "coordinates": {"latitude": 37.3886, "longitude": -5.9823},
        "tourism_data": {
            "peak_season": [3, 4, 5, 10, 11, 12],
            "main_attractions": ["Catedral y Giralda", "Alcázar", "Plaza de España", "Barrio de Santa Cruz"],
            "climate_type": "mediterráneo_continental",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_sevilla_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    
    # ARAGÓN (3 provinces)
    {
        "province_code": "ES-HU",
        "province_name": "Huesca",
        "autonomous_community": "Aragón",
        "capital": "Huesca",
        "population": 220461,
        "area_km2": 15636,
        "coordinates": {"latitude": 42.1401, "longitude": -0.4086},
        "tourism_data": {
            "peak_season": [6, 7, 8, 12, 1, 2],
            "main_attractions": ["Pirineos", "Ordesa y Monte Perdido", "Jaca", "Alquézar"],
            "climate_type": "continental_montañoso",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_huesca_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-TE",
        "province_name": "Teruel",
        "autonomous_community": "Aragón",
        "capital": "Teruel",
        "population": 134137,
        "area_km2": 14809,
        "coordinates": {"latitude": 40.3456, "longitude": -1.1061},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Albarracín", "Arte mudéjar", "Dinópolis"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_teruel_v3", 
            "data_coverage": 0.65,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-Z",
        "province_name": "Zaragoza",
        "autonomous_community": "Aragón",
        "capital": "Zaragoza",
        "population": 973252,
        "area_km2": 17274,
        "coordinates": {"latitude": 41.6561, "longitude": -0.8773},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Basílica del Pilar", "Aljafería", "Expo Zaragoza"],
            "climate_type": "continental_semiárido",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_zaragoza_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    
    # ASTURIAS (1 province)
    {
        "province_code": "ES-O",
        "province_name": "Asturias",
        "autonomous_community": "Principado de Asturias",
        "capital": "Oviedo",
        "population": 1018784,
        "area_km2": 10604,
        "coordinates": {"latitude": 43.3619, "longitude": -5.8494},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Picos de Europa", "Oviedo", "Gijón", "Costa Verde"],
            "climate_type": "oceánico",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_asturias_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    
    # ISLAS BALEARES (1 province)
    {
        "province_code": "ES-PM",
        "province_name": "Illes Balears",
        "autonomous_community": "Illes Balears",
        "capital": "Palma",
        "population": 1173008,
        "area_km2": 4992,
        "coordinates": {"latitude": 39.6953, "longitude": 3.0176},
        "tourism_data": {
            "peak_season": [5, 6, 7, 8, 9, 10],
            "main_attractions": ["Mallorca", "Menorca", "Ibiza", "Formentera", "Catedral de Palma"],
            "climate_type": "mediterráneo_insular",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_baleares_v3",
            "data_coverage": 0.95,
            "last_training": datetime.now()
        }
    },
    
    # CANARIAS (2 provinces) 
    {
        "province_code": "ES-GC",
        "province_name": "Las Palmas",
        "autonomous_community": "Canarias",
        "capital": "Las Palmas de Gran Canaria",
        "population": 1148084,
        "area_km2": 4066,
        "coordinates": {"latitude": 28.1248, "longitude": -15.4300},
        "tourism_data": {
            "peak_season": [11, 12, 1, 2, 3, 4],
            "main_attractions": ["Gran Canaria", "Lanzarote", "Fuerteventura", "Maspalomas"],
            "climate_type": "subtropical_canario",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_las_palmas_v3",
            "data_coverage": 0.92,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-TF",
        "province_name": "Santa Cruz de Tenerife",
        "autonomous_community": "Canarias",
        "capital": "Santa Cruz de Tenerife",
        "population": 1070093,
        "area_km2": 3381,
        "coordinates": {"latitude": 28.4636, "longitude": -16.2518},
        "tourism_data": {
            "peak_season": [11, 12, 1, 2, 3, 4],
            "main_attractions": ["Tenerife", "La Palma", "La Gomera", "El Hierro", "Teide"],
            "climate_type": "subtropical_canario",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_tenerife_v3",
            "data_coverage": 0.95,
            "last_training": datetime.now()
        }
    },
    
    # CANTABRIA (1 province)
    {
        "province_code": "ES-S",
        "province_name": "Cantabria",
        "autonomous_community": "Cantabria",
        "capital": "Santander",
        "population": 582206,
        "area_km2": 5321,
        "coordinates": {"latitude": 43.4623, "longitude": -3.8099},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Santander", "Santillana del Mar", "Altamira", "Picos de Europa"],
            "climate_type": "oceánico",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_cantabria_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    
    # CASTILLA-LA MANCHA (5 provinces)
    {
        "province_code": "ES-AB",
        "province_name": "Albacete",
        "autonomous_community": "Castilla-La Mancha",
        "capital": "Albacete",
        "population": 388167,
        "area_km2": 14926,
        "coordinates": {"latitude": 38.9942, "longitude": -1.8585},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Lagunas de Ruidera", "Alcaraz", "Chinchilla"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_albacete_v3",
            "data_coverage": 0.65,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CR",
        "province_name": "Ciudad Real",
        "autonomous_community": "Castilla-La Mancha",
        "capital": "Ciudad Real",
        "population": 495761,
        "area_km2": 19813,
        "coordinates": {"latitude": 38.9864, "longitude": -3.9279},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Campo de Calatrava", "Almagro", "Ruidera"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_ciudad_real_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CU",
        "province_name": "Cuenca",
        "autonomous_community": "Castilla-La Mancha",
        "capital": "Cuenca",
        "population": 196329,
        "area_km2": 17140,
        "coordinates": {"latitude": 40.0703, "longitude": -2.1374},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Ciudad Encantada", "Casas Colgadas", "Serranía de Cuenca"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_cuenca_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-GU",
        "province_name": "Guadalajara",
        "autonomous_community": "Castilla-La Mancha",
        "capital": "Guadalajara",
        "population": 258890,
        "area_km2": 12214,
        "coordinates": {"latitude": 40.6330, "longitude": -3.1601},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Sigüenza", "Atienza", "Hayedo de Tejera Negra"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_guadalajara_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-TO",
        "province_name": "Toledo",
        "autonomous_community": "Castilla-La Mancha",
        "capital": "Toledo",
        "population": 695276,
        "area_km2": 15368,
        "coordinates": {"latitude": 39.8581, "longitude": -4.0226},
        "tourism_data": {
            "peak_season": [3, 4, 5, 9, 10, 11],
            "main_attractions": ["Toledo", "Talavera de la Reina", "Consuegra"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_toledo_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    
    # CASTILLA Y LEÓN (9 provinces)
    {
        "province_code": "ES-AV",
        "province_name": "Ávila",
        "autonomous_community": "Castilla y León",
        "capital": "Ávila",
        "population": 157640,
        "area_km2": 8050,
        "coordinates": {"latitude": 40.6563, "longitude": -4.6814},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Murallas de Ávila", "Valle del Jerte", "Gredos"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_avila_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-BU",
        "province_name": "Burgos",
        "autonomous_community": "Castilla y León",
        "capital": "Burgos",
        "population": 356958,
        "area_km2": 14022,
        "coordinates": {"latitude": 42.3440, "longitude": -3.6967},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Catedral de Burgos", "Atapuerca", "Camino de Santiago"],
            "climate_type": "continental",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_burgos_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-LE",
        "province_name": "León",
        "autonomous_community": "Castilla y León",
        "capital": "León",
        "population": 463746,
        "area_km2": 15581,
        "coordinates": {"latitude": 42.5987, "longitude": -5.5671},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Catedral de León", "Las Médulas", "Picos de Europa"],
            "climate_type": "continental",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_leon_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-P",
        "province_name": "Palencia",
        "autonomous_community": "Castilla y León",
        "capital": "Palencia",
        "population": 160980,
        "area_km2": 8052,
        "coordinates": {"latitude": 42.0098, "longitude": -4.5288},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Románico palentino", "Tierra de Campos"],
            "climate_type": "continental",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_palencia_v3",
            "data_coverage": 0.60,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-SA",
        "province_name": "Salamanca",
        "autonomous_community": "Castilla y León",
        "capital": "Salamanca",
        "population": 331473,
        "area_km2": 12349,
        "coordinates": {"latitude": 40.9701, "longitude": -5.6635},
        "tourism_data": {
            "peak_season": [3, 4, 5, 9, 10, 11],
            "main_attractions": ["Universidad de Salamanca", "Plaza Mayor", "Casa de las Conchas"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_salamanca_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-SG",
        "province_name": "Segovia",
        "autonomous_community": "Castilla y León",
        "capital": "Segovia",
        "population": 153129,
        "area_km2": 6921,
        "coordinates": {"latitude": 40.9429, "longitude": -4.1088},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Acueducto", "Alcázar", "Segovia ciudad"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_segovia_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-SO",
        "province_name": "Soria",
        "autonomous_community": "Castilla y León",
        "capital": "Soria",
        "population": 88636,
        "area_km2": 10306,
        "coordinates": {"latitude": 41.7665, "longitude": -2.4790},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Laguna Negra", "Medinaceli", "Numancia"],
            "climate_type": "continental",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_soria_v3",
            "data_coverage": 0.65,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-VA",
        "province_name": "Valladolid",
        "autonomous_community": "Castilla y León",
        "capital": "Valladolid",
        "population": 520716,
        "area_km2": 8110,
        "coordinates": {"latitude": 41.6523, "longitude": -4.7245},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Museo Nacional de Escultura", "Semana Santa", "Ribera del Duero"],
            "climate_type": "continental",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_valladolid_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-ZA",
        "province_name": "Zamora",
        "autonomous_community": "Castilla y León",
        "capital": "Zamora",
        "population": 172539,
        "area_km2": 10561,
        "coordinates": {"latitude": 41.5034, "longitude": -5.7447},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Románico zamorano", "Lago de Sanabria"],
            "climate_type": "continental",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_zamora_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    
    # CATALUÑA (4 provinces)
    {
        "province_code": "ES-B",
        "province_name": "Barcelona",
        "autonomous_community": "Cataluña",
        "capital": "Barcelona",
        "population": 5743402,
        "area_km2": 7728,
        "coordinates": {"latitude": 41.3851, "longitude": 2.1734},
        "tourism_data": {
            "peak_season": [5, 6, 7, 8, 9, 10],
            "main_attractions": ["Sagrada Familia", "Park Güell", "Barrio Gótico", "Costa Brava"],
            "climate_type": "mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_barcelona_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-GI",
        "province_name": "Girona",
        "autonomous_community": "Cataluña",
        "capital": "Girona",
        "population": 771738,
        "area_km2": 5910,
        "coordinates": {"latitude": 41.9794, "longitude": 2.8214},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Costa Brava", "Girona", "Figueres", "Cadaqués"],
            "climate_type": "mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_girona_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-L",
        "province_name": "Lleida",
        "autonomous_community": "Cataluña",
        "capital": "Lleida",
        "population": 430640,
        "area_km2": 12172,
        "coordinates": {"latitude": 41.6176, "longitude": 0.6200},
        "tourism_data": {
            "peak_season": [6, 7, 8, 12, 1, 2],
            "main_attractions": ["Pirineos", "Val d'Aran", "Aigüestortes"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_lleida_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-T",
        "province_name": "Tarragona",
        "autonomous_community": "Cataluña",
        "capital": "Tarragona",
        "population": 813183,
        "area_km2": 6303,
        "coordinates": {"latitude": 41.1189, "longitude": 1.2445},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Tarragona romana", "Costa Dorada", "Port Aventura"],
            "climate_type": "mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_tarragona_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    
    # EXTREMADURA (2 provinces)
    {
        "province_code": "ES-BA",
        "province_name": "Badajoz",
        "autonomous_community": "Extremadura",
        "capital": "Badajoz",
        "population": 673559,
        "area_km2": 21766,
        "coordinates": {"latitude": 38.8794, "longitude": -6.9707},
        "tourism_data": {
            "peak_season": [3, 4, 5, 10, 11],
            "main_attractions": ["Mérida", "Olivenza", "Zafra"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_badajoz_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CC",
        "province_name": "Cáceres",
        "autonomous_community": "Extremadura",
        "capital": "Cáceres",
        "population": 390818,
        "area_km2": 19868,
        "coordinates": {"latitude": 39.4753, "longitude": -6.3724},
        "tourism_data": {
            "peak_season": [3, 4, 5, 10, 11],
            "main_attractions": ["Cáceres", "Trujillo", "Guadalupe", "Garganta la Olla"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_caceres_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    
    # GALICIA (4 provinces)
    {
        "province_code": "ES-C",
        "province_name": "A Coruña",
        "autonomous_community": "Galicia",
        "capital": "A Coruña",
        "population": 1121344,
        "area_km2": 7950,
        "coordinates": {"latitude": 43.3623, "longitude": -8.4115},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Santiago de Compostela", "A Coruña", "Costa da Morte"],
            "climate_type": "oceánico",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_coruna_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-LU",
        "province_name": "Lugo",
        "autonomous_community": "Galicia",
        "capital": "Lugo",
        "population": 329943,
        "area_km2": 9856,
        "coordinates": {"latitude": 43.0097, "longitude": -7.5567},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Muralla de Lugo", "Playa de las Catedrales", "Os Ancares"],
            "climate_type": "oceánico",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_lugo_v3",
            "data_coverage": 0.75,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-OR",
        "province_name": "Ourense",
        "autonomous_community": "Galicia",
        "capital": "Ourense",
        "population": 307651,
        "area_km2": 7273,
        "coordinates": {"latitude": 42.3359, "longitude": -7.8640},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Termas", "Ribeira Sacra", "Allariz"],
            "climate_type": "oceánico_interior",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_ourense_v3",
            "data_coverage": 0.70,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-PO",
        "province_name": "Pontevedra",
        "autonomous_community": "Galicia",
        "capital": "Pontevedra",
        "population": 944346,
        "area_km2": 4495,
        "coordinates": {"latitude": 42.4296, "longitude": -8.6490},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Vigo", "Pontevedra", "Rías Baixas", "Islas Cíes"],
            "climate_type": "oceánico",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_pontevedra_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    
    # LA RIOJA (1 province)
    {
        "province_code": "ES-LO",
        "province_name": "La Rioja",
        "autonomous_community": "La Rioja",
        "capital": "Logroño",
        "population": 315675,
        "area_km2": 5045,
        "coordinates": {"latitude": 42.4627, "longitude": -2.4450},
        "tourism_data": {
            "peak_season": [4, 5, 6, 9, 10],
            "main_attractions": ["Logroño", "Haro", "San Millán", "Ruta del vino"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_rioja_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    
    # MADRID (1 province)
    {
        "province_code": "ES-M",
        "province_name": "Madrid",
        "autonomous_community": "Comunidad de Madrid",
        "capital": "Madrid",
        "population": 6685471,
        "area_km2": 8028,
        "coordinates": {"latitude": 40.4168, "longitude": -3.7038},
        "tourism_data": {
            "peak_season": [3, 4, 5, 9, 10, 11],
            "main_attractions": ["Museo del Prado", "Palacio Real", "Retiro", "Gran Vía"],
            "climate_type": "continental_mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_madrid_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    
    # MURCIA (1 province)
    {
        "province_code": "ES-MU",
        "province_name": "Murcia",
        "autonomous_community": "Región de Murcia",
        "capital": "Murcia",
        "population": 1511251,
        "area_km2": 11314,
        "coordinates": {"latitude": 37.9922, "longitude": -1.1307},
        "tourism_data": {
            "peak_season": [5, 6, 7, 8, 9, 10],
            "main_attractions": ["Cartagena", "Mar Menor", "Caravaca de la Cruz"],
            "climate_type": "mediterráneo_semiárido",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_murcia_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    
    # NAVARRA (1 province)
    {
        "province_code": "ES-NA",
        "province_name": "Navarra",
        "autonomous_community": "Comunidad Foral de Navarra",
        "capital": "Pamplona",
        "population": 661197,
        "area_km2": 10391,
        "coordinates": {"latitude": 42.8125, "longitude": -1.6458},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Pamplona", "Sanfermines", "Bardenas Reales", "Camino de Santiago"],
            "climate_type": "continental_oceánico",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_navarra_v3",
            "data_coverage": 0.85,
            "last_training": datetime.now()
        }
    },
    
    # PAÍS VASCO (3 provinces)
    {
        "province_code": "ES-VI",
        "province_name": "Álava",
        "autonomous_community": "País Vasco",
        "capital": "Vitoria-Gasteiz",
        "population": 333681,
        "area_km2": 3037,
        "coordinates": {"latitude": 42.8466, "longitude": -2.6717},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Vitoria-Gasteiz", "Rioja Alavesa", "Salinas de Añana"],
            "climate_type": "oceánico_continental",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_alava_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-SS",
        "province_name": "Gipuzkoa",
        "autonomous_community": "País Vasco",
        "capital": "Donostia-San Sebastián",
        "population": 720592,
        "area_km2": 1980,
        "coordinates": {"latitude": 43.3183, "longitude": -1.9812},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["San Sebastián", "Getaria", "Hondarribia", "Zarautz"],
            "climate_type": "oceánico",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_gipuzkoa_v3",
            "data_coverage": 0.90,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-BI",
        "province_name": "Bizkaia",
        "autonomous_community": "País Vasco",
        "capital": "Bilbao",
        "population": 1152651,
        "area_km2": 2217,
        "coordinates": {"latitude": 43.2627, "longitude": -2.9253},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Bilbao", "Guggenheim", "Guernica", "Costa vasca"],
            "climate_type": "oceánico",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_bizkaia_v3",
            "data_coverage": 0.95,
            "last_training": datetime.now()
        }
    },
    
    # COMUNIDAD VALENCIANA (3 provinces)
    {
        "province_code": "ES-A",
        "province_name": "Alicante",
        "autonomous_community": "Comunidad Valenciana",
        "capital": "Alicante",
        "population": 1879888,
        "area_km2": 5817,
        "coordinates": {"latitude": 38.3452, "longitude": -0.4810},
        "tourism_data": {
            "peak_season": [5, 6, 7, 8, 9, 10],
            "main_attractions": ["Benidorm", "Alicante", "Elche", "Costa Blanca"],
            "climate_type": "mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_alicante_v3",
            "data_coverage": 0.95,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-CS",
        "province_name": "Castellón",
        "autonomous_community": "Comunidad Valenciana",
        "capital": "Castellón de la Plana",
        "population": 579962,
        "area_km2": 6632,
        "coordinates": {"latitude": 39.9864, "longitude": -0.0513},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Peñíscola", "Morella", "Costa del Azahar"],
            "climate_type": "mediterráneo",
            "accessibility_level": "alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_castellon_v3",
            "data_coverage": 0.80,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-V",
        "province_name": "Valencia",
        "autonomous_community": "Comunidad Valenciana",
        "capital": "Valencia",
        "population": 2591081,
        "area_km2": 10806,
        "coordinates": {"latitude": 39.4699, "longitude": -0.3763},
        "tourism_data": {
            "peak_season": [3, 4, 5, 6, 7, 8, 9, 10],
            "main_attractions": ["Valencia", "Sagunto", "Xàtiva", "Cullera"],
            "climate_type": "mediterráneo",
            "accessibility_level": "muy_alta"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_valencia_v3",
            "data_coverage": 0.98,
            "last_training": datetime.now()
        }
    },
    
    # CIUDADES AUTÓNOMAS (2)
    {
        "province_code": "ES-CE",
        "province_name": "Ceuta",
        "autonomous_community": "Ceuta",
        "capital": "Ceuta",
        "population": 84777,
        "area_km2": 19,
        "coordinates": {"latitude": 35.8894, "longitude": -5.3213},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Monte Hacho", "Murallas Reales", "Playa del Chorrillo"],
            "climate_type": "mediterráneo_subtropical",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_ceuta_v3",
            "data_coverage": 0.60,
            "last_training": datetime.now()
        }
    },
    {
        "province_code": "ES-ML",
        "province_name": "Melilla",
        "autonomous_community": "Melilla",
        "capital": "Melilla",
        "population": 87076,
        "area_km2": 12,
        "coordinates": {"latitude": 35.2919, "longitude": -2.9380},
        "tourism_data": {
            "peak_season": [6, 7, 8, 9],
            "main_attractions": ["Ciudad antigua", "Fortaleza de la Purísima", "Playa de los Cárabos"],
            "climate_type": "mediterráneo_subtropical",
            "accessibility_level": "media"
        },
        "ml_metadata": {
            "forecasting_model_id": "prophet_melilla_v3",
            "data_coverage": 0.60,
            "last_training": datetime.now()
        }
    }
]


async def get_mongodb_client(mongodb_uri: str = None) -> AsyncIOMotorClient:
    """
    Get MongoDB client with automatic credential encoding for special characters
    
    Args:
        mongodb_uri: MongoDB connection string (optional, uses env if not provided)
    
    Returns:
        AsyncIOMotorClient: Connected MongoDB client
    """
    if not mongodb_uri:
        mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/tui_agent")
    
    # Handle special characters in credentials (RFC 3986 fix)
    if "://" in mongodb_uri and "@" in mongodb_uri:
        try:
            protocol_part, rest = mongodb_uri.split("://", 1)
            if "@" in rest:
                credentials_part, host_part = rest.rsplit("@", 1)
                if ":" in credentials_part:
                    username, password = credentials_part.split(":", 1)
                    username_encoded = quote_plus(username)
                    password_encoded = quote_plus(password)
                    mongodb_uri = f"{protocol_part}://{username_encoded}:{password_encoded}@{host_part}"
                    logger.info("Applied RFC 3986 encoding to MongoDB credentials")
        except Exception as e:
            logger.warning(f"Could not encode MongoDB credentials: {e}")
    
    try:
        client = AsyncIOMotorClient(mongodb_uri, serverSelectionTimeoutMS=5000)
        # Test connection
        await client.admin.command('ping')
        logger.info("✅ MongoDB connection successful")
        return client
    except Exception as e:
        logger.error(f"❌ MongoDB connection failed: {e}")
        raise


async def load_provinces(mongodb_uri: str = None) -> bool:
    """
    Load all 50 Spanish provinces + 2 autonomous cities into MongoDB
    
    Args:
        mongodb_uri: MongoDB connection string (optional)
        
    Returns:
        bool: True if successful, False otherwise
    """
    logger.info("🇪🇸 Starting to load Spanish provinces into MongoDB...")
    
    try:
        # Connect to MongoDB
        client = await get_mongodb_client(mongodb_uri)
        db = client.tui_agent
        provinces_collection = db.provinces
        
        # Clear existing provinces
        await provinces_collection.delete_many({})
        logger.info("🗑️ Cleared existing provinces collection")
        
        # Insert all provinces
        result = await provinces_collection.insert_many(SPAIN_PROVINCES)
        inserted_count = len(result.inserted_ids)
        
        logger.info(f"✅ Successfully loaded {inserted_count} Spanish provinces")
        
        # Create indexes
        await provinces_collection.create_index("province_code", unique=True)
        await provinces_collection.create_index("autonomous_community")
        await provinces_collection.create_index([("coordinates", "2dsphere")])  # Geospatial index
        
        logger.info("✅ Created province indexes")
        
        # Verify data
        total_provinces = await provinces_collection.count_documents({})
        logger.info(f"📊 Total provinces in database: {total_provinces}")
        
        # Show sample by autonomous communities
        autonomous_communities = await provinces_collection.distinct("autonomous_community")
        logger.info(f"🏛️ Autonomous communities loaded: {len(autonomous_communities)}")
        
        for ac in sorted(autonomous_communities):
            count = await provinces_collection.count_documents({"autonomous_community": ac})
            logger.info(f"   - {ac}: {count} provinces")
        
        await client.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Error loading provinces: {e}")
        return False


async def verify_provinces_coverage() -> bool:
    """
    Verify that all 50 provinces + 2 autonomous cities are correctly loaded
    
    Returns:
        bool: True if all provinces are loaded correctly
    """
    logger.info("🔍 Verifying provinces coverage...")
    
    try:
        client = await get_mongodb_client()
        db = client.tui_agent
        provinces_collection = db.provinces
        
        # Expected totals
        expected_total = 52  # 50 provinces + 2 autonomous cities
        expected_acs = 17    # 17 autonomous communities
        
        # Verify total count
        total_provinces = await provinces_collection.count_documents({})
        if total_provinces != expected_total:
            logger.error(f"❌ Expected {expected_total} provinces, found {total_provinces}")
            return False
        
        # Verify autonomous communities
        autonomous_communities = await provinces_collection.distinct("autonomous_community")
        if len(autonomous_communities) != expected_acs:
            logger.error(f"❌ Expected {expected_acs} autonomous communities, found {len(autonomous_communities)}")
            return False
        
        # Verify critical provinces for tourism
        critical_provinces = [
            "ES-M",   # Madrid
            "ES-B",   # Barcelona
            "ES-SE",  # Sevilla
            "ES-GR",  # Granada
            "ES-TF",  # Tenerife
            "ES-GC",  # Las Palmas
            "ES-PM",  # Baleares
            "ES-BI",  # Bizkaia (Bilbao)
            "ES-V",   # Valencia
            "ES-A",   # Alicante
        ]
        
        for province_code in critical_provinces:
            province = await provinces_collection.find_one({"province_code": province_code})
            if not province:
                logger.error(f"❌ Critical province {province_code} not found")
                return False
        
        logger.info("✅ All provinces coverage verified successfully")
        logger.info(f"   - Total provinces: {total_provinces}/52 ✅")
        logger.info(f"   - Autonomous communities: {len(autonomous_communities)}/17 ✅")
        logger.info(f"   - Critical provinces: {len(critical_provinces)}/10 ✅")
        
        await client.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Error verifying provinces coverage: {e}")
        return False


async def main():
    """Main function to load and verify provinces"""
    logger.info("🚀 TUI Agent v3.0 - Loading Spanish Provinces")
    logger.info("=" * 60)
    
    # Load provinces
    success = await load_provinces()
    if not success:
        logger.error("❌ Failed to load provinces")
        return False
    
    # Verify coverage
    verified = await verify_provinces_coverage()
    if not verified:
        logger.error("❌ Failed to verify provinces coverage")
        return False
    
    logger.info("=" * 60)
    logger.info("🎉 SUCCESS: All 50 Spanish provinces + 2 autonomous cities loaded!")
    logger.info("🇪🇸 TUI Agent v3.0 now has complete Spain coverage")
    return True


if __name__ == "__main__":
    asyncio.run(main())