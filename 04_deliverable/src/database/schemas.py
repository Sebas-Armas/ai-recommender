# MongoDB Schema Validation for TUI Agent v3.0
# Complete Spain coverage - 50 provinces + autonomous communities

MONGODB_SCHEMAS = {
    "provinces": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["province_code", "province_name", "autonomous_community", "capital"],
            "properties": {
                "province_code": {
                    "bsonType": "string",
                    "pattern": "^ES-[A-Z]{1,2}$",
                    "description": "ISO 3166-2:ES province code"
                },
                "province_name": {
                    "bsonType": "string",
                    "minLength": 3,
                    "maxLength": 50,
                    "description": "Official province name"
                },
                "autonomous_community": {
                    "bsonType": "string",
                    "minLength": 5,
                    "maxLength": 50,
                    "description": "Autonomous community name"
                },
                "capital": {
                    "bsonType": "string",
                    "minLength": 3,
                    "maxLength": 50,
                    "description": "Province capital city"
                },
                "population": {
                    "bsonType": "number",
                    "minimum": 0,
                    "description": "Province population"
                },
                "area_km2": {
                    "bsonType": "number", 
                    "minimum": 0,
                    "description": "Province area in km2"
                },
                "coordinates": {
                    "bsonType": "object",
                    "required": ["latitude", "longitude"],
                    "properties": {
                        "latitude": {
                            "bsonType": "number",
                            "minimum": -90,
                            "maximum": 90
                        },
                        "longitude": {
                            "bsonType": "number",
                            "minimum": -180,
                            "maximum": 180
                        }
                    }
                },
                "tourism_data": {
                    "bsonType": "object",
                    "properties": {
                        "peak_season": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "number",
                                "minimum": 1,
                                "maximum": 12
                            }
                        },
                        "main_attractions": {
                            "bsonType": "array",
                            "items": {"bsonType": "string"}
                        },
                        "climate_type": {"bsonType": "string"},
                        "accessibility_level": {
                            "bsonType": "string",
                            "enum": ["muy_alta", "alta", "media", "baja"]
                        }
                    }
                },
                "ml_metadata": {
                    "bsonType": "object",
                    "properties": {
                        "forecasting_model_id": {"bsonType": "string"},
                        "data_coverage": {
                            "bsonType": "number",
                            "minimum": 0,
                            "maximum": 1
                        },
                        "last_training": {"bsonType": "date"}
                    }
                }
            }
        }
    },
    
    "categories": {
        "$jsonSchema": {
            "bsonType": "object", 
            "required": ["category_id", "name", "description"],
            "properties": {
                "category_id": {
                    "bsonType": "string",
                    "pattern": "^[a-z_]+$",
                    "description": "Unique category identifier"
                },
                "name": {
                    "bsonType": "string",
                    "minLength": 5,
                    "maxLength": 100,
                    "description": "Category display name"
                },
                "description": {
                    "bsonType": "string",
                    "minLength": 10,
                    "maxLength": 500,
                    "description": "Category description"
                },
                "parent_category": {
                    "bsonType": "string",
                    "description": "Parent category (optional)"
                },
                "keywords": {
                    "bsonType": "array",
                    "items": {"bsonType": "string"},
                    "description": "Keywords for matching"
                },
                "ml_tags": {
                    "bsonType": "array", 
                    "items": {"bsonType": "string"},
                    "description": "ML processing tags"
                },
                "priority_provinces": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "string",
                        "pattern": "^ES-[A-Z]{1,2}$"
                    },
                    "description": "Provinces where this category is prominent"
                }
            }
        }
    },
    
    "experiences": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["experience_id", "name", "province", "city", "category", "price"],
            "properties": {
                "experience_id": {
                    "bsonType": "string",
                    "pattern": "^exp_[a-z0-9_]+$",
                    "description": "Unique experience identifier with exp_ prefix"
                },
                "province": {
                    "bsonType": "string",
                    "pattern": "^ES-[A-Z]{1,2}$",
                    "description": "ISO province code from provinces collection"
                },
                "price": {
                    "bsonType": "number",
                    "minimum": 0,
                    "maximum": 10000,
                    "description": "Price in EUR between 0 and 10000"
                },
                "sentiment_score": {
                    "bsonType": "number",
                    "minimum": 1,
                    "maximum": 5,
                    "description": "ML sentiment score 1-5"
                },
                "category": {
                    "bsonType": "string",
                    "enum": ["cultura", "naturaleza", "gastronomia", "aventura", "ocio"],
                    "description": "Valid category from categories collection"
                },
                "duration_hours": {
                    "bsonType": "number",
                    "minimum": 0.5,
                    "maximum": 168,
                    "description": "Duration in hours (max 1 week)"
                },
                "tags": {
                    "bsonType": "array",
                    "items": {"bsonType": "string"},
                    "minItems": 1,
                    "maxItems": 20,
                    "description": "Experience tags for ML processing"
                },
                "demand_forecast": {
                    "bsonType": "object",
                    "description": "Prophet forecasting results"
                },
                "similar_experiences": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "string",
                        "pattern": "^exp_[a-z0-9_]+$"
                    },
                    "maxItems": 10,
                    "description": "Related experience IDs"
                }
            }
        }
    },
    
    # NUEVA COLECCIÓN: Google Maps Places (Sebastián)
    "google_places": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "name", "category_key", "province_id", "country_id", "rating", "review_count"],
            "properties": {
                "_id": {
                    "bsonType": "string",
                    "description": "Google Places ID or generated ID"
                },
                "name": {
                    "bsonType": "string",
                    "minLength": 1,
                    "maxLength": 200,
                    "description": "Place name from Google Maps"
                },
                "address": {
                    "bsonType": "string",
                    "description": "Full address from Google Maps"
                },
                "category_key": {
                    "bsonType": "string",
                    "description": "Primary category classification"
                },
                "primaryType": {
                    "bsonType": "string",
                    "description": "Primary type from Google Maps"
                },
                "all_types": {
                    "bsonType": "array",
                    "items": {"bsonType": "string"},
                    "description": "All types from Google Maps API"
                },
                "province_id": {
                    "bsonType": "string",
                    "pattern": "^ES-[A-Z]{1,2}$",
                    "description": "ISO province code"
                },
                "country_id": {
                    "bsonType": "string",
                    "pattern": "^ES$",
                    "description": "Country code (España)"
                },
                "rating": {
                    "bsonType": "number",
                    "minimum": 1.0,
                    "maximum": 5.0,
                    "description": "Google Maps rating (1-5)"
                },
                "review_count": {
                    "bsonType": "number",
                    "minimum": 0,
                    "description": "Number of Google Maps reviews"
                },
                "phone": {
                    "bsonType": "string",
                    "description": "Phone number"
                },
                "gmap_uri": {
                    "bsonType": "string",
                    "description": "Google Maps URI"
                },
                "place_uri": {
                    "bsonType": "string", 
                    "description": "Google Places URI"
                },
                "place_summary": {
                    "bsonType": "string",
                    "description": "Place description/summary"
                },
                "place_type": {
                    "bsonType": "string",
                    "description": "General place type classification"
                },
                "price_level": {
                    "bsonType": ["number", "null"],
                    "minimum": 1,
                    "maximum": 4,
                    "description": "Google Maps price level (1-4) or null"
                },
                "open_hours": {
                    "bsonType": "array",
                    "items": {"bsonType": "string"},
                    "description": "Operating hours information"
                },
                "reviews": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "object",
                        "required": ["originalText", "rating"],
                        "properties": {
                            "originalText": {
                                "bsonType": "string",
                                "minLength": 1,
                                "description": "Original review text"
                            },
                            "cleanText": {
                                "bsonType": "string",
                                "description": "Preprocessed clean text"
                            },
                            "lang": {
                                "bsonType": "string",
                                "pattern": "^[a-z]{2}$",
                                "description": "Language code (es, en, fr, etc)"
                            },
                            "rating": {
                                "bsonType": "number",
                                "minimum": 1,
                                "maximum": 5,
                                "description": "Individual review rating"
                            },
                            "publish_time": {
                                "bsonType": "string",
                                "description": "Review publication timestamp"
                            },
                            "processed": {
                                "bsonType": "bool",
                                "description": "Whether review has been processed by ML"
                            },
                            "sentiment": {
                                "bsonType": ["object", "null"],
                                "description": "ABSA sentiment analysis results"
                            },
                            "aspects": {
                                "bsonType": ["object", "null"],
                                "properties": {
                                    "food": {
                                        "bsonType": "number",
                                        "minimum": -1,
                                        "maximum": 1,
                                        "description": "Food aspect sentiment (-1 to 1)"
                                    },
                                    "service": {
                                        "bsonType": "number", 
                                        "minimum": -1,
                                        "maximum": 1,
                                        "description": "Service aspect sentiment (-1 to 1)"
                                    },
                                    "ambiance": {
                                        "bsonType": "number",
                                        "minimum": -1,
                                        "maximum": 1,
                                        "description": "Ambiance aspect sentiment (-1 to 1)"
                                    },
                                    "price": {
                                        "bsonType": "number",
                                        "minimum": -1,
                                        "maximum": 1,
                                        "description": "Price aspect sentiment (-1 to 1)"
                                    },
                                    "location": {
                                        "bsonType": "number",
                                        "minimum": -1,
                                        "maximum": 1,
                                        "description": "Location aspect sentiment (-1 to 1)"
                                    }
                                },
                                "description": "Aspect-Based Sentiment Analysis results"
                            }
                        }
                    },
                    "description": "Array of Google Maps reviews"
                },
                # Campos ML procesados
                "ml_processed": {
                    "bsonType": "bool",
                    "description": "Whether place has been processed by ML pipeline"
                },
                "overall_sentiment": {
                    "bsonType": ["object", "null"],
                    "properties": {
                        "food": {"bsonType": "number", "minimum": -1, "maximum": 1},
                        "service": {"bsonType": "number", "minimum": -1, "maximum": 1}, 
                        "ambiance": {"bsonType": "number", "minimum": -1, "maximum": 1},
                        "price": {"bsonType": "number", "minimum": -1, "maximum": 1},
                        "location": {"bsonType": "number", "minimum": -1, "maximum": 1}
                    },
                    "description": "Aggregated ABSA sentiment across all reviews"
                },
                "recommendation_features": {
                    "bsonType": ["array", "null"],
                    "items": {"bsonType": "number"},
                    "description": "Feature vector for recommendation system"
                },
                "created_at": {
                    "bsonType": "date",
                    "description": "Record creation timestamp"
                },
                "updated_at": {
                    "bsonType": "date",
                    "description": "Record last update timestamp"
                }
            }
        }
    },
    
    "ml_metrics": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["model_type", "model_version", "created_at"],
            "properties": {
                "model_type": {
                    "bsonType": "string",
                    "enum": ["forecasting", "sentiment", "recommendations"],
                    "description": "Type of ML model"
                },
                "model_version": {
                    "bsonType": "string",
                    "pattern": "^v[0-9]+\\.[0-9]+\\.[0-9]+$",
                    "description": "Semantic version (vX.Y.Z)"
                },
                "accuracy_metrics": {
                    "bsonType": "object",
                    "description": "Model accuracy measurements"
                },
                "training_data_size": {
                    "bsonType": "number",
                    "minimum": 0,
                    "description": "Training dataset size"
                },
                "provinces_covered": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "string",
                        "pattern": "^ES-[A-Z]{1,2}$"
                    },
                    "description": "Provinces this model covers"
                },
                "created_at": {
                    "bsonType": "date",
                    "description": "Model creation timestamp"
                },
                "last_updated": {
                    "bsonType": "date",
                    "description": "Last model update"
                }
            }
        }
    }
}

# Index definitions for optimal performance
MONGODB_INDEXES = {
    "provinces": [
        {"keys": {"province_code": 1}, "unique": True},
        {"keys": {"autonomous_community": 1}},
        {"keys": {"coordinates": "2dsphere"}},  # Geospatial index
    ],
    
    "categories": [
        {"keys": {"category_id": 1}, "unique": True},
        {"keys": {"keywords": 1}},
        {"keys": {"priority_provinces": 1}},
    ],
    
    "experiences": [
        {"keys": {"experience_id": 1}, "unique": True},
        {"keys": {"province": 1, "category": 1}},
        {"keys": {"sentiment_score": -1}},
        {"keys": {"price": 1, "duration_hours": 1}},
        {"keys": {"tags": 1}},
        {
            "keys": {
                "name": "text", 
                "description": "text", 
                "tags": "text"
            },
            "weights": {"name": 10, "description": 5, "tags": 1},
            "name": "experiences_text_search"
        }
    ],
    
    # ÍNDICES PARA GOOGLE PLACES (Performance optimizado)
    "google_places": [
        {"keys": {"_id": 1}, "unique": True},
        {"keys": {"province_id": 1, "category_key": 1}},
        {"keys": {"rating": -1, "review_count": -1}},  # Top places
        {"keys": {"primaryType": 1}},
        {"keys": {"all_types": 1}},  # Multi-value index
        {"keys": {"ml_processed": 1}},  # Filter processed places
        # Geospatial seria útil si tuviéramos coordinates (futuro)
        # Text search en nombre, summary y reviews
        {
            "keys": {
                "name": "text",
                "place_summary": "text", 
                "address": "text"
            },
            "weights": {"name": 10, "place_summary": 5, "address": 2},
            "name": "google_places_text_search"
        },
        # Compound index para búsquedas frecuentes
        {"keys": {"province_id": 1, "rating": -1, "review_count": -1}},
        {"keys": {"category_key": 1, "rating": -1}},
        # ABSA sentiment indexes
        {"keys": {"overall_sentiment.food": -1}},
        {"keys": {"overall_sentiment.service": -1}},
        {"keys": {"reviews.lang": 1}},  # Language filtering
    ],
    
    "ml_metrics": [
        {"keys": {"model_type": 1, "model_version": 1}, "unique": True},
        {"keys": {"created_at": -1}},
        {"keys": {"provinces_covered": 1}},
    ]
}