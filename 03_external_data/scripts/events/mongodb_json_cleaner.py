#!/usr/bin/env python3
"""
MongoDB JSON Cleaner for Touristic Events Data
==============================================

This script cleans the processed touristic events JSON file to make it 
compatible with MongoDB import by:
1. Removing null values
2. Cleaning empty fields
3. Validating document structure
4. Ensuring proper UTF-8 encoding
5. Adding MongoDB-friendly _id field (optional)

Usage:
    python mongodb_json_cleaner.py
"""

import json
import re
from typing import Dict, Any, List
import uuid


# Configuration
INPUT_FILE = "/Users/sebastian/Desktop/touristic_events_spain_processed.json"
OUTPUT_FILE = "/Users/sebastian/Desktop/touristic_events_spain_mongodb_ready.json"


def clean_string(text: str) -> str:
    """Clean and normalize string values."""
    if not text or not isinstance(text, str):
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Remove null bytes that can cause issues
    text = text.replace('\x00', '')
    
    return text


def clean_array(arr: List) -> List:
    """Clean arrays by removing empty strings and null values."""
    if not isinstance(arr, list):
        return []
    
    cleaned = []
    for item in arr:
        if isinstance(item, str):
            cleaned_item = clean_string(item)
            if cleaned_item:  # Only add non-empty strings
                cleaned.append(cleaned_item)
        elif item is not None:
            cleaned.append(item)
    
    return cleaned


def clean_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Clean a single document for MongoDB compatibility."""
    cleaned_doc = {}
    
    # Required fields that should always exist
    required_fields = ['name', 'province', 'event_category']
    
    for field in required_fields:
        if field in doc:
            if isinstance(doc[field], str):
                cleaned_value = clean_string(doc[field])
                if cleaned_value:
                    cleaned_doc[field] = cleaned_value
            else:
                cleaned_doc[field] = doc[field]
        else:
            # Add default values for missing required fields
            if field == 'name':
                cleaned_doc[field] = "Unnamed Event"
            elif field == 'province':
                cleaned_doc[field] = "Unknown"
            elif field == 'event_category':
                cleaned_doc[field] = "Folclore-Tradiciones"
    
    # Optional fields with special handling
    if 'description' in doc and doc['description'] is not None:
        cleaned_desc = clean_string(doc['description'])
        if cleaned_desc:
            cleaned_doc['description'] = cleaned_desc
    
    # Handle categories array
    if 'categories' in doc:
        cleaned_categories = clean_array(doc['categories'])
        if cleaned_categories:
            cleaned_doc['categories'] = cleaned_categories
    
    # Handle dates object
    if 'dates' in doc and isinstance(doc['dates'], dict):
        dates = {}
        if 'months' in doc['dates']:
            cleaned_months = clean_array(doc['dates']['months'])
            dates['months'] = cleaned_months
        
        # Only add dates if it has content
        if dates:
            cleaned_doc['dates'] = dates
    
    # Add a MongoDB-friendly _id if desired (uncomment next line)
    # cleaned_doc['_id'] = str(uuid.uuid4())
    
    return cleaned_doc


def validate_document(doc: Dict[str, Any], index: int) -> bool:
    """Validate a document for basic requirements."""
    if not isinstance(doc, dict):
        print(f"WARNING: Document {index} is not a dictionary")
        return False
    
    if not doc.get('name'):
        print(f"WARNING: Document {index} missing name field")
        return False
    
    if not doc.get('province'):
        print(f"WARNING: Document {index} missing province field")
        return False
    
    return True


def main():
    """Main cleaning process."""
    print("🧹 Starting MongoDB JSON Cleaner...")
    
    # Load the input file
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"✅ Loaded {len(data)} documents from {INPUT_FILE}")
    except FileNotFoundError:
        print(f"❌ ERROR: File not found: {INPUT_FILE}")
        return
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON format: {e}")
        return
    except Exception as e:
        print(f"❌ ERROR: Could not read file: {e}")
        return
    
    if not isinstance(data, list):
        print("❌ ERROR: JSON root should be an array")
        return
    
    # Clean each document
    cleaned_data = []
    skipped_count = 0
    
    for i, doc in enumerate(data):
        try:
            cleaned_doc = clean_document(doc)
            
            # Validate the cleaned document
            if validate_document(cleaned_doc, i):
                cleaned_data.append(cleaned_doc)
            else:
                skipped_count += 1
                print(f"⚠️  Skipping document {i} due to validation issues")
                
        except Exception as e:
            print(f"❌ ERROR processing document {i}: {e}")
            skipped_count += 1
    
    print(f"🔍 Processing complete:")
    print(f"   • Original documents: {len(data)}")
    print(f"   • Cleaned documents: {len(cleaned_data)}")
    print(f"   • Skipped documents: {skipped_count}")
    
    # Save the cleaned data
    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        print(f"✅ Cleaned JSON saved to: {OUTPUT_FILE}")
        
        # Show sample structure
        if cleaned_data:
            print(f"\n📋 Sample document structure:")
            sample = cleaned_data[0]
            for key, value in sample.items():
                if isinstance(value, str):
                    preview = value[:50] + "..." if len(value) > 50 else value
                    print(f"   • {key}: \"{preview}\"")
                elif isinstance(value, list):
                    print(f"   • {key}: [{len(value)} items]")
                elif isinstance(value, dict):
                    print(f"   • {key}: {{{len(value)} fields}}")
                else:
                    print(f"   • {key}: {type(value).__name__}")
        
    except Exception as e:
        print(f"❌ ERROR saving cleaned file: {e}")
        return
    
    # Show category distribution
    category_counts = {}
    for doc in cleaned_data:
        category = doc.get('event_category', 'Unknown')
        category_counts[category] = category_counts.get(category, 0) + 1
    
    print(f"\n📊 Category distribution:")
    for category, count in sorted(category_counts.items()):
        print(f"   • {category}: {count}")
    
    print(f"\n🎉 MongoDB JSON cleaning completed successfully!")
    print(f"💡 Try importing the new file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
