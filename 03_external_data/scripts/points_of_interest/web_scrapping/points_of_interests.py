import os
import googlemaps
import json
import time
import pandas as pd


API_KEY = "PUT_YOUR_API_KEY_HERE"

DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/raw/"
PROVINCES_INVENTORY_FILE = os.path.join(DATA_DIR, "weather/weather_provinces_inventory.json")
OUTPUT_FILE = os.path.join(DATA_DIR, "points_of_interest/points_of_interest.csv")

SEARCH_QUERIES = [
    "Top attractions in {province} Province, Spain",
    "Best things to do in {province} Province, Spain",
    "Outdoor activities in {province} Province, Spain",
    "Beaches in {province} Province, Spain"
]

def get_unique_provinces(inventory_path):
    """Reads the AEMET inventory file and returns a list of unique province names."""
    try:
        with open(inventory_path, 'r', encoding='utf-8') as f:
            stations = json.load(f)
        
        provinces = sorted(list(set(station['provincia'] for station in stations if 'provincia' in station)))
        print(f"Found {len(provinces)} unique provinces.")
        return provinces
    except FileNotFoundError:
        print(f"Error: Inventory file not found at {inventory_path}")
        return []
    except Exception as e:
        print(f"Error reading or parsing inventory file: {e}")
        return []

def search_places(gmaps_client, query, retries=3, delay=2):
    """
    Performs a text search using the Google Places API with retry logic.
    Returns a list of up to 20 results (the API default max per page).
    """
    for attempt in range(retries):
        try:
            print(f"  - Searching for: \"{query}\"")
            response = gmaps_client.places(query=query)
            if response.get('status') == 'OK':
                return response.get('results', [])
            else:
                print(f"    - Warning: API returned status {response.get('status')}. Message: {response.get('error_message', 'No message')}")
                return []
        except googlemaps.exceptions.ApiError as e:
            # Handle specific API errors, like rate limits
            if e.status == "OVER_QUERY_LIMIT":
                print("    - Warning: Rate limit hit. Waiting for 10 seconds before retrying...")
                time.sleep(10)
                continue
            else:
                print(f"    - API Error: {e.status}")
                return []
        except Exception as e:
            # Handle network errors etc.
            print(f"    - An unexpected error occurred: {e}")
            if attempt < retries - 1:
                print(f"      Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                print("      Max retries reached. Skipping this query.")
                return []
    return []

def get_place_summary(gmaps_client, place_id):
    """
    Fetches the editorial summary for a specific place using its Place ID.
    Returns the summary text or None if not available.
    """
    try:
        # Request only the editorial_summary field to be efficient
        details = gmaps_client.place(place_id=place_id, fields=['editorial_summary'])
        # The summary is nested inside the 'result' dict
        summary = details.get('result', {}).get('editorial_summary', {}).get('overview')
        return summary
    except Exception as e:
        print(f"    - Could not fetch details for place_id {place_id}: {e}")
        return None

def main():
    """Main function to orchestrate the Points of Interest scraping process."""
    print("--- Starting Points of Interest Scraping Script ---")

    if not API_KEY:
        print("FATAL: GOOGLE_MAPS_API_KEY environment variable not set. Exiting.")
        return

    provinces = get_unique_provinces(PROVINCES_INVENTORY_FILE)
    if not provinces:
        print("No provinces found. Exiting script.")
        return

    gmaps = googlemaps.Client(key=API_KEY, timeout=10)
    all_places_data = []

    for province in provinces:
        print(f"\nProcessing Province: {province.upper()}")
        for query_template in SEARCH_QUERIES:
            query = query_template.format(province=province)
            
            results = search_places(gmaps, query)
            
            # Process up to 10 results for this query
            for place in results[:10]:
                place_id = place.get('place_id')
                if not place_id:
                    continue

                description = get_place_summary(gmaps, place_id)
                time.sleep(0.1)

                all_places_data.append({
                    'nombre_poi': place.get('name'),
                    'provincia': province,
                    'categoria': place.get('types', [None])[0],
                    'rating': place.get('rating'),
                    'user_ratings_total': place.get('user_ratings_total'),
                    'descripcion': description
                })
            
            time.sleep(1) 

    if not all_places_data:
        print("\nNo data was collected. The output file will not be created.")
        return
        
    print(f"\nCollected a total of {len(all_places_data)} points of interest.")
    print(f"Saving data to {OUTPUT_FILE}...")
    
    df = pd.DataFrame(all_places_data)
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')

    print("\n--- Script Finished Successfully! ---")


if __name__ == "__main__":
    main()
