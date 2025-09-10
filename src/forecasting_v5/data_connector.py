# MongoDB Data Connector V5.0
# Date: 04 September 2025
# Purpose: Connect forecasting models with real INE data (20,097 records)

import logging
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

class MongoDataConnector:
    """
    Conector para datos INE reales desde MongoDB
    Optimizado para colección 'forecasting' con 20,097 registros
    """
    
    def __init__(self, connection_string: str = "mongodb://TFM_TUI:C0ntr%40s3%C3%B1%40_TFM2025@161.132.53.129:27017/admin", database_name: str = "tui_agent"):
        self.connection_string = connection_string
        self.database_name = database_name
        self.client = None
        self.db = None
        self.logger = self._setup_logger()
        self.connect()
    
    def _setup_logger(self):
        """Setup logging for the connector"""
        logger = logging.getLogger("MongoDataConnector")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def connect(self) -> bool:
        """Conectar a MongoDB"""
        try:
            self.logger.info(f"🔌 Conectando a MongoDB: {self.connection_string}")
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            
            # Test connection
            self.client.server_info()
            
            self.db = self.client[self.database_name]
            self.logger.info(f"✅ Conectado a base de datos: {self.database_name}")
            
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.logger.error(f"❌ Error conexión MongoDB: {e}")
            return False
        except Exception as e:
            self.logger.error(f"❌ Error inesperado conectando: {e}")
            return False
    
    def load_forecasting_data(self, limit: Optional[int] = None) -> pd.DataFrame:
        """
        Cargar datos de la colección 'forecasting'
        
        Args:
            limit: Limitar número de registros (None = todos los 20,097)
            
        Returns:
            DataFrame con columnas: provincia, fecha, ocupacion_porcentaje
        """
        try:
            if not self.client:
                self.logger.error("❌ No hay conexión a MongoDB")
                return pd.DataFrame()
            
            collection = self.db['forecasting']
            
            # Verificar que existe la colección
            if 'forecasting' not in self.db.list_collection_names():
                self.logger.error("❌ Colección 'forecasting' no existe")
                return pd.DataFrame()
            
            # Contar documentos totales
            total_docs = collection.count_documents({})
            self.logger.info(f"📊 Colección 'forecasting': {total_docs} documentos disponibles")
            
            # Cargar datos
            query = {}
            cursor = collection.find(query).limit(limit) if limit else collection.find(query)
            
            # Convertir a lista
            docs = list(cursor)
            
            if not docs:
                self.logger.warning("⚠️ No se encontraron datos en 'forecasting'")
                return pd.DataFrame()
            
            # Convertir a DataFrame
            df = pd.DataFrame(docs)
            
            # Verificar estructura esperada
            required_columns = ['provincia', 'fecha', 'ocupacion_porcentaje']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                self.logger.error(f"❌ Faltan columnas: {missing_columns}")
                self.logger.info(f"📋 Columnas disponibles: {list(df.columns)}")
                return pd.DataFrame()
            
            # Limpiar y procesar datos
            df = self._process_forecasting_data(df)
            
            self.logger.info(f"✅ Datos cargados: {len(df)} registros de {df['provincia'].nunique()} provincias")
            
            return df
            
        except Exception as e:
            self.logger.error(f"❌ Error cargando datos forecasting: {e}")
            return pd.DataFrame()
    
    def _process_forecasting_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Procesar datos para formato compatible con modelos ML
        
        Convierte formato MongoDB a formato Prophet/ARIMA:
        - provincia, fecha, ocupacion_porcentaje → provincia, ds, y
        """
        try:
            # Crear copia para no modificar original
            processed_df = df.copy()
            
            # Convertir fecha string a datetime
            # Formato esperado: "01-01-1999" (DD-MM-YYYY)
            processed_df['fecha'] = pd.to_datetime(processed_df['fecha'], format='%d-%m-%Y')
            
            # Renombrar columnas para compatibilidad con Prophet/ARIMA
            processed_df = processed_df.rename(columns={
                'fecha': 'ds',  # Date column (Prophet standard)
                'ocupacion_porcentaje': 'y'  # Value column (Prophet standard)
            })
            
            # Ordenar por provincia y fecha
            processed_df = processed_df.sort_values(['provincia', 'ds']).reset_index(drop=True)
            
            # Eliminar _id si existe
            if '_id' in processed_df.columns:
                processed_df = processed_df.drop('_id', axis=1)
            
            # Validar datos
            processed_df = processed_df.dropna(subset=['provincia', 'ds', 'y'])
            
            # Filtrar valores extremos
            Q1 = processed_df['y'].quantile(0.01)
            Q99 = processed_df['y'].quantile(0.99)
            processed_df = processed_df[(processed_df['y'] >= Q1) & (processed_df['y'] <= Q99)]
            
            self.logger.info(f"🧹 Datos procesados: {len(processed_df)} registros válidos")
            
            return processed_df[['provincia', 'ds', 'y']]
            
        except Exception as e:
            self.logger.error(f"❌ Error procesando datos: {e}")
            return pd.DataFrame()
    
    def get_provinces_info(self) -> Dict:
        """
        Obtener información de cobertura provincial
        """
        try:
            df = self.load_forecasting_data()
            
            if df.empty:
                return {'error': 'No hay datos disponibles'}
            
            provinces_info = df.groupby('provincia').agg({
                'y': ['count', 'mean', 'std', 'min', 'max'],
                'ds': ['min', 'max']
            }).round(2)
            
            # Flatten column names
            provinces_info.columns = ['count', 'mean_occupancy', 'std_occupancy', 'min_occupancy', 'max_occupancy', 'date_start', 'date_end']
            
            # Convert to dict
            provinces_dict = {}
            for provincia in provinces_info.index:
                provinces_dict[provincia] = {
                    'records': int(provinces_info.loc[provincia, 'count']),
                    'avg_occupancy': float(provinces_info.loc[provincia, 'mean_occupancy']),
                    'std_occupancy': float(provinces_info.loc[provincia, 'std_occupancy']),
                    'occupancy_range': [
                        float(provinces_info.loc[provincia, 'min_occupancy']),
                        float(provinces_info.loc[provincia, 'max_occupancy'])
                    ],
                    'date_range': [
                        str(provinces_info.loc[provincia, 'date_start']),
                        str(provinces_info.loc[provincia, 'date_end'])
                    ]
                }
            
            summary = {
                'total_provinces': len(provinces_dict),
                'total_records': len(df),
                'date_range': [str(df['ds'].min()), str(df['ds'].max())],
                'provinces': provinces_dict
            }
            
            self.logger.info(f"📊 Información generada: {len(provinces_dict)} provincias")
            
            return summary
            
        except Exception as e:
            self.logger.error(f"❌ Error obteniendo info provincias: {e}")
            return {'error': f'Error: {e}'}
    
    def get_province_data(self, provincia: str) -> pd.DataFrame:
        """
        Obtener datos específicos de una provincia
        Usa province_name_standard para queries optimizadas
        """
        try:
            if not self.client:
                self.logger.error("❌ No hay conexión a MongoDB")
                return pd.DataFrame()
            
            collection = self.db['forecasting']
            
            # Query optimizada directa usando province_name_standard
            query = {'province_name_standard': provincia}
            cursor = collection.find(query)
            docs = list(cursor)
            
            if not docs:
                # Fallback: buscar por provincia original si no encuentra
                query_fallback = {'provincia': provincia}
                cursor_fallback = collection.find(query_fallback)
                docs = list(cursor_fallback)
                
                if not docs:
                    # Obtener lista de provincias disponibles
                    available_standard = collection.distinct('province_name_standard')[:10]
                    available_original = collection.distinct('provincia')[:10]
                    self.logger.warning(f"⚠️ Provincia '{provincia}' no encontrada")
                    self.logger.info(f"📋 Disponibles (standard): {available_standard}")
                    self.logger.info(f"📋 Disponibles (original): {available_original}")
                    return pd.DataFrame()
            
            # Convertir a DataFrame
            df = pd.DataFrame(docs)
            
            # Procesar datos
            if '_id' in df.columns:
                df = df.drop('_id', axis=1)
            
            # Convertir fecha y renombrar columnas para compatibilidad ML
            df['fecha'] = pd.to_datetime(df['fecha'], format='%d-%m-%Y')
            df = df.rename(columns={
                'fecha': 'ds',
                'ocupacion_porcentaje': 'y'
            })
            
            # Usar province_name_standard si existe, sino provincia original
            if 'province_name_standard' in df.columns:
                df = df.rename(columns={'province_name_standard': 'provincia'})
            
            # Limpiar y ordenar
            df = df.dropna(subset=['ds', 'y'])
            df = df.sort_values('ds').reset_index(drop=True)
            
            self.logger.info(f"✅ Datos de {provincia}: {len(df)} registros (optimized query)")
            
            return df[['provincia', 'ds', 'y']]
            
        except Exception as e:
            self.logger.error(f"❌ Error obteniendo datos de {provincia}: {e}")
            return pd.DataFrame()
    
    def get_top_provinces(self, top_n: int = 20) -> List[str]:
        """
        Obtener top N provincias con más datos
        Usa province_name_standard optimizado
        """
        try:
            if not self.client:
                self.logger.error("❌ No hay conexión a MongoDB")
                return []
            
            collection = self.db['forecasting']
            
            # Usar aggregation pipeline para contar por province_name_standard
            pipeline = [
                {'$group': {
                    '_id': '$province_name_standard', 
                    'count': {'$sum': 1}
                }},
                {'$match': {'_id': {'$ne': None}}},  # Filtrar valores None
                {'$sort': {'count': -1}},
                {'$limit': top_n}
            ]
            
            result = list(collection.aggregate(pipeline))
            top_provinces = [doc['_id'] for doc in result]
            
            # Log con conteos
            for doc in result[:5]:  # Mostrar top 5
                self.logger.info(f"🏆 {doc['_id']}: {doc['count']} registros")
            
            self.logger.info(f"🏆 Top {len(top_provinces)} provincias obtenidas (optimized)")
            
            return top_provinces
            
        except Exception as e:
            self.logger.error(f"❌ Error obteniendo top provincias: {e}")
            # Fallback al método anterior
            try:
                df = self.load_forecasting_data()
                if not df.empty:
                    province_counts = df['provincia'].value_counts()
                    return province_counts.head(top_n).index.tolist()
            except:
                pass
            return []
    
    def test_connection(self) -> Dict:
        """
        Probar conexión y obtener estadísticas básicas
        """
        try:
            if not self.client:
                return {'status': 'disconnected', 'error': 'No client connection'}
            
            # Test server
            server_info = self.client.server_info()
            
            # Test database
            collections = self.db.list_collection_names()
            
            # Test forecasting collection
            forecasting_count = 0
            if 'forecasting' in collections:
                forecasting_count = self.db['forecasting'].count_documents({})
            
            result = {
                'status': 'connected',
                'server_version': server_info.get('version', 'unknown'),
                'database': self.database_name,
                'collections': collections,
                'forecasting_records': forecasting_count,
                'connection_test': 'OK'
            }
            
            self.logger.info(f"🧪 Test conexión exitoso: {forecasting_count} registros forecasting")
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Error test conexión: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def close(self):
        """Cerrar conexión MongoDB"""
        if self.client:
            self.client.close()
            self.logger.info("🔌 Conexión MongoDB cerrada")