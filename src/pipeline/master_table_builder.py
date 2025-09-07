"""
MasterTableBuilder - Tablón Master TUI Agent
Genera tabla pre-computada con 624 combinaciones (52 provincias × 12 meses)
Basado en especificaciones TablonMaster.md v1.0
"""
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from pymongo import MongoClient
from urllib.parse import quote_plus
import asyncio
import time
from dataclasses import dataclass

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ProvinceRecommendation:
    """Estructura de recomendación por provincia-mes"""
    province: str
    month: int
    month_name: str
    
    # Forecasting data
    occupancy_percentage: float
    demand_level: str  # bajo, medio, alto
    
    # Weather data
    avg_temperature: float
    min_temperature: float
    max_temperature: float
    avg_precipitation: float
    climate_category: str  # frio, templado, caliente
    
    # Places data (top 5 por categoría)
    top_places: Dict[str, List[Dict]]  # categoria: [lugares]
    overall_rating: float
    
    # Events data
    events_count: int
    top_events: List[Dict]
    
    # Computed scores
    tourist_density_score: float  # 0-1 (0=menos turistas)
    climate_comfort_score: float  # 0-1 (1=templado ideal)
    cultural_richness_score: float  # 0-1
    overall_score: float  # Score combinado


class MasterTableBuilder:
    """
    Constructor del Tablón Master pre-computado
    Genera 624 registros (52 provincias × 12 meses) con toda la información
    necesaria para responder los 6 escenarios del equipo instantáneamente
    """
    
    def __init__(self, mongodb_uri: str = None):
        self.mongodb_uri = mongodb_uri or "mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@161.132.53.129:27017/admin"
        self.client = None
        self.db = None
        self.master_recommendations = []
        
        # Configuración de categorías climáticas
        self.climate_ranges = {
            'frio': {'min': 0, 'max': 15},
            'templado': {'min': 15, 'max': 25}, 
            'caliente': {'min': 25, 'max': 40}
        }
        
        # Configuración de niveles de demanda
        self.demand_thresholds = {
            'bajo': 40,     # < 40% ocupación 
            'medio': 70,    # 40-70% ocupación
            'alto': 100     # > 70% ocupación
        }
        
        # Categorías de lugares principales
        self.place_categories = [
            'restaurant', 'tourist_attraction', 'museum', 
            'park', 'shopping_mall', 'church', 'beach'
        ]

    def connect_mongodb(self):
        """Conectar a MongoDB"""
        try:
            username = quote_plus('TFM_TUI')
            password = quote_plus('C0ntr@s3ñ@_TFM2025')
            uri = f'mongodb://{username}:{password}@161.132.53.129:27017/admin'
            
            self.client = MongoClient(uri)
            self.db = self.client['tui_agent']
            
            # Test connection
            self.db.admin.command('ping')
            logger.info("✅ Conexión MongoDB exitosa")
            
        except Exception as e:
            logger.error(f"❌ Error conexión MongoDB: {e}")
            raise

    def get_provinces_list(self) -> List[str]:
        """Obtener lista de 52 provincias españolas"""
        provinces = [
            # ANDALUCÍA (8)
            'almería', 'cádiz', 'córdoba', 'granada', 'huelva', 'jaén', 'málaga', 'sevilla',
            
            # ARAGÓN (3)  
            'huesca', 'teruel', 'zaragoza',
            
            # ASTURIAS (1)
            'asturias',
            
            # BALEARES (1)
            'baleares',
            
            # CANARIAS (2)
            'santa_cruz_tenerife', 'las_palmas',
            
            # CANTABRIA (1)
            'cantabria',
            
            # CASTILLA-LA MANCHA (5)
            'albacete', 'ciudad_real', 'cuenca', 'guadalajara', 'toledo',
            
            # CASTILLA Y LEÓN (9)
            'ávila', 'burgos', 'león', 'palencia', 'salamanca', 'segovia', 'soria', 'valladolid', 'zamora',
            
            # CATALUÑA (4)
            'barcelona', 'girona', 'lleida', 'tarragona',
            
            # EXTREMADURA (2)
            'badajoz', 'cáceres',
            
            # GALICIA (4)
            'a_coruña', 'lugo', 'ourense', 'pontevedra',
            
            # LA RIOJA (1)
            'la_rioja',
            
            # MADRID (1)
            'madrid',
            
            # MURCIA (1)
            'murcia',
            
            # NAVARRA (1)
            'navarra',
            
            # PAÍS VASCO (3)
            'álava', 'gipuzkoa', 'bizkaia',
            
            # VALENCIA (3)
            'alicante', 'castellón', 'valencia',
            
            # CIUDADES AUTÓNOMAS (2)
            'ceuta', 'melilla'
        ]
        return provinces

    def get_forecasting_data(self, province: str, month: int) -> Dict:
        """Obtener datos de forecasting para provincia-mes"""
        try:
            # Buscar datos históricos de ocupación
            pipeline = [
                {
                    '$match': {
                        'provincia': {'$regex': province, '$options': 'i'}
                    }
                },
                {
                    '$project': {
                        'month': {'$month': {'$dateFromString': {'dateString': '$fecha'}}},
                        'ocupacion_porcentaje': 1
                    }
                },
                {
                    '$match': {'month': month}
                },
                {
                    '$group': {
                        '_id': None,
                        'avg_occupancy': {'$avg': '$ocupacion_porcentaje'},
                        'count': {'$sum': 1}
                    }
                }
            ]
            
            result = list(self.db.forecasting.aggregate(pipeline))
            
            if result:
                avg_occupancy = result[0]['avg_occupancy']
                
                # Determinar nivel de demanda
                if avg_occupancy < self.demand_thresholds['bajo']:
                    demand_level = 'bajo'
                elif avg_occupancy < self.demand_thresholds['medio']:
                    demand_level = 'medio'
                else:
                    demand_level = 'alto'
                
                return {
                    'occupancy_percentage': round(avg_occupancy, 1),
                    'demand_level': demand_level,
                    'data_points': result[0]['count']
                }
            else:
                # Fallback con datos simulados
                return {
                    'occupancy_percentage': 45.0,
                    'demand_level': 'medio',
                    'data_points': 0
                }
                
        except Exception as e:
            logger.warning(f"Error forecasting {province}-{month}: {e}")
            return {
                'occupancy_percentage': 45.0,
                'demand_level': 'medio', 
                'data_points': 0
            }

    def get_weather_data(self, province: str, month: int) -> Dict:
        """Obtener datos de clima para provincia-mes"""
        try:
            weather_doc = self.db.weather.find_one({
                'province': {'$regex': province, '$options': 'i'},
                'month': month
            })
            
            if weather_doc:
                avg_temp = weather_doc.get('avg_temp', 20.0)
                avg_prec = weather_doc.get('avg_prec', 50.0)
                
                # Calcular temperaturas mín/máx estimadas
                min_temp = avg_temp - 5
                max_temp = avg_temp + 5
                
                # Determinar categoría climática
                climate_category = 'templado'  # default
                for category, range_vals in self.climate_ranges.items():
                    if range_vals['min'] <= avg_temp <= range_vals['max']:
                        climate_category = category
                        break
                
                return {
                    'avg_temperature': round(avg_temp, 1),
                    'min_temperature': round(min_temp, 1),
                    'max_temperature': round(max_temp, 1),
                    'avg_precipitation': round(avg_prec, 1),
                    'climate_category': climate_category
                }
            else:
                # Fallback datos simulados basados en mes
                seasonal_temps = {
                    1: 8, 2: 10, 3: 14, 4: 18, 5: 22, 6: 26,
                    7: 30, 8: 29, 9: 25, 10: 19, 11: 13, 12: 9
                }
                
                avg_temp = seasonal_temps.get(month, 20)
                return {
                    'avg_temperature': avg_temp,
                    'min_temperature': avg_temp - 5,
                    'max_temperature': avg_temp + 5,
                    'avg_precipitation': 45.0,
                    'climate_category': 'templado'
                }
                
        except Exception as e:
            logger.warning(f"Error weather {province}-{month}: {e}")
            return {
                'avg_temperature': 20.0,
                'min_temperature': 15.0,
                'max_temperature': 25.0,
                'avg_precipitation': 45.0,
                'climate_category': 'templado'
            }

    def get_places_data(self, province: str) -> Dict:
        """Obtener top places por categoría para la provincia"""
        try:
            top_places = {}
            overall_ratings = []
            
            for category in self.place_categories:
                # Buscar top 5 lugares por categoría
                pipeline = [
                    {
                        '$match': {
                            'province_id': {'$regex': province, '$options': 'i'},
                            'category_key': category
                        }
                    },
                    {
                        '$sort': {'rating': -1}
                    },
                    {
                        '$limit': 5
                    },
                    {
                        '$project': {
                            'name': 1,
                            'rating': 1,
                            'review_count': 1,
                            'place_summary': 1
                        }
                    }
                ]
                
                places = list(self.db.places.aggregate(pipeline))
                if places:
                    top_places[category] = places
                    overall_ratings.extend([p['rating'] for p in places if p.get('rating')])
            
            overall_rating = np.mean(overall_ratings) if overall_ratings else 4.0
            
            return {
                'top_places': top_places,
                'overall_rating': round(overall_rating, 2)
            }
            
        except Exception as e:
            logger.warning(f"Error places {province}: {e}")
            return {
                'top_places': {},
                'overall_rating': 4.0
            }

    def get_events_data(self, province: str, month: int) -> Dict:
        """Obtener eventos para provincia-mes"""
        try:
            # Buscar eventos que ocurren en el mes especificado
            month_names = [
                'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
                'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'
            ]
            
            month_name = month_names[month - 1]
            
            pipeline = [
                {
                    '$match': {
                        'province': {'$regex': province, '$options': 'i'},
                        '$or': [
                            {'dates': {'$regex': month_name, '$options': 'i'}},
                            {'dates': {'$regex': f'{month:02d}', '$options': 'i'}}
                        ]
                    }
                },
                {
                    '$limit': 10
                },
                {
                    '$project': {
                        'name': 1,
                        'description': 1,
                        'dates': 1
                    }
                }
            ]
            
            events = list(self.db.events.aggregate(pipeline))
            
            return {
                'events_count': len(events),
                'top_events': events[:5]  # Top 5 eventos
            }
            
        except Exception as e:
            logger.warning(f"Error events {province}-{month}: {e}")
            return {
                'events_count': 0,
                'top_events': []
            }

    def compute_scores(self, data: Dict) -> Dict:
        """Computar scores para ranking"""
        try:
            # Tourist density score (inverso de ocupación)
            occupancy = data.get('occupancy_percentage', 50)
            tourist_density_score = max(0, (100 - occupancy) / 100)
            
            # Climate comfort score (templado es mejor)
            avg_temp = data.get('avg_temperature', 20)
            if 18 <= avg_temp <= 24:
                climate_comfort_score = 1.0
            elif 15 <= avg_temp <= 27:
                climate_comfort_score = 0.8
            elif 10 <= avg_temp <= 30:
                climate_comfort_score = 0.6
            else:
                climate_comfort_score = 0.3
                
            # Cultural richness score (basado en eventos y lugares)
            events_count = data.get('events_count', 0)
            places_count = sum(len(places) for places in data.get('top_places', {}).values())
            cultural_richness_score = min(1.0, (events_count * 0.1 + places_count * 0.05))
            
            # Overall score (ponderado)
            overall_score = (
                tourist_density_score * 0.3 +
                climate_comfort_score * 0.4 +
                cultural_richness_score * 0.3
            )
            
            return {
                'tourist_density_score': round(tourist_density_score, 3),
                'climate_comfort_score': round(climate_comfort_score, 3), 
                'cultural_richness_score': round(cultural_richness_score, 3),
                'overall_score': round(overall_score, 3)
            }
            
        except Exception as e:
            logger.warning(f"Error computing scores: {e}")
            return {
                'tourist_density_score': 0.5,
                'climate_comfort_score': 0.5,
                'cultural_richness_score': 0.5,
                'overall_score': 0.5
            }

    def build_recommendation(self, province: str, month: int) -> ProvinceRecommendation:
        """Construir recomendación completa para provincia-mes"""
        try:
            logger.info(f"🔄 Procesando {province} - Mes {month}")
            
            # Obtener datos de todas las fuentes
            forecasting_data = self.get_forecasting_data(province, month)
            weather_data = self.get_weather_data(province, month)
            places_data = self.get_places_data(province)
            events_data = self.get_events_data(province, month)
            
            # Combinar todos los datos
            combined_data = {
                **forecasting_data,
                **weather_data,
                **places_data,
                **events_data
            }
            
            # Computar scores
            scores = self.compute_scores(combined_data)
            combined_data.update(scores)
            
            # Crear recomendación
            month_names = [
                'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
                'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'
            ]
            
            recommendation = ProvinceRecommendation(
                province=province,
                month=month,
                month_name=month_names[month - 1],
                occupancy_percentage=combined_data['occupancy_percentage'],
                demand_level=combined_data['demand_level'],
                avg_temperature=combined_data['avg_temperature'],
                min_temperature=combined_data['min_temperature'],
                max_temperature=combined_data['max_temperature'],
                avg_precipitation=combined_data['avg_precipitation'],
                climate_category=combined_data['climate_category'],
                top_places=combined_data['top_places'],
                overall_rating=combined_data['overall_rating'],
                events_count=combined_data['events_count'],
                top_events=combined_data['top_events'],
                tourist_density_score=combined_data['tourist_density_score'],
                climate_comfort_score=combined_data['climate_comfort_score'],
                cultural_richness_score=combined_data['cultural_richness_score'],
                overall_score=combined_data['overall_score']
            )
            
            return recommendation
            
        except Exception as e:
            logger.error(f"❌ Error building recommendation {province}-{month}: {e}")
            raise

    def build_master_table(self) -> List[ProvinceRecommendation]:
        """Construir tabla master completa (624 registros)"""
        logger.info("🚀 INICIANDO CONSTRUCCIÓN TABLÓN MASTER")
        start_time = time.time()
        
        try:
            # Conectar a MongoDB
            self.connect_mongodb()
            
            # Obtener provincias
            provinces = self.get_provinces_list()
            logger.info(f"📍 Procesando {len(provinces)} provincias × 12 meses = {len(provinces) * 12} combinaciones")
            
            recommendations = []
            total_combinations = len(provinces) * 12
            processed = 0
            
            for province in provinces:
                for month in range(1, 13):
                    try:
                        recommendation = self.build_recommendation(province, month)
                        recommendations.append(recommendation)
                        processed += 1
                        
                        # Progress reporting cada 50 registros
                        if processed % 50 == 0:
                            progress = (processed / total_combinations) * 100
                            elapsed = time.time() - start_time
                            eta = (elapsed / processed) * (total_combinations - processed)
                            logger.info(f"⏳ Progreso: {processed}/{total_combinations} ({progress:.1f}%) - ETA: {eta/60:.1f}min")
                            
                    except Exception as e:
                        logger.error(f"❌ Error procesando {province}-{month}: {e}")
                        continue
            
            self.master_recommendations = recommendations
            elapsed_time = time.time() - start_time
            
            logger.info(f"✅ TABLÓN MASTER COMPLETADO")
            logger.info(f"📊 Total registros: {len(recommendations)}")
            logger.info(f"⏱️ Tiempo total: {elapsed_time/60:.1f} minutos")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"❌ Error crítico en build_master_table: {e}")
            raise
        finally:
            if self.client:
                self.client.close()

    def save_to_mongodb(self, recommendations: List[ProvinceRecommendation]):
        """Guardar tablón master en MongoDB"""
        try:
            logger.info("💾 Guardando Tablón Master en MongoDB...")
            
            # Conectar si es necesario
            if not self.client:
                self.connect_mongodb()
            
            # Convertir a documentos MongoDB
            documents = []
            for rec in recommendations:
                doc = {
                    'province': rec.province,
                    'month': rec.month,
                    'month_name': rec.month_name,
                    'forecasting': {
                        'occupancy_percentage': rec.occupancy_percentage,
                        'demand_level': rec.demand_level
                    },
                    'weather': {
                        'avg_temperature': rec.avg_temperature,
                        'min_temperature': rec.min_temperature,
                        'max_temperature': rec.max_temperature,
                        'avg_precipitation': rec.avg_precipitation,
                        'climate_category': rec.climate_category
                    },
                    'places': {
                        'top_places': rec.top_places,
                        'overall_rating': rec.overall_rating
                    },
                    'events': {
                        'events_count': rec.events_count,
                        'top_events': rec.top_events
                    },
                    'scores': {
                        'tourist_density_score': rec.tourist_density_score,
                        'climate_comfort_score': rec.climate_comfort_score,
                        'cultural_richness_score': rec.cultural_richness_score,
                        'overall_score': rec.overall_score
                    },
                    'created_at': datetime.utcnow(),
                    'version': '1.0'
                }
                documents.append(doc)
            
            # Limpiar colección existente
            self.db.master_recommendations.delete_many({})
            
            # Insertar nuevos documentos
            result = self.db.master_recommendations.insert_many(documents)
            
            # Crear índices para optimizar queries
            self.db.master_recommendations.create_index([('province', 1), ('month', 1)])
            self.db.master_recommendations.create_index([('scores.overall_score', -1)])
            self.db.master_recommendations.create_index([('weather.climate_category', 1)])
            self.db.master_recommendations.create_index([('forecasting.demand_level', 1)])
            
            logger.info(f"✅ Guardados {len(result.inserted_ids)} registros en master_recommendations")
            
        except Exception as e:
            logger.error(f"❌ Error guardando en MongoDB: {e}")
            raise


# Función principal de ejecución
async def main():
    """Función principal para construir el Tablón Master"""
    try:
        logger.info("🚀 INICIANDO MASTER TABLE BUILDER")
        
        # Crear builder
        builder = MasterTableBuilder()
        
        # Construir tabla master
        recommendations = builder.build_master_table()
        
        # Guardar en MongoDB
        builder.save_to_mongodb(recommendations)
        
        logger.info("🏆 TABLÓN MASTER COMPLETADO EXITOSAMENTE")
        
        return recommendations
        
    except Exception as e:
        logger.error(f"❌ Error crítico en main: {e}")
        raise


if __name__ == "__main__":
    # Ejecutar construcción del tablón master
    asyncio.run(main())