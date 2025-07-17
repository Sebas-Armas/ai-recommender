import os
import requests
import json
import time
import swagger_client
from swagger_client.rest import ApiException
from pprint import pprint

# --- Configuration ---
# API Key from environment variable
API_KEY = os.getenv("AEMET_API_KEY", "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJzZWJhc3RpYW5jYWxkZXJvbnF1aW50ZXJvQGdtYWlsLmNvbSIsImp0aSI6IjY2NzllZWRiLTRkODctNDVhYS1iMGJlLThmMDViZmViYTA1YyIsImlzcyI6IkFFTUVUIiwiaWF0IjoxNzUyNzY4MjE0LCJ1c2VySWQiOiI2Njc5ZWVkYi00ZDg3LTQ1YWEtYjBiZS04ZjA1YmZlYmEwNWMiLCJyb2xlIjoiIn0.gaACGhgfrEMFXJDj6-PjjudYlnFCHbvK87Uko2QBHcY")

# External paths for data files
DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/raw/weather/"
INVENTORY_FILENAME = "weather_provinces_inventory.json"
OUTPUT_FILENAME = "historical_weather_2015-2024.json"
INVENTORY_FILE_PATH = os.path.join(DATA_DIR, INVENTORY_FILENAME)
OUTPUT_FILE_PATH = os.path.join(DATA_DIR, OUTPUT_FILENAME)

# Parameters for the API call
START_YEAR = 2015
END_YEAR = 2024

# --- Core Functions ---

def configure_api_client(api_key):
    """Configure the AEMET API client with the API key."""
    configuration = swagger_client.Configuration()
    configuration.api_key['api_key'] = api_key
    return swagger_client.ApiClient(configuration)

def read_station_codes(inventory_path):
    """
    Reads the weather_provinces_inventory.json file and returns a list of
    station indicativos (idemas).
    """
    try:
        print(f"Reading station inventory from: {inventory_path}")
        with open(inventory_path, 'r', encoding='utf-8') as f:
            stations = json.load(f)
        
        idemas = [station['indicativo'] for station in stations if 'indicativo' in station]
        print(f"Found {len(idemas)} station codes to process.")
        return idemas
    except FileNotFoundError:
        print(f"Error: Inventory file not found at {inventory_path}")
        return []
    except (json.JSONDecodeError, TypeError, KeyError) as e:
        print(f"Error reading or parsing inventory file: {e}")
        return []

def get_historical_data_url(api_client, idema, start_year, end_year):
    """
    Calls the AEMET endpoint for a specific station and date range
    to get the URL containing the historical data.
    This version uses 'requests' directly to be more robust against
    API responses that the swagger client might consider invalid (e.g., null 'datos').
    """
    base_url = api_client.configuration.host
    # Ensure no double slashes if host ends with / and endpoint starts with /
    if base_url.endswith('/'):
        base_url = base_url[:-1]
    
    endpoint = (
        f"/api/valores/climatologicos/mensualesanuales/datos"
        f"/anioini/{start_year}/aniofin/{end_year}/estacion/{idema}"
    )
    url = base_url + endpoint
    
    headers = {
        "api_key": api_client.configuration.api_key.get('api_key'),
        "Accept": "application/json"
    }

    for attempt in range(3): # Retry loop
        try:
            response = requests.get(url, headers=headers, timeout=30) # Add 30-second timeout
            
            # Specifically handle 429 Rate Limit error
            if response.status_code == 429:
                print("  - Rate limit hit (429). Waiting for 60 seconds before retrying...")
                time.sleep(60)
                continue # Retry the request

            response.raise_for_status()  # Raise HTTPError for other bad responses (4xx or 5xx)

            response_json = response.json()
            
            # Check for successful status within the JSON body and if data URL exists
            if response_json.get('estado') == 200 and response_json.get('datos'):
                return response_json['datos']
            else:
                description = response_json.get('descripcion', 'No description provided')
                print(f"Warning for station {idema}: API request successful but no data found. Message: '{description}'")
                return None # Return None and continue to the next station/chunk

        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error for station {idema}: {e.response.status_code}. Full response: {e.response.text}")
            return None # Don't retry on HTTP errors, just skip
        except requests.exceptions.RequestException as e:
            print(f"Network error for station {idema}: {e}")
            if attempt < 2:
                print(f"Retrying in 5 seconds...")
                time.sleep(5)
            else:
                print("Max retries reached for getting data URL. Skipping station.")
                return None
        except json.JSONDecodeError:
            print(f"JSON Decode Error for station {idema}. Response was not valid JSON: {response.text}")
            return None # Don't retry, skip
        except Exception as e:
            # Catch any other unexpected error
            print(f"An unexpected error occurred in get_historical_data_url for station {idema}: {e}")
            return None # Don't retry, skip
    
    return None # Ensure function returns None if all retries fail


def download_data_from_url(data_url, retries=3, delay=5):
    """
    Downloads data from the provided URL.
    Includes retry logic for robustness.
    """
    for attempt in range(retries):
        try:
            response = requests.get(data_url, timeout=30) # Add 30-second timeout
            response.raise_for_status()  # Raise an error for bad status codes
            response.encoding = 'latin-1'
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error downloading data: {e}. Retrying in {delay}s...")
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                print("Max retries reached. Download failed.")
                return None
        except json.JSONDecodeError:
            print(f"Error: Could not decode JSON. Content: {response.text}")
            return None
    return None

def save_data_to_file(data, output_path):
    """Saves the provided data list to a JSON file."""
    try:
        print(f"\nSaving {len(data)} total records to: {output_path}")
        # Ensure the directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print("File saved successfully!")
    except Exception as e:
        print(f"An unexpected error occurred while saving the file: {e}")

# --- Main Execution ---

def main():
    """Main function to orchestrate the web scraping process."""
    print("--- Starting Historical Weather Data Scraping Script ---")
    
    if API_KEY == "PUT_YOUR_API_KEY_HERE":
        print("Error: Please configure your AEMET_API_KEY as an environment variable.")
        return

    station_codes = read_station_codes(INVENTORY_FILE_PATH)
    if not station_codes:
        print("No station codes found. Exiting script.")
        return

    api_client = configure_api_client(API_KEY)
    all_historical_data = []
    total_stations = len(station_codes)
    chunk_size = 3  # 3 years, as per the 36-month API limit

    for i, idema in enumerate(station_codes):
        print(f"\n[{i + 1}/{total_stations}] Processing Station: {idema}")

        # Loop through the date range in 3-year chunks
        for start_chunk_year in range(START_YEAR, END_YEAR + 1, chunk_size):
            end_chunk_year = start_chunk_year + chunk_size - 1
            if end_chunk_year > END_YEAR:
                end_chunk_year = END_YEAR

            print(f"  - Fetching data for period: {start_chunk_year}-{end_chunk_year}")

            # 1. Get the URL for the data for this chunk
            data_url = get_historical_data_url(
                api_client,
                idema,
                str(start_chunk_year),
                str(end_chunk_year)
            )

            # 2. If URL is received, download the actual data
            if data_url:
                station_data = download_data_from_url(data_url)
                if station_data:
                    print(f"    Successfully fetched {len(station_data)} records for this period.")
                    all_historical_data.extend(station_data)
            
            # 3. Be respectful to the API server
            time.sleep(1.0)

    # 4. Save all collected data to a single file
    if all_historical_data:
        save_data_to_file(all_historical_data, OUTPUT_FILE_PATH)
    else:
        print("\nNo data was collected from any station.")

    print("\n--- Script Finished ---")


if __name__ == "__main__":
    main() 
