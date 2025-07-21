import dask.dataframe as dd
import pandas as pd
import os
import re

# --- Configuration ---
DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/raw/weather/"
OUTPUT_DIR = "/Users/sebastian/Desktop/Data-TFM/processed/weather/"
PROVINCES_FILE = os.path.join(DATA_DIR, "weather_provinces_inventory.json")
HISTORICAL_FILE = os.path.join(DATA_DIR, "historical_weather_2015-2024.json")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "weather_table.csv")


def clean_numeric_string(series: dd.Series) -> dd.Series:
    """
    Cleans a Dask Series by extracting the initial numeric part from a string
    (e.g., '17.8(05)' becomes 17.8) and converts it to a float.
    """
    return series.astype(str).str.extract(r'(\-?\d+\.?\d*)', expand=False).astype(float)


def create_weather_table():
    """
    Loads raw historical weather data and province information, then processes
    and aggregates it to create a clean summary table with 9-year averages.
    """
    print("--- Starting Weather Data Normalization Script ---")

    # --- 1. Load Data ---
    print(f"Loading data from {PROVINCES_FILE} and {HISTORICAL_FILE}...")
    try:
        provinces_df = pd.read_json(PROVINCES_FILE)
        provinces_dd = dd.from_pandas(provinces_df, npartitions=1)

        historical_df = pd.read_json(HISTORICAL_FILE)
        historical_dd = dd.from_pandas(historical_df, npartitions=4)
    except Exception as e:
        print(f"FATAL: Error loading initial data files. {e}")
        return

    # --- 2. Clean and Transform Data ---
    print("Cleaning and transforming data...")
    
    historical_dd = historical_dd.assign(
        fecha=dd.to_datetime(historical_dd['fecha'], errors='coerce'),
        avg_temp=clean_numeric_string(historical_dd['tm_mes']),
        avg_prec=clean_numeric_string(historical_dd['p_mes']),
        avg_max_temp=clean_numeric_string(historical_dd['tm_max']),
        avg_min_temp=clean_numeric_string(historical_dd['tm_min'])
    ).dropna(subset=['fecha'])
    
    historical_dd['month'] = historical_dd['fecha'].dt.month
    
    historical_dd = historical_dd[['indicativo', 'month', 'avg_temp', 'avg_prec', 'avg_max_temp', 'avg_min_temp']]
    provinces_dd = provinces_dd[['indicativo', 'provincia']].rename(columns={'provincia': 'province'})

    # --- 3. Merge DataFrames ---
    print("Merging historical and province data...")
    historical_dd['indicativo'] = historical_dd['indicativo'].astype(str)
    provinces_dd['indicativo'] = provinces_dd['indicativo'].astype(str)
    weather_dd = dd.merge(historical_dd, provinces_dd, on='indicativo', how='inner')

    # --- 4. Aggregate and Format Final Table ---
    print("Aggregating data and formatting final table...")
    
    aggregation = {
        'avg_temp': 'mean', 'avg_prec': 'mean',
        'avg_max_temp': 'mean', 'avg_min_temp': 'mean'
    }
    
    month_map = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
        7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }
    
    final_table = (
        weather_dd.groupby(['province', 'month'])
        .agg(aggregation)
        .round(2)
        .compute()
        .sort_values(by=['province', 'month'])
        .reset_index()
    )
    
    final_table['month'] = final_table['month'].map(month_map)

    # --- 5. Save Final Result ---
    print(f"Saving aggregated table to {OUTPUT_FILE}...")
    final_table.to_csv(OUTPUT_FILE, index=False)

    print("\n--- Script Finished Successfully! ---")

if __name__ == "__main__":
    create_weather_table()
