# absa_mongo.py

from transformers import pipeline
import sys
from pathlib import Path
from bson import ObjectId
from tqdm import tqdm

NOTEBOOK_DIR = Path().resolve()
BASE_DIR = NOTEBOOK_DIR.parent.parent
sys.path.append(str(BASE_DIR))
from utils import MongoHelper

CONF_THRESHOLD = 0.85

# ---------- GPU Pipeline ----------
classifier = pipeline(
    "text-classification",
    model="yangheng/deberta-v3-base-absa-v1.1",
    device=0  # GPU
)

# ---------- Functions ----------
def batch_aspect_inference(review_text: str, aspects: list):
    """
    aspects: list of aspects
    returns: dict of non-neutral aspects and their labels
    """
    # Prepare batch input
    batch_input = [{"text": review_text, "text_pair": a} for a in aspects]
    batch_results = classifier(batch_input)

    # Collect non-neutral results
    aspect_results = {}
    for aspect, res in zip(aspects, batch_results):
        if res['score'] >= CONF_THRESHOLD:
            aspect_results[aspect] = res['label']
    return aspect_results


# ---------- Main Processing ----------
def process_provinces():
    places_col = MongoHelper("places")
    province_col = MongoHelper("provinces")
    cat_col = MongoHelper("tourism_categories")

    all_cats = {doc['_id']: doc['topics'] for doc in cat_col.find({}, {"topics": 1, "_id": 1})}
    provinces = province_col.find(projection={"province_name": 1}, sort={"province_name": 1})

    for province in provinces:
        print(f"Province: {province['province_name']} ({province['_id']}) start")
        province_id = province['_id']

        # Get places in province
        query = {"province_id": ObjectId(province_id)}
        places = places_col.find(query)
        for place in tqdm(places, desc="Processing Places", ncols=100, colour="green"):
            category_id = place['category_key']
            topics = all_cats.get(category_id, {})

            for review in place.get('reviews', []):
                if review.get('processed', False):
                    continue  # Skip already processed reviews

                lang = review.get('lang', 'en')
                # Build aspect list
                aspects = [topic for topic, langs in topics.items() if lang in langs]

                # Run batch inference & Update review
                review['sentiment'] = batch_aspect_inference(review['cleanText'], aspects)
                review['processed'] = True

            # Save updated reviews back to Mongo
            places_col.update_one(
                {"_id": place['_id']},
                {"$set": {"reviews": place['reviews']}}
            )

        print(f"✅ Province: {province['province_name']} done")
        return

def main():
    process_provinces()
    print("✅ All provinces processed.")

if __name__ == "__main__":
    main()

