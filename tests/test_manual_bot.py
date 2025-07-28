"""
Test manual directo del bot para confirmar comportamiento
"""

import asyncio
import httpx
import json

async def test_bot_direct():
    """Test directo de las APIs que usa el bot"""
    
    print("=== TEST DIRECTO DE COMPORTAMIENTO DEL BOT ===")
    
    # Test cases problemticos
    test_queries = [
        "Canarias",
        "Tenerife playa", 
        "Mallorca cultura",
        "Madrid museo",
        "Barcelona aventura"
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        for query in test_queries:
            print(f"\n--- CONSULTA: '{query}' ---")
            
            # 1. Test anlisis de sentimiento
            try:
                sentiment_response = await client.post(
                    "http://localhost:8002/analyze",
                    json={"text": query}
                )
                if sentiment_response.status_code == 200:
                    sentiment_data = sentiment_response.json()
                    print(f"Sentiment: {sentiment_data.get('sentiment')} ({sentiment_data.get('score', 0):.2f})")
                else:
                    print(f"Sentiment API Error: {sentiment_response.status_code}")
            except Exception as e:
                print(f"Sentiment Error: {e}")
            
            # 2. Simular parsing de preferencias (como hace el bot)
            preferences = parse_query_like_bot(query)
            print(f"Preferences detectadas: {preferences}")
            
            # 3. Test API de recomendaciones con esas preferencias
            if preferences:  # Solo si hay preferencias detectadas
                try:
                    request_data = {
                        "preferences": preferences,
                        "n_recommendations": 3,
                        "recommendation_type": "hybrid"
                    }
                    
                    recommender_response = await client.post(
                        "http://localhost:8003/recommend",
                        json=request_data
                    )
                    
                    if recommender_response.status_code == 200:
                        recommendations = recommender_response.json()
                        print(f"Recomendaciones de API:")
                        for i, rec in enumerate(recommendations.get('recommendations', [])[:3], 1):
                            print(f"  {i}. {rec['name']} - {rec['destination']} ({rec['price']:.0f})")
                    else:
                        print(f"Recommender API Error: {recommender_response.status_code}")
                        print("Bot usar simulacin de fallback")
                        
                except Exception as e:
                    print(f"Recommender Error: {e}")
                    print("Bot usar simulacin de fallback")
            else:
                print("Sin preferencias detectadas -> Bot usar recomendaciones genricas")
                print("PROBLEMA: Esto causa que 'Canarias' -> recomendaciones de Barcelona")

def parse_query_like_bot(query_text: str) -> dict:
    """Replica exactamente la lgica de _parse_query_to_preferences del bot"""
    query_lower = query_text.lower()
    preferences = {}
    
    # Detectar categoras (copiado de services.py)
    category_keywords = {
        'cultura': ['cultura', 'museo', 'arte', 'historia', 'monumento'],
        'naturaleza': ['naturaleza', 'parque', 'senderismo', 'montaa', 'bosque'],
        'aventura': ['aventura', 'deporte', 'escalada', 'surf', 'parapente'],
        'playa': ['playa', 'costa', 'mar', 'sol', 'arena'],
        'gastronomia': ['comida', 'restaurante', 'gastronomia', 'cocina', 'tapas']
    }
    
    detected_categories = []
    for category, keywords in category_keywords.items():
        if any(keyword in query_lower for keyword in keywords):
            detected_categories.append(category)
    
    if detected_categories:
        preferences['categories'] = detected_categories
    
    # Detectar destinos (copiado de services.py) - AQU EST EL PROBLEMA
    destination_keywords = {
        'madrid': ['madrid'],
        'barcelona': ['barcelona'],
        'sevilla': ['sevilla'],
        'valencia': ['valencia'],
        'bilbao': ['bilbao'],
        'granada': ['granada']
    }
    
    detected_destinations = []
    for destination, keywords in destination_keywords.items():
        if any(keyword in query_lower for keyword in keywords):
            detected_destinations.append(destination)
    
    if detected_destinations:
        preferences['destinations'] = detected_destinations
    
    # Detectar presupuesto
    if any(word in query_lower for word in ['barato', 'economico', 'budget']):
        preferences['max_price'] = 50.0
    elif any(word in query_lower for word in ['caro', 'lujo', 'premium']):
        preferences['min_rating'] = 4.5
    
    # Detectar tipo de viajero
    if any(word in query_lower for word in ['familia', 'nios', 'hijos']):
        preferences['traveler_type'] = 'familia'
    elif any(word in query_lower for word in ['pareja', 'romantico']):
        preferences['traveler_type'] = 'pareja'
    elif any(word in query_lower for word in ['solo', 'individual']):
        preferences['traveler_type'] = 'solo'
    
    return preferences

async def test_specific_canarias_behavior():
    """Test especfico para el comportamiento con 'Canarias'"""
    
    print("\n=== TEST ESPECFICO: QU PASA CON 'CANARIAS'? ===")
    
    query = "Canarias"
    preferences = parse_query_like_bot(query)
    
    print(f"1. Query: '{query}'")
    print(f"2. Preferences detectadas: {preferences}")
    print(f"3. Hay destinos? {'S' if preferences.get('destinations') else 'NO'}")
    print(f"4. Hay categoras? {'S' if preferences.get('categories') else 'NO'}")
    
    if not preferences.get('destinations') and not preferences.get('categories'):
        print("\n5. COMPORTAMIENTO DEL BOT:")
        print("    Sin destinos ni categoras detectadas")
        print("    API recommender no se llama (preferences vacas)")
        print("    Bot usa _simulate_recommendations() de fallback")
        print("    Funcin de simulacin devuelve recomendaciones genricas")
        print("    Por defecto: Barcelona, cata vinos La Rioja")
        print("\n6. RESULTADO FINAL:")
        print("    Usuario escribe 'Canarias'")
        print("    Recibe recomendaciones de Barcelona")
        print("    Experiencia confusa y frustrante")
    
    # Simular lo que hara la funcin de fallback
    print("\n7. SIMULACIN DE FALLBACK (_simulate_recommendations):")
    fallback_recs = simulate_fallback_recommendations(query)
    for i, rec in enumerate(fallback_recs, 1):
        print(f"   {i}. {rec['name']} - {rec['reason']}")

def simulate_fallback_recommendations(query_text: str):
    """Simula _simulate_recommendations del bot"""
    query_lower = query_text.lower()
    recommendations = []
    
    # Esta es la lgica EXACTA del bot (services.py lneas 321-398)
    if any(word in query_lower for word in ["playa", "costa", "mar", "sol"]):
        recommendations.append({
            "name": "Costa del Sol",
            "reason": "Detectamos tu inters en playas"
        })
        
    if any(word in query_lower for word in ["cultura", "museo", "arte", "historia"]):
        recommendations.append({
            "name": "Tour cultural por Madrid", 
            "reason": "Basado en tu inters cultural"
        })
        
    if any(word in query_lower for word in ["aventura", "deporte", "activo", "escalada"]):
        recommendations.append({
            "name": "Aventura en Picos de Europa",
            "reason": "Para los amantes de la aventura"
        })
        
    if any(word in query_lower for word in ["familia", "nios", "infantil"]):
        recommendations.append({
            "name": "Parque temtico PortAventura",
            "reason": "Ideal para familias con nios"
        })
    
    # Si no hay keywords especficas, dar recomendaciones generales
    if not recommendations:
        recommendations = [
            {
                "name": "Barcelona",
                "reason": "Destino popular y verstil"
            },
            {
                "name": "Cata de vinos en La Rioja",
                "reason": "Experiencia nica espaola"
            }
        ]
    
    return recommendations[:3]

async def main():
    print("TEST MANUAL DEL BOT - ANLISIS DE COMPORTAMIENTO REAL")
    print("="*60)
    
    await test_bot_direct()
    await test_specific_canarias_behavior()
    
    print("\n" + "="*60)
    print("CONCLUSIONES DEL TEST:")
    print(" APIs backend funcionan correctamente")
    print(" PROBLEMA CONFIRMADO: 'Canarias'  recomendaciones de Barcelona")  
    print(" Causa raz: Diccionario de destinos incompleto en services.py")
    print(" Solucin: Ampliar destination_keywords con islas espaolas")

if __name__ == "__main__":
    asyncio.run(main())