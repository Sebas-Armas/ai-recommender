import pandas as pd
import os
from transformers import pipeline
from tqdm import tqdm

# --- Configuration ---
DATA_DIR = "/Users/sebastian/Desktop/Data-TFM/"
NORMALIZED_POIS_FILE = os.path.join(DATA_DIR, "processed/points_of_interest/pois_normalized.csv")
CATEGORIZED_POIS_FILE = os.path.join(DATA_DIR, "processed/points_of_interest/pois_categorized.csv")

TARGET_CATEGORIES = [
    "Cultural", "Natural", "Playa", "Religioso", "Gastronomico",
    "Urbano", "Compras", "Museo", "Recreativo", "Otro"
]

# --- Main Logic ---

def build_classification_text(row):
    """Builds a single descriptive string from the row's data for classification."""
    parts = [
        row.get('nombre_poi'),
        row.get('descripcion'),
        f"(Type: {row.get('categoria')})"
    ]
    return ". ".join(part for part in parts if pd.notna(part))

def categorize_pois():
    """
    Loads normalized POI data, uses a zero-shot model to assign a standard
    category, and saves the final categorized table.
    """
    print("--- Starting POI Categorization Script (Zero-Shot) ---")

    # 1. Load Data
    try:
        pois_df = pd.read_csv(NORMALIZED_POIS_FILE)
        print(f"Loaded {len(pois_df)} records to be categorized.")
    except FileNotFoundError:
        print(f"FATAL: Input file not found at {NORMALIZED_POIS_FILE}")
        return

    # 2. Initialize Hugging Face Pipeline
    print("Initializing zero-shot-classification pipeline with 'facebook/bart-large-mnli'...")
    try:
        classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli", device=0)
    except Exception:
        print("Could not initialize pipeline on GPU, falling back to CPU.")
        classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    print("Pipeline initialized successfully.")

    # 3. Define and Apply Classification Function
    print("Categorizing POIs... (This may take a while)")
    
    def classify_row(text_to_classify):
        if not text_to_classify:
            return "Otro"
        result = classifier(text_to_classify, candidate_labels=TARGET_CATEGORIES)
        return result['labels'][0]

    # Use tqdm for a progress bar on the apply function
    tqdm.pandas(desc="Categorizing")
    pois_df['input_text'] = pois_df.apply(build_classification_text, axis=1)
    pois_df['new_category'] = pois_df['input_text'].progress_apply(classify_row)

    # 4. Finalize and Save DataFrame
    final_df = pois_df[['nombre_poi', 'provincia', 'rating', 'new_category']]
    final_df = final_df.rename(columns={'new_category': 'categoria'})

    print(f"\nSaving final categorized table to: {CATEGORIZED_POIS_FILE}")
    os.makedirs(os.path.dirname(CATEGORIZED_POIS_FILE), exist_ok=True)
    final_df.to_csv(CATEGORIZED_POIS_FILE, index=False, encoding='utf-8')

    print("\n--- Script Finished Successfully! ---")

if __name__ == "__main__":
    categorize_pois()
