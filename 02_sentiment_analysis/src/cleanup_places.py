import sys
from pathlib import Path
from typing import List, Dict, Any
from bson import ObjectId

base_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(base_dir))
from utils.mongo_helper import MongoHelper


def clean_reviews(reviews: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Clean reviews list:
    - remove empty cleanText
    - keep only lang in {"en", "es"}
    """
    available_langs = ("en", "es")
    if not reviews:
        return []

    filtered = []
    for r in reviews:
        clean_text = r.get("cleanText", "")
        lang = r.get("lang")

        if not clean_text or clean_text.strip() == "":
            continue

        if lang not in available_langs:
            continue

        filtered.append(r)

    return filtered


def process_province(places_col: MongoHelper, province_id: str) -> int:
    """
    Process all places in a province and insert cleaned docs into test collection.

    :param places_col: Source MongoHelper (production data).
    :param mongo_dst: Destination MongoHelper (test collection).
    :param province_id: Province ObjectId string.
    :return: Count of processed documents.
    """
    query = {"province_id": ObjectId(province_id)}
    docs = places_col.find(query)

    for doc in docs:
        reviews = doc.get("reviews", [])
        reviews_cleaned = clean_reviews(reviews)

        # Insert into test collection (upsert by _id)
        update_doc: Dict[str, Any] = {
            "$set": {
                "reviews": reviews_cleaned,
                "has_reviews": len(reviews_cleaned) > 0,
                "has_rating": doc.get("rating") is not None,
            }
        }

        places_col.update_one({"_id": doc["_id"]}, update_doc)


def main():
    # Connect to source (prod) and destination (test) collections
    places_col = MongoHelper("places")
    provinces_col = MongoHelper("provinces")

    # Example province_ids list (replace with your real IDs)
    provinces = provinces_col.find(
        projection={"province_name": 1},
        sort={"province_name": 1}
    )

    for prov in provinces:
        print(f"Province: {prov['province_name']} ({prov['_id']}) start")
        process_province(places_col, prov['_id'])
        print(f"✅ Province: {prov['province_name']} done")

    print("🎯 Finished")


if __name__ == "__main__":
    main()
