#!/usr/bin/env python3
"""
Historical hotel occupancy data scraper for INE Spain.
Uses the official INE JSON API to extract all available data.
"""

import json
import pandas as pd
import requests
import time
from datetime import datetime
from pathlib import Path

DATA_DIR = Path("/Users/sebastian/Desktop/Data-TFM/raw/ine/")
BASE_URL = "https://servicios.ine.es/wstempus/js"

PROVINCE_CODES = {
    'Nacional': 'EOT57',
    'Andalucía': 'EOT63',
    'Almería': 'EOT69',
    'Cádiz': 'EOT75',
    'Córdoba': 'EOT81',
    'Granada': 'EOT87',
    'Huelva': 'EOT93',
    'Jaén': 'EOT99',
    'Málaga': 'EOT105',
    'Sevilla': 'EOT111',
    'Aragón': 'EOT117',
    'Huesca': 'EOT123',
    'Teruel': 'EOT129',
    'Zaragoza': 'EOT135',
    'Asturias': 'EOT141',
    'Baleares': 'EOT147',
    'Canarias': 'EOT153',
    'Las Palmas': 'EOT159',
    'Santa Cruz Tenerife': 'EOT165',
    'Cantabria': 'EOT171',
    'Castilla y León': 'EOT177',
    'Avila': 'EOT183',
    'Burgos': 'EOT189',
    'León': 'EOT195',
    'Palencia': 'EOT201',
    'Salamanca': 'EOT207',
    'Segovia': 'EOT213',
    'Soria': 'EOT219',
    'Valladolid': 'EOT225',
    'Zamora': 'EOT231',
    'Castilla - La Mancha': 'EOT237',
    'Albacete': 'EOT243',
    'Ciudad Real': 'EOT249',
    'Cuenca': 'EOT255',
    'Guadalajara': 'EOT261',
    'Toledo': 'EOT267',
    'Cataluña': 'EOT273',
    'Barcelona': 'EOT279',
    'Girona': 'EOT285',
    'Lleida': 'EOT291',
    'Tarragona': 'EOT297',
    'Comunitat Valenciana': 'EOT303',
    'Alicante': 'EOT309',
    'Castellón': 'EOT315',
    'Valencia': 'EOT321',
    'Extremadura': 'EOT327',
    'Badajoz': 'EOT333',
    'Cáceres': 'EOT339',
    'Galicia': 'EOT345',
    'A Coruña': 'EOT351',
    'Lugo': 'EOT357',
    'Ourense': 'EOT363',
    'Pontevedra': 'EOT369',
    'Madrid': 'EOT375',
    'Murcia': 'EOT381',
    'Navarra': 'EOT387',
    'País Vasco': 'EOT393',
    'Alava': 'EOT399',
    'Guipúzcoa': 'EOT405',
    'Vizcaya': 'EOT411',
    'Rioja (La)': 'EOT417',
    'Ceuta': 'EOT423',
    'Melilla': 'EOT429'
}

def get_ine_data():
    """Fetch data from INE using JSON API or local file."""
    print("Fetching INE data...")
    
    local_file = DATA_DIR / "api_response.json"
    if local_file.exists():
        print("Loading data from local file...")
        try:
            with open(local_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"Data loaded from file: {len(data)} elements")
            return data
        except Exception as e:
            print(f"Error loading local file: {e}")
    
    url = f"{BASE_URL}/ES/DATOS_TABLA/2066"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Data obtained from API: {len(data)} elements")
            
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            with open(local_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Data saved to: {local_file}")
            
            return data
        else:
            print(f"Error: Status code {response.status_code}")
            return None
            
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

def process_historical_data(json_data):
    """Process JSON data to extract historical occupancy by province."""
    print("Processing historical data...")
    
    all_data = []
    
    for province_name, province_code in PROVINCE_CODES.items():
        print(f"Processing: {province_name}")
        
        province_data = None
        for item in json_data:
            if isinstance(item, dict) and item.get('COD') == province_code:
                province_data = item
                break
        
        if province_data and province_data.get('Data'):
            for record in province_data['Data']:
                fecha = datetime.fromtimestamp(record['Fecha'] / 1000) if 'Fecha' in record else None
                
                all_data.append({
                    'provincia': province_name,
                    'codigo': province_code,
                    'fecha': fecha,
                    'anio': record.get('Anyo'),
                    'mes': record.get('FK_Periodo'),
                    'ocupacion_porcentaje': record.get('Valor'),
                    'secreto': record.get('Secreto', False)
                })
        
        time.sleep(0.05)
    
    if not all_data:
        print("No data found")
        return pd.DataFrame()
    
    df = pd.DataFrame(all_data)
    df = df.sort_values(['provincia', 'anio', 'mes'])
    
    print(f"Processed {len(df)} records from {len(df['provincia'].unique())} provinces")
    print(f"Period: {df['anio'].min()}-{df['anio'].max()}")
    
    return df

def save_data(df):
    """Save data in JSON format with fixed filename."""
    if df.empty:
        print("No data to save")
        return
    
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    try:
        json_file = DATA_DIR / "ocupacion_historica_completa.json"
        df.to_json(json_file, orient='records', indent=2, force_ascii=False)
        print(f"JSON saved: {json_file}")
        print(f"Single file generated: {json_file}")
        
    except Exception as e:
        print(f"Error saving data: {e}")

def show_summary(df):
    """Display summary of obtained data."""
    if df.empty:
        return
    
    print(f"\nHISTORICAL DATA SUMMARY:")
    print(f"Total records: {len(df):,}")
    print(f"Provinces: {len(df['provincia'].unique())}")
    print(f"Period: {df['anio'].min()} - {df['anio'].max()}")
    print(f"Average occupancy: {df['ocupacion_porcentaje'].mean():.2f}%")
    print(f"Max occupancy: {df['ocupacion_porcentaje'].max():.2f}%")
    print(f"Min occupancy: {df['ocupacion_porcentaje'].min():.2f}%")
    
    print(f"\nLATEST OCCUPANCY BY PROVINCE (Top 10):")
    latest_by_province = df.sort_values('fecha').groupby('provincia').tail(1)
    top_10 = latest_by_province.nlargest(10, 'ocupacion_porcentaje')
    
    for _, row in top_10.iterrows():
        fecha_str = row['fecha'].strftime('%Y-%m') if row['fecha'] else 'N/A'
        print(f"{row['provincia']:<25} {row['ocupacion_porcentaje']:>6.1f}% ({fecha_str})")

def main():
    """Main function."""
    print("HISTORICAL HOTEL OCCUPANCY SCRAPER - INE")
    print("=" * 60)
    
    json_data = get_ine_data()
    if not json_data:
        print("Could not obtain INE data")
        return
    
    df = process_historical_data(json_data)
    if df.empty:
        print("Could not process data")
        return
    
    save_data(df)
    show_summary(df)
    
    print(f"\nProcess completed successfully")
    print(f"Data saved in: {DATA_DIR}")

if __name__ == "__main__":
    main()
