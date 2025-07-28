"""
Pipeline de procesamiento de datos para modelos ML
"""

import pandas as pd
import numpy as np
from pathlib import Path
import glob
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import ast

from config.settings import settings

logger = logging.getLogger(__name__)

class DataProcessor:
    """Pipeline principal de procesamiento de datos"""
    
    def __init__(self):
        self.data_path = settings.DATA_RAW_DIR
        self.processed_path = settings.DATA_PROCESSED_DIR
        
        # Datasets principales
        self.bookings_df = None
        self.experiences_df = None
        self.availability_df = None
        self.reviews_df = None
        
    def load_all_datasets(self) -> bool:
        """Carga todos los datasets principales"""
        try:
            logger.info("Iniciando carga de datasets...")
            
            # Cargar bookings (particionados)
            self.bookings_df = self._load_partitioned_data("bookings_V1_part*.csv")
            logger.info(f"Bookings cargados: {len(self.bookings_df):,} registros")
            
            # Cargar experiences
            self.experiences_df = self._load_single_file("experiences_catalog v1.csv")
            logger.info(f"Experiences cargadas: {len(self.experiences_df):,} registros")
            
            # Cargar availability
            self.availability_df = self._load_single_file("availability_matrix V1.csv")
            logger.info(f"Availability cargada: {len(self.availability_df):,} registros")
            
            # Cargar reviews (particionadas)
            self.reviews_df = self._load_partitioned_data("reviews_V1_part*.csv")
            logger.info(f"Reviews cargadas: {len(self.reviews_df):,} registros")
            
            return True
            
        except Exception as e:
            logger.error(f"Error cargando datasets: {e}")
            return False
    
    def _load_partitioned_data(self, pattern: str) -> pd.DataFrame:
        """Carga y concatena archivos particionados"""
        files = glob.glob(str(self.data_path / pattern))
        files.sort()
        
        dfs = []
        for file in files:
            df = pd.read_csv(file)
            dfs.append(df)
            
        return pd.concat(dfs, ignore_index=True)
    
    def _load_single_file(self, filename: str) -> pd.DataFrame:
        """Carga un archivo individual"""
        return pd.read_csv(self.data_path / filename)
    
    def preprocess_bookings_for_forecasting(self) -> pd.DataFrame:
        """Preprocesa datos de bookings para modelos de forecasting"""
        if self.bookings_df is None:
            raise ValueError("Bookings dataset no cargado")
        
        logger.info("Preprocesando bookings para forecasting...")
        
        df = self.bookings_df.copy()
        
        # Conversin de fechas
        df['Booking Date'] = pd.to_datetime(df['Booking Date'])
        df['Travel Date'] = pd.to_datetime(df['Travel Date'])
        
        # Calcular lead time (das entre booking y viaje)
        df['Lead Time'] = (df['Travel Date'] - df['Booking Date']).dt.days
        
        # Agregar informacin temporal
        df['Booking_Year'] = df['Booking Date'].dt.year
        df['Booking_Month'] = df['Booking Date'].dt.month
        df['Booking_WeekOfYear'] = df['Booking Date'].dt.isocalendar().week
        df['Booking_DayOfWeek'] = df['Booking Date'].dt.dayofweek
        
        df['Travel_Year'] = df['Travel Date'].dt.year
        df['Travel_Month'] = df['Travel Date'].dt.month
        df['Travel_WeekOfYear'] = df['Travel Date'].dt.isocalendar().week
        df['Travel_DayOfWeek'] = df['Travel Date'].dt.dayofweek
        
        # Informacin de temporadas
        df['Travel_Season'] = df['Travel_Month'].apply(self._get_season)
        df['Is_Weekend'] = df['Travel_DayOfWeek'].isin([5, 6])
        
        # Limpiar y validar precios
        df['Price Paid (EUR)'] = pd.to_numeric(df['Price Paid (EUR)'], errors='coerce')
        
        # Filtrar datos vlidos
        df = df.dropna(subset=['Booking Date', 'Travel Date', 'Price Paid (EUR)'])
        df = df[df['Lead Time'] >= 0]  # Eliminar bookings con fechas incoherentes
        
        logger.info(f"Bookings procesados: {len(df):,} registros vlidos")
        
        return df
    
    def preprocess_experiences(self) -> pd.DataFrame:
        """Preprocesa catlogo de experiencias"""
        if self.experiences_df is None:
            raise ValueError("Experiences dataset no cargado")
        
        logger.info("Preprocesando catlogo de experiencias...")
        
        df = self.experiences_df.copy()
        
        # Limpiar y parsear caractersticas
        df['Main Features'] = df['Main Features'].apply(self._parse_features)
        df['Monthly Availability'] = df['Monthly Availability'].apply(self._parse_monthly_availability)
        
        # Limpiar datos numricos
        df['Price (EUR)'] = pd.to_numeric(df['Price (EUR)'], errors='coerce')
        df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')
        df['Review Count'] = pd.to_numeric(df['Review Count'], errors='coerce')
        df['Duration (hrs)'] = pd.to_numeric(df['Duration (hrs)'], errors='coerce')
        
        # Categorizar precios
        df['Price_Category'] = pd.cut(df['Price (EUR)'], 
                                    bins=[0, 50, 100, 200, float('inf')],
                                    labels=['Budget', 'Medium', 'Premium', 'Luxury'])
        
        # Categorizar ratings
        df['Rating_Category'] = pd.cut(df['Rating'], 
                                     bins=[0, 3.5, 4.0, 4.5, 5.0],
                                     labels=['Poor', 'Good', 'Very Good', 'Excellent'])
        
        logger.info(f"Experiences procesadas: {len(df):,} registros")
        
        return df
    
    def create_demand_timeseries(self, groupby_cols: List[str] = None) -> pd.DataFrame:
        """Crea series temporales de demanda para forecasting"""
        if groupby_cols is None:
            groupby_cols = ['Travel Date']
        
        bookings_processed = self.preprocess_bookings_for_forecasting()
        
        # Agregar por fecha de viaje y otras dimensiones
        demand_ts = bookings_processed.groupby(groupby_cols).agg({
            'Booking ID': 'count',
            'Price Paid (EUR)': ['sum', 'mean'],
            'Lead Time': 'mean'
        }).reset_index()
        
        # Aplanar columnas multi-nivel
        demand_ts.columns = [
            col[0] if col[1] == '' else f"{col[0]}_{col[1]}"
            for col in demand_ts.columns
        ]
        
        # Renombrar para Prophet
        if 'Travel Date' in demand_ts.columns:
            demand_ts = demand_ts.rename(columns={
                'Travel Date': 'ds',
                'Booking ID_count': 'y'
            })
        
        # Ordenar por fecha
        demand_ts = demand_ts.sort_values('ds').reset_index(drop=True)
        
        logger.info(f"Serie temporal creada: {len(demand_ts):,} puntos de datos")
        
        return demand_ts
    
    def create_destination_demand(self) -> Dict[str, pd.DataFrame]:
        """Crea series temporales por destino"""
        bookings_processed = self.preprocess_bookings_for_forecasting()
        experiences_processed = self.preprocess_experiences()
        
        # Unir bookings con destinos
        bookings_with_dest = bookings_processed.merge(
            experiences_processed[['Experience ID', 'Destination']], 
            on='Experience ID', 
            how='left'
        )
        
        destination_series = {}
        
        for destination in bookings_with_dest['Destination'].dropna().unique():
            dest_data = bookings_with_dest[bookings_with_dest['Destination'] == destination]
            
            ts_data = dest_data.groupby('Travel Date').agg({
                'Booking ID': 'count',
                'Price Paid (EUR)': 'sum'
            }).reset_index()
            
            ts_data = ts_data.rename(columns={
                'Travel Date': 'ds',
                'Booking ID': 'y'
            })
            
            ts_data = ts_data.sort_values('ds').reset_index(drop=True)
            destination_series[destination] = ts_data
        
        logger.info(f"Series por destino creadas: {len(destination_series)} destinos")
        
        return destination_series
    
    def save_processed_data(self) -> bool:
        """Guarda datos procesados para uso posterior"""
        try:
            # Crear directorio si no existe
            self.processed_path.mkdir(parents=True, exist_ok=True)
            
            # Procesar y guardar
            bookings_processed = self.preprocess_bookings_for_forecasting()
            experiences_processed = self.preprocess_experiences()
            
            bookings_processed.to_parquet(self.processed_path / "bookings_processed.parquet")
            experiences_processed.to_parquet(self.processed_path / "experiences_processed.parquet")
            
            # Crear series temporales
            demand_ts = self.create_demand_timeseries()
            demand_ts.to_parquet(self.processed_path / "demand_timeseries.parquet")
            
            # Series por destino
            destination_series = self.create_destination_demand()
            for dest, data in destination_series.items():
                safe_name = dest.replace(" ", "_").replace("/", "_")
                data.to_parquet(self.processed_path / f"demand_{safe_name}.parquet")
            
            logger.info("Datos procesados guardados exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando datos procesados: {e}")
            return False
    
    def _get_season(self, month: int) -> str:
        """Determina la temporada basada en el mes"""
        if month in [12, 1, 2]:
            return "Invierno"
        elif month in [3, 4, 5]:
            return "Primavera"
        elif month in [6, 7, 8]:
            return "Verano"
        else:
            return "Otoo"
    
    def _parse_features(self, features_str: str) -> List[str]:
        """Parsea las caractersticas de las experiencias"""
        try:
            return ast.literal_eval(features_str)
        except:
            return []
    
    def _parse_monthly_availability(self, availability_str: str) -> List[int]:
        """Parsea la disponibilidad mensual"""
        try:
            return ast.literal_eval(availability_str)
        except:
            return [0] * 12