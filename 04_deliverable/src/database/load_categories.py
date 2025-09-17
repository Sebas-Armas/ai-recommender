#!/usr/bin/env python3
"""
Load tourism categories to MongoDB - TUI Agent v3.0
Complete taxonomy: cultura, naturaleza, gastronomía, aventura, ocio
"""
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from urllib.parse import quote_plus

# Tourism categories with complete metadata
TOURISM_CATEGORIES = [
    {
        "category_id": "cultura",
        "name": "Cultura y Patrimonio",
        "description": "Experiencias relacionadas con historia, arte, monumentos, museos y patrimonio cultural",
        "keywords": [
            "museo", "monumento", "catedral", "iglesia", "castillo", "palacio",
            "arte", "historia", "patrimonio", "cultural", "arquitectura",
            "medieval", "romano", "gótico", "barroco", "renacentista",
            "flamenco", "tradición", "festival", "exposición", "galería"
        ],
        "ml_tags": [
            "heritage", "art", "museum", "historical", "architecture",
            "cultural_tourism", "monument", "religious", "traditional"
        ],
        "priority_provinces": [
            "ES-M",    # Madrid
            "ES-B",    # Barcelona
            "ES-SE",   # Sevilla
            "ES-GR",   # Granada
            "ES-TO",   # Toledo
            "ES-SG",   # Segovia
            "ES-CU",   # Cuenca
            "ES-SA",   # Salamanca
        ]
    },
    
    {
        "category_id": "naturaleza",
        "name": "Naturaleza y Paisajes",
        "description": "Experiencias en espacios naturales, parques nacionales, playas, montañas y actividades al aire libre",
        "keywords": [
            "playa", "montaña", "parque nacional", "senderismo", "naturaleza",
            "costa", "mar", "bosque", "río", "lago", "paisaje", "mirador",
            "verde", "rural", "campo", "sierra", "valle", "acantilado",
            "volcán", "cueva", "reserva", "natural", "ecológico"
        ],
        "ml_tags": [
            "nature", "outdoor", "beach", "mountain", "hiking", "landscape",
            "national_park", "coast", "rural", "ecological", "green"
        ],
        "priority_provinces": [
            "ES-TF",   # Tenerife
            "ES-GC",   # Las Palmas
            "ES-A",    # Alicante
            "ES-MA",   # Málaga
            "ES-HU",   # Huesca
            "ES-LE",   # León
            "ES-C",    # A Coruña
            "ES-O",    # Asturias
        ]
    },
    
    {
        "category_id": "gastronomia",
        "name": "Gastronomía y Vinos",
        "description": "Experiencias culinarias, catas de vinos, restaurantes, mercados y productos locales",
        "keywords": [
            "restaurante", "tapas", "vino", "bodega", "cata", "mercado",
            "gastronomía", "comida", "chef", "cocina", "producto local",
            "jamón", "queso", "mariscos", "pescado", "paella", "pintxos",
            "denominación origen", "estrella michelin", "tradicional",
            "bar", "taberna", "cerveza", "sidra"
        ],
        "ml_tags": [
            "gastronomy", "wine", "food", "restaurant", "local_cuisine",
            "culinary", "tasting", "market", "traditional_food", "michelin"
        ],
        "priority_provinces": [
            "ES-BI",   # Bizkaia (País Vasco)
            "ES-SS",   # Gipuzkoa
            "ES-LO",   # La Rioja
            "ES-V",    # Valencia
            "ES-PO",   # Pontevedra (Galicia)
            "ES-CA",   # Cádiz (Jerez)
            "ES-SE",   # Sevilla
            "ES-B",    # Barcelona
        ]
    },
    
    {
        "category_id": "aventura",
        "name": "Aventura y Deportes",
        "description": "Actividades deportivas, aventura, deportes acuáticos, escalada y experiencias adrenalínicas",
        "keywords": [
            "aventura", "deporte", "escalada", "surf", "buceo", "kayak",
            "parapente", "esquí", "snowboard", "ciclismo", "mountain bike",
            "running", "trail", "rafting", "windsurf", "kitesurf",
            "barranquismo", "espeleología", "paracaidismo", "puenting",
            "trekking", "alpinismo", "vela", "pesca"
        ],
        "ml_tags": [
            "adventure", "sports", "extreme", "water_sports", "climbing",
            "cycling", "skiing", "surfing", "diving", "outdoor_sports"
        ],
        "priority_provinces": [
            "ES-HU",   # Huesca (Pirineos)
            "ES-L",    # Lleida (Pirineos)
            "ES-TF",   # Tenerife
            "ES-GC",   # Las Palmas
            "ES-A",    # Alicante
            "ES-GI",   # Girona (Costa Brava)
            "ES-S",    # Cantabria
            "ES-O",    # Asturias
        ]
    },
    
    {
        "category_id": "ocio",
        "name": "Ocio y Entretenimiento",
        "description": "Actividades de ocio, vida nocturna, compras, espectáculos y entretenimiento familiar",
        "keywords": [
            "ocio", "entretenimiento", "espectáculo", "teatro", "concierto",
            "discoteca", "bar", "pub", "fiesta", "nocturna", "shopping",
            "compras", "centro comercial", "parque temático", "zoo",
            "acuario", "casino", "cine", "show", "musical", "flamenco",
            "familia", "niños", "diversión", "relax", "spa", "termal"
        ],
        "ml_tags": [
            "entertainment", "nightlife", "shopping", "family", "show",
            "leisure", "relaxation", "theme_park", "cinema", "concert"
        ],
        "priority_provinces": [
            "ES-M",    # Madrid
            "ES-B",    # Barcelona
            "ES-PM",   # Illes Balears
            "ES-MA",   # Málaga
            "ES-A",    # Alicante
            "ES-V",    # Valencia
            "ES-TF",   # Tenerife
            "ES-GC",   # Las Palmas
        ]
    }
]

async def connect_mongodb():
    """Connect to MongoDB with credential encoding"""
    # Load .env file
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(env_path)
    
    # Get MongoDB URI with proper encoding for special characters
    mongodb_uri = os.getenv("MONGODB_URI")
    if not mongodb_uri:
        raise ValueError("MONGODB_URI not found in .env file")
    
    # Encode credentials if they contain special characters
    if "://" in mongodb_uri and "@" in mongodb_uri:
        protocol_part, rest = mongodb_uri.split("://", 1)
        if "@" in rest:
            credentials_part, host_part = rest.rsplit("@", 1)
            if ":" in credentials_part:
                username, password = credentials_part.split(":", 1)
                username_encoded = quote_plus(username)
                password_encoded = quote_plus(password)
                mongodb_uri = f"{protocol_part}://{username_encoded}:{password_encoded}@{host_part}"
    
    print(f"[INFO] Connecting to MongoDB...")
    client = AsyncIOMotorClient(mongodb_uri, serverSelectionTimeoutMS=5000)
    
    # Test connection
    try:
        await client.admin.command('ping')
        print("[OK] MongoDB connection successful")
        return client
    except Exception as e:
        print(f"[ERROR] MongoDB connection failed: {e}")
        raise

async def create_category_collection(db):
    """Create categories collection with schema validation"""
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent))
    from schemas import MONGODB_SCHEMAS, MONGODB_INDEXES
    
    # Drop existing collection if exists
    try:
        await db.categories.drop()
        print("[INFO] Dropped existing categories collection")
    except:
        pass
    
    # Create collection with schema validation
    await db.create_collection(
        "categories",
        validator=MONGODB_SCHEMAS["categories"]
    )
    print("[OK] Created categories collection with validation")
    
    # Create indexes
    for index_def in MONGODB_INDEXES["categories"]:
        await db.categories.create_index(
            index_def["keys"],
            unique=index_def.get("unique", False)
        )
    print("[OK] Created category indexes")

async def load_categories(db):
    """Load all tourism categories"""
    print(f"[INFO] Loading {len(TOURISM_CATEGORIES)} tourism categories...")
    
    inserted_count = 0
    for category in TOURISM_CATEGORIES:
        try:
            await db.categories.insert_one(category)
            inserted_count += 1
            print(f"[OK] Loaded: {category['category_id']} - {category['name']}")
        except Exception as e:
            print(f"[ERROR] Failed to load {category['category_id']}: {e}")
    
    return inserted_count

async def verify_categories(db):
    """Verify loaded categories"""
    print("\n[INFO] Verifying categories...")
    
    total_count = await db.categories.count_documents({})
    print(f"[OK] Total categories in database: {total_count}")
    
    # Check each category
    for category_data in TOURISM_CATEGORIES:
        category = await db.categories.find_one({"category_id": category_data["category_id"]})
        if category:
            keyword_count = len(category.get("keywords", []))
            province_count = len(category.get("priority_provinces", []))
            print(f"[OK] {category['category_id']}: {keyword_count} keywords, {province_count} priority provinces")
        else:
            print(f"[ERROR] Category not found: {category_data['category_id']}")
    
    return total_count == len(TOURISM_CATEGORIES)

async def main():
    """Main function to load categories"""
    print("=== TUI Agent v3.0 - Category Taxonomy Loader ===\n")
    
    client = None
    try:
        # Connect to MongoDB
        client = await connect_mongodb()
        db = client.tui_agent
        
        # Create collection and load categories
        await create_category_collection(db)
        loaded_count = await load_categories(db)
        
        # Verify
        success = await verify_categories(db)
        
        print(f"\n=== CATEGORY LOADING RESULTS ===")
        print(f"[OK] Successfully loaded {loaded_count}/{len(TOURISM_CATEGORIES)} categories")
        print(f"[OK] Verification: {'PASSED' if success else 'FAILED'}")
        print(f"[OK] Categories: cultura, naturaleza, gastronomia, aventura, ocio")
        print(f"[OK] Total keywords: {sum(len(cat['keywords']) for cat in TOURISM_CATEGORIES)}")
        print(f"[OK] ML tags: {sum(len(cat['ml_tags']) for cat in TOURISM_CATEGORIES)}")
        
        return success
        
    except Exception as e:
        print(f"[ERROR] Category loading failed: {e}")
        return False
    finally:
        if client:
            client.close()

if __name__ == "__main__":
    asyncio.run(main())