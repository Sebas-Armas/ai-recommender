import os
import requests
import json
import time  # Importar el módulo time
import swagger_client
from swagger_client.rest import ApiException
from pprint import pprint

# --- Configuración ---
# User en terminal:
# export AEMET_API_KEY='tu_api_key_aqui'
API_KEY = os.getenv("AEMET_API_KEY", "KEY_AQUI")

OUTPUT_DIR = "03_external_data/data/raw/clima"
OUTPUT_FILENAME = "clima_indicativo_provincias.json"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, OUTPUT_FILENAME)


def configurar_cliente_api(api_key):
    """Configura el cliente de la API de AEMET con la API key."""
    configuration = swagger_client.Configuration()
    configuration.api_key['api_key'] = api_key
    return swagger_client.ApiClient(configuration)

def obtener_url_datos_estaciones(api_client):
    """
    Llama al endpoint de AEMET para obtener la URL que contiene los datos
    del inventario de estaciones.
    """
    try:
        # Crear una instancia de la clase de la API
        api_instance = swagger_client.ValoresClimatologicosApi(api_client)

        print("Realizando petición a la API de AEMET para obtener URL de datos...")
        # La función se llama inventario_de_estaciones__valores_climatolgicos_ según el README.
        api_response = api_instance.inventario_de_estaciones__valores_climatolgicos_()
        pprint(api_response)

        if api_response and getattr(api_response, 'datos'):
             return api_response.datos
        else:
             print("Error: La respuesta de la API no contiene la URL de datos ('datos').")
             return None

    except ApiException as e:
        print(f"Exception when calling ValoresClimatologicosApi->inventario_de_estaciones__valores_climatolgicos_: {e}\n")
        return None
    except Exception as e:
        print(f"Ocurrió un error inesperado: {e}")
        return None


def descargar_y_guardar_datos(datos_url, output_path, retries=3, delay=5):
    """
    Descarga los datos desde la URL proporcionada y los guarda en un archivo JSON.
    Incluye lógica de reintentos en caso de fallo en la conexión.
    """
    for attempt in range(retries):
        try:
            print(f"Descargando datos desde: {datos_url} (Intento {attempt + 1}/{retries})")
            response = requests.get(datos_url)
            response.raise_for_status() 

            response.encoding = 'latin-1'
            datos_json = response.json()

            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            print(f"Guardando datos en: {output_path}")
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(datos_json, f, ensure_ascii=False, indent=4)

            print("¡Archivo guardado con éxito!")
            return  # Salir de la función si todo fue bien

        except requests.exceptions.RequestException as e:
            print(f"Error al descargar los datos: {e}")
            if attempt < retries - 1:
                print(f"Reintentando en {delay} segundos...")
                time.sleep(delay)
            else:
                print("Se alcanzó el número máximo de reintentos. Falló la descarga.")
                break
        except json.JSONDecodeError:
            print("Error: No se pudo decodificar la respuesta como JSON. Contenido recibido:")
            print(response.text)
            break  # No reintentar en errores de decodificación JSON
        except Exception as e:
            print(f"Ocurrió un error inesperado al guardar el archivo: {e}")
            break # No reintentar en otros errores inesperados


def main():
    """Función principal del script."""
    print("Iniciando script para obtener inventario de estaciones de AEMET.")

    if API_KEY == "PON_TU_API_KEY_AQUI":
        print("Error: Por favor, configura tu AEMET_API_KEY en la parte superior del script o como variable de entorno.")
        return

    # 1. Configurar cliente
    api_client = configurar_cliente_api(API_KEY)

    # 2. Obtener la URL de los datos
    datos_url = obtener_url_datos_estaciones(api_client)

    # 3. Si tenemos la URL, descargar y guardar los datos
    if datos_url:
        descargar_y_guardar_datos(datos_url, OUTPUT_PATH)

if __name__ == "__main__":
    main()
