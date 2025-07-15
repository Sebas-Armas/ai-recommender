import os
import requests
import json
import time  # Import time module
import swagger_client
from swagger_client.rest import ApiException
from pprint import pprint

# --- Configuration ---
# Use in terminal:
# export AEMET_API_KEY='your_api_key_here'
API_KEY = os.getenv("AEMET_API_KEY", "PUT_YOUR_API_KEY_HERE")

OUTPUT_DIR = "03_external_data/data/raw/weather"
OUTPUT_FILENAME = "weather_provinces_inventory.json"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, OUTPUT_FILENAME)


def configure_api_client(api_key):
    """Configure the AEMET API client with the API key."""
    configuration = swagger_client.Configuration()
    configuration.api_key['api_key'] = api_key
    return swagger_client.ApiClient(configuration)

def get_stations_data_url(api_client):
    """
    Call the AEMET endpoint to get the URL containing the stations
    inventory data.
    """
    try:
        # Create an instance of the API class
        api_instance = swagger_client.ValoresClimatologicosApi(api_client)

        print("Making request to AEMET API to get data URL...")
        # The function is called inventario_de_estaciones__valores_climatolgicos_ according to the README.
        api_response = api_instance.inventario_de_estaciones__valores_climatolgicos_()
        pprint(api_response)

        if api_response and getattr(api_response, 'datos'):
             return api_response.datos
        else:
             print("Error: API response does not contain data URL ('datos').")
             return None

    except ApiException as e:
        print(f"Exception when calling ValoresClimatologicosApi->inventario_de_estaciones__valores_climatolgicos_: {e}\n")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None


def download_and_save_data(data_url, output_path, retries=3, delay=5):
    """
    Download data from the provided URL and save it to a JSON file.
    Includes retry logic in case of connection failures.
    """
    for attempt in range(retries):
        try:
            print(f"Downloading data from: {data_url} (Attempt {attempt + 1}/{retries})")
            response = requests.get(data_url)
            response.raise_for_status() 

            response.encoding = 'latin-1'
            data_json = response.json()

            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            print(f"Saving data to: {output_path}")
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data_json, f, ensure_ascii=False, indent=4)

            print("File saved successfully!")
            return  # Exit function if everything went well

        except requests.exceptions.RequestException as e:
            print(f"Error downloading data: {e}")
            if attempt < retries - 1:
                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                print("Maximum number of retries reached. Download failed.")
                break
        except json.JSONDecodeError:
            print("Error: Could not decode response as JSON. Content received:")
            print(response.text)
            break  # Don't retry on JSON decoding errors
        except Exception as e:
            print(f"An unexpected error occurred while saving the file: {e}")
            break # Don't retry on other unexpected errors


def main():
    """Main function of the script."""
    print("Starting script to get AEMET stations inventory.")

    if API_KEY == "PUT_YOUR_API_KEY_HERE":
        print("Error: Please configure your AEMET_API_KEY at the top of the script or as an environment variable.")
        return

    # 1. Configure client
    api_client = configure_api_client(API_KEY)

    # 2. Get the data URL
    data_url = get_stations_data_url(api_client)

    # 3. If we have the URL, download and save the data
    if data_url:
        download_and_save_data(data_url, OUTPUT_PATH)

if __name__ == "__main__":
    main()
