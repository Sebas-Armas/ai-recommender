import pandas as pd
import os

# --- Configuration ---
DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/"
RAW_POIS_FILE = os.path.join(DATA_DIR, "raw/points_of_interest/points_of_interest.csv")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed/points_of_interest/")
OUTPUT_FILE = os.path.join(PROCESSED_DIR, "pois_normalized.csv")

MIN_RATING = 4.0
MIN_USER_RATINGS = 30
EXCLUDED_CATEGORY = 'travel_agency'

# --- Main Logic ---

def normalize_points_of_interest():
    """
    Loads raw POI data, applies a series of cleaning and filtering steps,
    and saves the curated data to a new CSV file.
    """
    print("--- Starting Points of Interest Normalization Script ---")

    # 1. Load Data
    try:
        pois_df = pd.read_csv(RAW_POIS_FILE)
        print(f"Loaded {len(pois_df)} initial records.")
    except FileNotFoundError:
        print(f"FATAL: Input file not found at {RAW_POIS_FILE}")
        return

    # 2. Clean, Filter, and Sort Data
    # This sequence of operations is chained together for efficiency and readability.
    final_df = (
        pois_df
        # Drop rows with missing essential data first
        .dropna(subset=['rating', 'user_ratings_total'])
        # Apply quality filters using a query string
        .query(f"rating >= {MIN_RATING} and user_ratings_total >= {MIN_USER_RATINGS}")
        # Exclude unwanted categories
        .query(f"categoria != '{EXCLUDED_CATEGORY}'")
        # Remove duplicates within each province, keeping the first entry
        .drop_duplicates(subset=['nombre_poi', 'provincia'], keep='first')
        # Sort for final presentation: alphabetically by province, then by rating
        .sort_values(by=['provincia', 'rating'], ascending=[True, False])
        # Select and reorder the final desired columns
        [['nombre_poi', 'provincia', 'categoria', 'rating', 'descripcion']]
    )

    print(f"Filtered down to {len(final_df)} high-quality, unique records.")

    # 3. Save Final Result
    try:
        os.makedirs(PROCESSED_DIR, exist_ok=True)
        final_df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
        print(f"\nSaving final normalized table to: {OUTPUT_FILE}")
        print("--- Script Finished Successfully! ---")
    except Exception as e:
        print(f"FATAL: An error occurred while saving the final CSV file: {e}")


if __name__ == "__main__":
    normalize_points_of_interest() 