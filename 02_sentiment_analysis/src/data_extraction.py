"""
main.py
Extract places data from Google Places API (New) for multiple provinces and tourism categories.
clean reviews, and insert to MongoDB.
"""

import sys
import re
import time
import unicodedata
from pathlib import Path
from typing import Dict, Any, List

import requests

base_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(base_dir))
from utils import MongoHelper
from config import GOOGLE_PLACES_API_KEY


def build_payload(place_type: str, province: str, max_results: int = 20) -> Dict[str, Any]:
    """
    Build the payload for the Google Places API request.

    :param place_type: Place type (Google Places type).
    :param province: Province name.
    :param max_results: Maximum results per type.
    :return: Payload as dictionary.
    """
    query = f"{place_type} in {province}, Spain"
    return {
        "textQuery": query,
        "includedType": place_type,
        "maxResultCount": max_results
    }


def call_places_api(
    payload: Dict[str, Any],
    fallback: bool = False
) -> List[Dict[str, Any]]:
    """
    Call the Google Places API.

    :param api_key: Google Places API key.
    :param payload: Request payload.
    :return: List of place results.
    """
    endpoint = "https://places.googleapis.com/v1/places:searchText"

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_PLACES_API_KEY,
        "X-Goog-FieldMask": (
            "places.id,"
            "places.displayName,"
            "places.primaryType,"
            "places.types,"
            "places.formattedAddress,"
            "places.internationalPhoneNumber,"
            "places.rating,"
            "places.userRatingCount,"
            "places.googleMapsUri,"
            "places.websiteUri,"
            "places.regularOpeningHours,"
            "places.priceLevel,"
            "places.editorialSummary,"
            "places.reviews,"
        )
    }

    response = requests.post(endpoint, headers=headers, json=payload)

    if response.status_code == 200:
        return response.json().get("places", [])

    if response.status_code == 400 and not fallback:
        if "Invalid included_type" in response.text:
            print("⚠️ Invalid includedType, retrying without includedType...")
            # Remove includedType and retry once
            payload.pop("includedType", None)
            return call_places_api(payload, fallback=True)

    print(f"❌ Error {response.status_code}: {response.text}")
    return []


def clean_review_text(text: str) -> str:
    """
    Clean review text for NLP:
    - Lowercase
    - Remove known noise phrases
    - Remove emojis/symbols
    - Remove HTML
    - Normalize whitespace and escape sequences
    """
    if not text:
        return ""

    # 1. Lowercase
    text = text.lower()

    # 2. Remove unwanted phrases
    for phrase in ["translated by google", "original review", "see translation"]:
        text = text.replace(phrase, "")

    # 3. Remove special symbols/emojis
    text = ''.join(
        c for c in text if not unicodedata.category(c).startswith('So')
    )

    # 4. Remove HTML tags
    text = re.sub(r'<[^>]+>', "", text)

    # 5. Normalize whitespace (multiple spaces, tabs, line breaks)
    text = re.sub(r"\s+", " ", text).strip()

    return text



def is_type_match(place: Dict[str, Any], expected_type: str) -> bool:
    """
    Check if the place matches the expected type.
    """
    primary = place.get("primaryType")
    all_types = place.get("types", [])
    return expected_type == primary or expected_type in all_types


def extract_place(
    place: Dict[str, Any],
    place_type: str,
    category_id: str,
    province_id: str
) -> Dict[str, Any]:
    """
    Extract structured place data.

    :param place: Raw place dictionary from API.
    :return: Structured place dictionary.
    """
    return {
        "_id": place.get("id"),
        "province_id": province_id,
        "category_key": category_id,
        "place_type": place_type,
        "primaryType": place.get("primaryType"),
        "all_types": place.get("types"),
        "name": place.get("displayName", {}).get("text", ""),
        "address": place.get("formattedAddress", ""),
        "phone": place.get("internationalPhoneNumber"),
        "rating": place.get("rating"),
        "review_count": place.get("userRatingCount"),
        "gmap_uri": place.get("googleMapsUri"),
        "place_uri": place.get("websiteUri"),
        "open_hours": place.get("regularOpeningHours", {}).get("weekdayDescriptions"),
        "price_level": place.get("priceLevel"),
        "place_summary": place.get("editorialSummary", {}).get("text"),
        "reviews": [
            {
                "originalText": rev.get("originalText", {}).get("text", ""),
                "cleanText": clean_review_text(rev.get("originalText", {}).get("text", "")),
                "lang": rev.get("originalText", {}).get("languageCode", None),
                "rating": rev.get("rating", None),
                "publish_time": rev.get("publishTime", None),
                "sentiment": None,
                "processed": False,
            }
            for rev in place.get("reviews", [])
        ]
    }


def display_total_locals(locals: int, prov_count: int) -> None:
    gmap_places = 45
    print(f"Locals: {locals} | Gmap PLaces: {gmap_places} | Provinces: {prov_count}")
    total_places_prov = locals * gmap_places
    print(f"Locals per Province {total_places_prov}")
    print(f"Total locals {total_places_prov * prov_count}\n")


def merge_reviews(place_col: MongoHelper, place_id: str, new_reviews: List[Dict[str, Any]]) -> int:
    """
    Append new reviews to an existing place document.
    Reviews are matched by exact 'originalText' to avoid duplicates.

    :param place_id: Google Place ID (also Mongo _id).
    :param new_reviews: List of review dicts to add.
    :return: Number of reviews appended.
    """
    existing_doc = place_col.find_one({"_id": place_id}, {"reviews": 1})
    if not existing_doc:
        return 0

    existing_texts = {
        rev.get("originalText", "").strip()
        for rev in existing_doc.get("reviews", [])
    }

    unique_new_reviews = [
        {
            "originalText": rev.get("originalText", {}).get("text", ""),
            "cleanText": clean_review_text(rev.get("originalText", {}).get("text", "")),
            "lang": rev.get("originalText", {}).get("languageCode", None),
            "rating": rev.get("rating", None),
            "publish_time": rev.get("publishTime", None),
            "sentiment": None,
            "processed": False,
        }
        for rev in new_reviews
        if rev.get("originalText", {}).get("text", "").strip() not in existing_texts
    ]

    if not unique_new_reviews:
        return 0

    place_col.update_one(
        {"_id": place_id},
        {"$push": {"reviews": {"$each": unique_new_reviews}}}
    )

    return len(unique_new_reviews)

def main():
    """
    Main execution entry point.
    """

    provinces_col = MongoHelper(collection_name="provinces")
    provinces = provinces_col.find(
        projection={"province_name": 1},
        sort={"province_name": 1}
    )

    # Divide Extraccion in batches of 5, total 52
    # 0-4 Done
    # 5-10 Done
    # 10-15 Done
    # 15-20 Done
    # 20-25 Done
    # 25-30 Done
    # 30-35 Done
    # 35-40 Done
    # 40-45 Done

    first_batch = provinces[45:52]
    provinces = first_batch

    print([pro['province_name'] for pro in provinces])

    categories_col = MongoHelper(collection_name="tourism_categories")
    categories = categories_col.find(
        projection={
            "display_name": 1,
            "gmap_types": 1,
        }
    )

    places_col = MongoHelper(collection_name="places")

    # 45 Gmao Places * locals_per_type = 225
    locals_per_type = 20
    display_total_locals(locals_per_type, len(provinces))

    for province in provinces:
        time.sleep(1)
        print(f"\n📍 Processing province: {province['province_name']}")

        for category in categories:
            time.sleep(1)
            print(f"→ Category: {category['display_name']}")

            place_types = category["gmap_types"]

            for place_type in place_types:
                time.sleep(1)
                print(f"   • Type: {place_type}")
                payload = build_payload(place_type, province["province_name"], max_results=locals_per_type)
                raw_places = call_places_api(payload)
                kept, edited = 0, 0
                for place in raw_places:
                    time.sleep(1)
                    if is_type_match(place, place_type):
                        if places_col.exists_by_id(place.get("id")):
                            reviews_added = merge_reviews(places_col, place.get("id"), place.get("reviews", []))
                            if(reviews_added):
                                print(f"Id: {place.get('id')} found, {reviews_added} reviews added")
                            edited += 1
                        else:
                            place_doc = extract_place(
                                place,
                                place_type,
                                category['_id'],
                                province['_id']
                            )
                            places_col.insert_one(place_doc)
                            kept += 1

                print(f"      Total Places found: {len(raw_places)}")
                print(f"      ✓ Kept: {kept} | - Edited: {edited} | ✗ Discarded: {len(raw_places) - kept - edited}")

    print("✅ All done and saved to MongoDB.")


if __name__ == "__main__":
    main()
