import os
import pandas as pd

# Rutas de los archivos de datos
RAW_DATA_PATH = os.path.join('..', '..', 'data', 'raw')

# Funcin para cargar y concatenar mltiples archivos CSV
def load_and_concat_csvs(file_pattern, num_parts):
    dfs = []
    for i in range(1, num_parts + 1):
        file_path = os.path.join(RAW_DATA_PATH, f"{file_pattern}{i}.csv")
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            dfs.append(df)
        else:
            print(f"[ADVERTENCIA] No se encontr el archivo: {file_path}")
    if dfs:
        return pd.concat(dfs, ignore_index=True)
    else:
        print(f"[ERROR] No se encontraron archivos para el patrn {file_pattern}")
        return pd.DataFrame()

def eda_report(df, name):
    print(f"\n{'='*40}\nEDA para: {name}\n{'='*40}")
    print("\nPrimeras 5 filas:")
    print(df.head())
    print("\nInformacin general:")
    df.info()
    print("\nEstadsticas descriptivas:")
    print(df.describe(include='all'))
    print(f"\nDimensiones: {df.shape[0]} filas, {df.shape[1]} columnas")
    print("\nValores faltantes por columna:")
    print(df.isnull().sum())
    print(f"\nFilas duplicadas: {df.duplicated().sum()}")

if __name__ == "__main__":
    # Cargar Experience Catalog
    exp_catalog_path = os.path.join(RAW_DATA_PATH, 'experiences_catalog v1.csv')
    experience_catalog = pd.read_csv(exp_catalog_path)

    # Cargar Availability Matrix
    avail_matrix_path = os.path.join(RAW_DATA_PATH, 'availability_matrix V1.csv')
    availability_matrix = pd.read_csv(avail_matrix_path)

    # Cargar y concatenar Reviews
    reviews = load_and_concat_csvs('reviews_V1_part', 4)

    # Cargar y concatenar Bookings
    bookings = load_and_concat_csvs('bookings_V1_part', 15)

    # EDA para cada DataFrame
    eda_report(experience_catalog, 'Experience Catalog')
    eda_report(availability_matrix, 'Availability Matrix')
    eda_report(reviews, 'Reviews')
    eda_report(bookings, 'Bookings') 