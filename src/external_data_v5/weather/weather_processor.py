"""
WeatherProcessor V5 - Dask-based Weather Data Processing
Migrated and adapted from ai-recommender/03_external_data/scripts/weather/normalization/weather_table.py

Enhanced for TUI Agent V5:
- Pandas fallback when Dask unavailable (Windows compatibility)
- MongoDB-ready output format
- Spanish province mapping
- Memory optimization for 8GB systems
"""

import os
import pandas as pd
import json
import re
import logging
from typing import Optional, Dict, List, Any
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import Dask, fallback to Pandas
try:
    import dask.dataframe as dd
    DASK_AVAILABLE = True
    logger.info("Dask available - using parallel processing")
except ImportError:
    DASK_AVAILABLE = False
    logger.warning("Dask not available - using pandas fallback")


class WeatherProcessor:
    """
    Weather Data Processor with Dask/Pandas support
    Normalizes and aggregates historical weather data by province and month
    """
    
    def __init__(self, data_dir: Optional[str] = None, output_dir: Optional[str] = None):
        """
        Initialize WeatherProcessor
        
        Args:
            data_dir: Input data directory 
            output_dir: Output processed data directory
        """
        self.data_dir = Path(data_dir) if data_dir else Path("data/weather")
        self.output_dir = Path(output_dir) if output_dir else Path("data/processed/weather")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # File paths
        self.provinces_file = self.data_dir / "weather_provinces_inventory.json"
        self.historical_file = self.data_dir / "historical_weather_2015-2024.json"
        self.sample_file = self.data_dir / "sample_weather_data.json"
        self.output_file = self.output_dir / "weather_table.csv"
        
        # Spanish month mapping
        self.month_map = {
            1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 
            5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
            9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
        }
    
    def clean_numeric_string(self, series) -> pd.Series:
        """
        Clean numeric strings from AEMET data (e.g., '17.8(05)' -> 17.8)
        
        Args:
            series: Pandas/Dask series with numeric strings
            
        Returns:
            Cleaned numeric series
        """
        if DASK_AVAILABLE and hasattr(series, 'str'):
            # Dask Series
            return series.astype(str).str.extract(r'(\-?\d+\.?\d*)', expand=False).astype(float)
        else:
            # Pandas Series
            return series.astype(str).str.extract(r'(\-?\d+\.?\d*)', expand=False).astype(float)
    
    def load_data(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Load weather data and province inventory
        
        Returns:
            Tuple of (historical_data, provinces_data)
        """
        logger.info("Loading weather data files...")
        
        # Load provinces data
        provinces_df = None
        if self.provinces_file.exists():
            try:
                provinces_df = pd.read_json(self.provinces_file)
                logger.info(f"✅ Loaded provinces inventory: {len(provinces_df)} stations")
            except Exception as e:
                logger.warning(f"Error loading provinces inventory: {e}")
        
        # Load historical weather data
        historical_df = None
        data_file = None
        
        # Try real data first, then sample data
        for file_path in [self.historical_file, self.sample_file]:
            if file_path.exists():
                try:
                    historical_df = pd.read_json(file_path)
                    data_file = file_path
                    logger.info(f"✅ Loaded weather data from {file_path.name}: {len(historical_df)} records")
                    break
                except Exception as e:
                    logger.warning(f"Error loading {file_path.name}: {e}")
        
        if historical_df is None:
            logger.warning("No weather data found, creating sample data...")
            historical_df = self.create_sample_data()
        
        if provinces_df is None:
            logger.warning("No provinces data found, creating sample provinces...")
            provinces_df = self.create_sample_provinces()
        
        return historical_df, provinces_df
    
    def create_sample_data(self) -> pd.DataFrame:
        """
        Create sample weather data for testing
        
        Returns:
            Sample weather DataFrame
        """
        import random
        from datetime import datetime, timedelta
        
        logger.info("Creating sample weather data...")
        
        provinces = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Las Palmas"]
        sample_records = []
        
        start_date = datetime(2022, 1, 1)
        
        for i, province in enumerate(provinces):
            for month in range(24):  # 24 months
                date = start_date + timedelta(days=month * 30)
                
                record = {
                    "indicativo": f"SAMPLE_{i:03d}",
                    "provincia": province,
                    "fecha": date.strftime("%Y-%m-%d"),
                    "tm_mes": f"{15 + random.uniform(-5, 10):.1f}",
                    "p_mes": f"{random.uniform(0, 100):.1f}",
                    "tm_max": f"{20 + random.uniform(-5, 15):.1f}",
                    "tm_min": f"{8 + random.uniform(-5, 8):.1f}",
                }
                sample_records.append(record)
        
        return pd.DataFrame(sample_records)
    
    def create_sample_provinces(self) -> pd.DataFrame:
        """
        Create sample provinces mapping
        
        Returns:
            Sample provinces DataFrame
        """
        provinces_data = [
            {"indicativo": "SAMPLE_000", "provincia": "Madrid"},
            {"indicativo": "SAMPLE_001", "provincia": "Barcelona"},
            {"indicativo": "SAMPLE_002", "provincia": "Valencia"},
            {"indicativo": "SAMPLE_003", "provincia": "Sevilla"},
            {"indicativo": "SAMPLE_004", "provincia": "Bilbao"},
            {"indicativo": "SAMPLE_005", "provincia": "Las Palmas"},
        ]
        
        return pd.DataFrame(provinces_data)
    
    def clean_and_transform_data(self, historical_df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and transform historical weather data
        
        Args:
            historical_df: Raw historical data
            
        Returns:
            Cleaned and transformed DataFrame
        """
        logger.info("Cleaning and transforming weather data...")
        
        if DASK_AVAILABLE:
            # Use Dask for large datasets
            historical_dd = dd.from_pandas(historical_df, npartitions=4)
            
            # Clean and transform with Dask
            historical_dd = historical_dd.assign(
                fecha=dd.to_datetime(historical_dd['fecha'], errors='coerce'),
                avg_temp=self.clean_numeric_string(historical_dd['tm_mes']),
                avg_prec=self.clean_numeric_string(historical_dd['p_mes']),
                avg_max_temp=self.clean_numeric_string(historical_dd['tm_max']),
                avg_min_temp=self.clean_numeric_string(historical_dd['tm_min'])
            ).dropna(subset=['fecha'])
            
            historical_dd['month'] = historical_dd['fecha'].dt.month
            historical_df = historical_dd[['indicativo', 'month', 'avg_temp', 'avg_prec', 'avg_max_temp', 'avg_min_temp']].compute()
            
        else:
            # Use Pandas fallback
            historical_df['fecha'] = pd.to_datetime(historical_df['fecha'], errors='coerce')
            historical_df['avg_temp'] = self.clean_numeric_string(historical_df['tm_mes'])
            historical_df['avg_prec'] = self.clean_numeric_string(historical_df['p_mes'])
            historical_df['avg_max_temp'] = self.clean_numeric_string(historical_df['tm_max'])
            historical_df['avg_min_temp'] = self.clean_numeric_string(historical_df['tm_min'])
            
            historical_df = historical_df.dropna(subset=['fecha'])
            historical_df['month'] = historical_df['fecha'].dt.month
            historical_df = historical_df[['indicativo', 'month', 'avg_temp', 'avg_prec', 'avg_max_temp', 'avg_min_temp']]
        
        logger.info(f"✅ Data cleaning completed: {len(historical_df)} records")
        return historical_df
    
    def aggregate_weather_data(self, weather_df: pd.DataFrame, provinces_df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate weather data by province and month
        
        Args:
            weather_df: Cleaned weather data
            provinces_df: Province mapping data
            
        Returns:
            Aggregated weather table
        """
        logger.info("Aggregating weather data by province and month...")
        
        # Prepare provinces mapping
        provinces_df = provinces_df[['indicativo', 'provincia']].rename(columns={'provincia': 'province'})
        
        # Ensure string types for merging
        weather_df['indicativo'] = weather_df['indicativo'].astype(str)
        provinces_df['indicativo'] = provinces_df['indicativo'].astype(str)
        
        # Merge data
        merged_df = pd.merge(weather_df, provinces_df, on='indicativo', how='inner')
        logger.info(f"✅ Merged data: {len(merged_df)} records")
        
        # Aggregate by province and month
        aggregation = {
            'avg_temp': 'mean',
            'avg_prec': 'mean', 
            'avg_max_temp': 'mean',
            'avg_min_temp': 'mean'
        }
        
        final_table = (
            merged_df.groupby(['province', 'month'])
            .agg(aggregation)
            .round(2)
            .reset_index()
            .sort_values(['province', 'month'])
        )
        
        # Map month numbers to Spanish names
        final_table['month'] = final_table['month'].map(self.month_map)
        
        logger.info(f"✅ Aggregation completed: {len(final_table)} province-month combinations")
        return final_table
    
    def save_weather_table(self, weather_table: pd.DataFrame) -> bool:
        """
        Save processed weather table to CSV
        
        Args:
            weather_table: Processed weather data
            
        Returns:
            Success status
        """
        try:
            weather_table.to_csv(self.output_file, index=False)
            logger.info(f"✅ Weather table saved to {self.output_file}")
            return True
        except Exception as e:
            logger.error(f"❌ Error saving weather table: {e}")
            return False
    
    def process_weather_data(self) -> Optional[pd.DataFrame]:
        """
        Main processing pipeline for weather data
        
        Returns:
            Processed weather table or None
        """
        logger.info("🌤️ Starting Weather Data Processing V5")
        
        try:
            # 1. Load data
            historical_df, provinces_df = self.load_data()
            
            if historical_df.empty or provinces_df.empty:
                logger.error("❌ No data available for processing")
                return None
            
            # 2. Clean and transform
            cleaned_df = self.clean_and_transform_data(historical_df)
            
            # 3. Aggregate by province and month
            weather_table = self.aggregate_weather_data(cleaned_df, provinces_df)
            
            # 4. Save results
            if self.save_weather_table(weather_table):
                return weather_table
            else:
                return None
                
        except Exception as e:
            logger.error(f"❌ Weather processing failed: {e}")
            return None
    
    def get_weather_for_province(self, weather_table: pd.DataFrame, province: str, month: str = None) -> Dict[str, Any]:
        """
        Get weather data for specific province and month
        
        Args:
            weather_table: Processed weather table
            province: Province name
            month: Month name (optional)
            
        Returns:
            Weather data dictionary
        """
        province_data = weather_table[weather_table['province'].str.contains(province, case=False, na=False)]
        
        if month:
            province_data = province_data[province_data['month'].str.contains(month, case=False, na=False)]
        
        if province_data.empty:
            return {}
        
        return province_data.to_dict('records')
    
    def run(self) -> Optional[pd.DataFrame]:
        """
        Main execution method
        
        Returns:
            Processed weather table
        """
        return self.process_weather_data()


# CLI usage
if __name__ == "__main__":
    processor = WeatherProcessor()
    weather_table = processor.run()
    
    if weather_table is not None:
        print(f"✅ Weather processing completed: {len(weather_table)} records")
        print("\nSample data:")
        print(weather_table.head(10))
    else:
        print("❌ Weather processing failed")