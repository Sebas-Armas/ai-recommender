import json
import os
from transformers import pipeline
from tqdm import tqdm

# --- Configuration ---
EVENTS_JSON_PATH = "/Users/sebastian/Desktop/touristic_events_spain.json"
OUTPUT_JSON_PATH = "/Users/sebastian/Desktop/touristic_events_spain_processed.json"

TARGET_CATEGORIES = [
    "Fiestas-Patronales",      # Santos patrones, procesiones religiosas
    "Gastronomia",             # Ferias gastronómicas, productos locales  
    "Carnaval",                # Carnavales específicamente
    "Folclore-Tradiciones",    # Danzas, música tradicional, costumbres
    "Festivales-Artisticos",   # Música, teatro, arte contemporáneo
    "Ferias-Comerciales",      # Ferias de productos, artesanía, mercados
    "Deportes-Competicion"     # Eventos deportivos, competiciones
]

# --- Main Logic ---

def build_classification_text(event):
    """Builds a single descriptive string from the event's data for classification."""
    parts = []
    
    # Add event name
    if event.get('name'):
        parts.append(event['name'])
    
    # Add description if available
    if event.get('description'):
        parts.append(event['description'])
    
    # Add categories as context
    if event.get('categories') and isinstance(event['categories'], list):
        categories_text = f"Categories: {', '.join(event['categories'])}"
        parts.append(categories_text)
    
    return ". ".join(parts)

def categorize_events():
    """
    Loads events JSON data, uses a zero-shot model to assign a standard
    category, and saves the final categorized JSON.
    """
    print("--- Starting Events Categorization Script (Zero-Shot) ---")

    # 1. Load Data
    try:
        with open(EVENTS_JSON_PATH, 'r', encoding='utf-8') as f:
            events_data = json.load(f)
        print(f"Loaded {len(events_data)} events to be categorized.")
    except FileNotFoundError:
        print(f"FATAL: Input file not found at {EVENTS_JSON_PATH}")
        return
    except json.JSONDecodeError:
        print(f"FATAL: Invalid JSON format in {EVENTS_JSON_PATH}")
        return

    # 2. Initialize Hugging Face Pipeline
    print("Initializing zero-shot-classification pipeline with 'facebook/bart-large-mnli'...")
    try:
        classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli", device=0)
        print("Pipeline initialized successfully on GPU.")
    except Exception:
        print("Could not initialize pipeline on GPU, falling back to CPU.")
        try:
            classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
            print("Pipeline initialized successfully on CPU.")
        except Exception as e:
            print(f"FATAL: Could not initialize pipeline: {e}")
            return

    # 3. Define and Apply Classification Function
    print("Categorizing events... (This may take a while)")
    
    def classify_event(text_to_classify):
        if not text_to_classify:
            return "Folclore-Tradiciones"  # Default fallback
        try:
            result = classifier(text_to_classify, candidate_labels=TARGET_CATEGORIES)
            return result['labels'][0]
        except Exception as e:
            print(f"Error classifying text: {e}")
            return "Folclore-Tradiciones"  # Default fallback

    # Process each event with progress bar
    for i, event in enumerate(tqdm(events_data, desc="Categorizing events")):
        # Build classification text
        classification_text = build_classification_text(event)
        
        # Get category
        event_category = classify_event(classification_text)
        
        # Add new category to the event
        event['event_category'] = event_category

    # 4. Save the processed JSON
    print(f"\nSaving categorized events to: {OUTPUT_JSON_PATH}")
    try:
        with open(OUTPUT_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(events_data, f, ensure_ascii=False, indent=2)
        print("File saved successfully!")
    except Exception as e:
        print(f"Error saving file: {e}")
        return

    # 5. Show categorization summary
    category_counts = {}
    for event in events_data:
        category = event.get('event_category', 'Unknown')
        category_counts[category] = category_counts.get(category, 0) + 1

    print("\n--- Categorization Summary ---")
    for category, count in sorted(category_counts.items()):
        print(f"{category}: {count} events")

    print("\n--- Script Finished Successfully! ---")

if __name__ == "__main__":
    categorize_events()
