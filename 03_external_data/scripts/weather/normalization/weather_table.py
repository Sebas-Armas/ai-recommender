import dask.dataframe as dd
import pandas as pd
import os
import re

# --- Configuration ---
DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/raw/weather/"
PROVINCES_FILE = os.path.join(DATA_DIR, "weather_provinces_inventory.json")
HISTORICAL_FILE = os.path.join(DATA_DIR, "historical_weather_2015-2024_V2_fixed.json")
OUTPUT_FILE = os.path.join(DATA_DIR, "weather_table.csv")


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
    print("Starting weather data normalization process...")

    # --- 1. Load Data ---
    # Use pandas for its robust JSON reader, then convert to Dask DataFrames.
    # This is memory-intensive but necessary to overcome file format errors.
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

    # Process historical data
    historical_dd['fecha'] = dd.to_datetime(historical_dd['fecha'], errors='coerce')
    historical_dd = historical_dd.dropna(subset=['fecha'])
    historical_dd['month'] = historical_dd['fecha'].dt.month
    historical_dd['avg_temp'] = clean_numeric_string(historical_dd['tm_mes'])
    historical_dd['avg_prec'] = clean_numeric_string(historical_dd['p_mes'])
    
    # Select and rename columns for clarity and consistency
    historical_dd = historical_dd[['indicativo', 'month', 'avg_temp', 'avg_prec']]
    
    # Process provinces data
    provinces_dd = provinces_dd[['indicativo', 'provincia']].rename(columns={'provincia': 'province'})

    # --- 3. Merge DataFrames ---
    print("Merging historical and province data...")
    # Ensure merge keys are the same type to prevent errors.
    historical_dd['indicativo'] = historical_dd['indicativo'].astype(str)
    provinces_dd['indicativo'] = provinces_dd['indicativo'].astype(str)

    weather_dd = dd.merge(historical_dd, provinces_dd, on='indicativo', how='inner')

    # --- 4. Aggregate to Final Table ---
    print("Aggregating data to calculate 9-year monthly averages...")
    final_table = weather_dd.groupby(['province', 'month']).agg({
        'avg_temp': 'mean',
        'avg_prec': 'mean'
    }).reset_index()

    # --- 5. Save Final Result ---
    # The .compute() method is called implicitly by to_csv, executing the Dask graph.
    print(f"Saving aggregated table to {OUTPUT_FILE}...")
    final_table.to_csv(OUTPUT_FILE, single_file=True, index=False)

    print("\nProcess finished successfully!")
    print(f"Output saved at: {OUTPUT_FILE}")


if __name__ == "__main__":
    create_weather_table()


















