#!/usr/bin/env python3
"""
Create forecasting.json from ocupacion_historica_completa.json
Converts date format and selects only 3 columns.
"""

import json
from datetime import datetime
from pathlib import Path

def convert_timestamp_to_date(timestamp):
    """Convert timestamp in milliseconds to dd-mm-yyyy format."""
    try:
        seconds = timestamp / 1000
        date_obj = datetime.fromtimestamp(seconds)
        return date_obj.strftime('%d-%m-%Y')
    except:
        return None

def create_forecasting_json():
    """Create forecasting.json file on Desktop."""
    input_file = Path("/Users/sebastian/Desktop/Data-TFM/raw/ine/ocupacion_historica_completa.json")
    output_file = Path("/Users/sebastian/Desktop/forecasting.json")
    
    print("Processing historical occupancy file...")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"Data loaded: {len(data):,} records")
        
        processed_data = []
        for record in data:
            fecha_convertida = convert_timestamp_to_date(record['fecha'])
            
            processed_record = {
                'provincia': record['provincia'],
                'fecha': fecha_convertida,
                'ocupacion_porcentaje': record['ocupacion_porcentaje']
            }
            processed_data.append(processed_record)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(processed_data, f, indent=2, ensure_ascii=False)
        
        print(f"forecasting.json created at: {output_file}")
        print(f"Total records processed: {len(processed_data):,}")
        
        print("\nSample processed data:")
        for i, record in enumerate(processed_data[:5]):
            print(f"{i+1}. {record['provincia']} - {record['fecha']} - {record['ocupacion_porcentaje']}%")
        
        fechas_unicas = list(set([record['fecha'] for record in processed_data if record['fecha']]))
        fechas_unicas.sort()
        print(f"\nDate range: {fechas_unicas[0]} to {fechas_unicas[-1]}")
        
    except Exception as e:
        print(f"Error processing file: {e}")

if __name__ == "__main__":
    create_forecasting_json()
