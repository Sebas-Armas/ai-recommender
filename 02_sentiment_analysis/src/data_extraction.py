"""
main.py
Extracts places data from Google Places API (New) for multiple provinces and tourism categories.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List

import requests
from dotenv import load_dotenv


def load_api_key(dotenv_path: Path) -> str:
    """
    Load API key from .env file.

    :param dotenv_path: Path to .env file.
    :return: Google Places API key as string.
    """
    load_dotenv(dotenv_path)
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        raise ValueError("❌ GOOGLE_PLACES_API_KEY not found in .env")
    return api_key


def load_categories(json_path: Path) -> Dict[str, Any]:
    """
    Load tourism categories and place types from JSON file.

    :param json_path: Path to JSON file.
    :return: Dictionary of categories.
    """
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_payload(place_type: str, province: str, max_results: int = 20) -> Dict[str, Any]:
    """
    Build the payload for the Google Places API request.

    :param place_type: Place type (Google Places type).
    :param province: Province name.
    :param max_results: Maximum results per type.
    :return: Payload as dictionary.
    """
    query = f"{place_type} in {province} Spain"
    payload = {
        "textQuery": query,
        "includedType": place_type,
        "maxResultCount": max_results
    }

    return payload


def call_places_api(
    api_key: str,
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
        "X-Goog-Api-Key": api_key,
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
            "places.reviewSummary"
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
            return call_places_api(api_key, payload, fallback=True)

    print(f"❌ Error {response.status_code}: {response.text}")
    return []


def extract_place(place: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract structured place data.

    :param place: Raw place dictionary from API.
    :return: Structured place dictionary.
    """
    return {
        "place_id": place.get("id"),
        "name": place.get("displayName", {}).get("text", ""),
        "type": place.get("primaryType"),
        "address": place.get("formattedAddress", ""),
        "phone": place.get("internationalPhoneNumber"),
        "rating": place.get("rating"),
        "review_count": place.get("userRatingCount"),
        "gmap_uri": place.get("googleMapsUri"),
        "place_uri": place.get("websiteUri"),
        "open_hours": place.get("regularOpeningHours", {}).get("weekdayDescriptions"),
        "price_level": place.get("priceLevel"),
        "place_summary": place.get("editorialSummary", {}).get("text"),
        "review_summary": place.get("reviewSummary"),
        "reviews": [
            {
                "text": rev.get("text", {}).get("text", ""),
                "rating": rev.get("rating")
            }
            for rev in place.get("reviews", [])
        ]
    }

def is_type_match(
    place: Dict[str, Any],
    expected_type: str
) -> bool:
    """
    Check if the place matches the expected type.
    """
    primary = place.get("primaryType")
    all_types = place.get("types", [])

    if expected_type == primary:
        return True
    if expected_type in all_types:
        return True
    return False


def main():
    """
    Main execution entry point.
    """
    # Resolve paths
    notebook_dir = Path().resolve()
    base_dir = notebook_dir.parent
    dotenv_path = base_dir / ".env"
    tourism_json_path = base_dir / "data" / "tourism_topics.json"

    # Load API key and categories
    api_key = load_api_key(dotenv_path)
    tourism_config = load_categories(tourism_json_path)

    # Provinces and categories to process
    provinces = ["Madrid"]
    categories = list(tourism_config.keys())

    locals_per_type = 5
    all_results = []

    for province in provinces:
        print(f"\n📍 Processing province: {province}")

        province_result = {
            "province": province,
            "categories": []
        }

        for category in categories:
            print(f"→ Category: {category}")
            category_data = {
                "name": category,
                "places": []
            }

            place_types = tourism_config[category]["gmap_types"]

            for place_type in place_types:
                print(f"   • Type: {place_type}")
                payload = build_payload(place_type, province, max_results=locals_per_type)
                raw_places = call_places_api(api_key, payload)
                kept = 0
                for place in raw_places:
                    if is_type_match(place, place_type):
                        place_data = extract_place(place)
                        category_data["places"].append(place_data)
                        kept += 1

                print(f"      ✓ Kept: {kept} | ✗ Discarded: {len(raw_places) - kept}")

            province_result["categories"].append(category_data)

        all_results.append(province_result)

        # Save JSON per province
        output_file = base_dir / "data" / "raw" / f"places_{province}.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)

        print(f"✅ Saved: {output_file.resolve()}")


if __name__ == "__main__":
    main()
