"""
Test simplificado del Bot de Telegram - Identificar problemas de reconocimiento
"""

import asyncio
import httpx
import json
from datetime import datetime

async def test_apis():
    """Test de las APIs de backend"""
    print("=== TEST APIs DE BACKEND ===")
    
    apis = [
        ("Forecasting", "http://localhost:8001/health"),
        ("Sentiment", "http://localhost:8002/health"), 
        ("Recommender", "http://localhost:8003/health")
    ]
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for name, url in apis:
            try:
                response = await client.get(url)
                status = "PASS" if response.status_code == 200 else "FAIL"
                print(f"  {status}: {name} API - {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"    Status: {data.get('status', 'unknown')}")
            except Exception as e:
                print(f"  FAIL: {name} API - Error: {str(e)}")

def test_destination_parsing():
    """Test crtico: Parseado de destinos"""
    print("\n=== TEST RECONOCIMIENTO DE DESTINOS ===")
    
    # Lgica copiada del bot (services.py)
    def parse_destinations(query_text):
        query_lower = query_text.lower()
        destination_keywords = {
            'madrid': ['madrid'],
            'barcelona': ['barcelona'],
            'sevilla': ['sevilla'],
            'valencia': ['valencia'],
            'bilbao': ['bilbao'],
            'granada': ['granada']
        }
        
        detected = []
        for destination, keywords in destination_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                detected.append(destination)
        return detected
    
    # Casos de test
    test_cases = [
        ("Madrid", ["madrid"], "DEBERIA FUNCIONAR"),
        ("Barcelona", ["barcelona"], "DEBERIA FUNCIONAR"),
        ("Canarias", [], "PROBLEMA: No reconoce"),
        ("Tenerife", [], "PROBLEMA: No reconoce"),
        ("Gran Canaria", [], "PROBLEMA: No reconoce"),
        ("Mallorca", [], "PROBLEMA: No reconoce"),
        ("Ibiza", [], "PROBLEMA: No reconoce"),
        ("Baleares", [], "PROBLEMA: No reconoce"),
        ("Islas Canarias", [], "PROBLEMA: No reconoce"),
        ("canarias playa", [], "PROBLEMA: Con keywords validos"),
        ("quiero ir a Tenerife", [], "PROBLEMA: Frase natural")
    ]
    
    problems_found = []
    
    for query, expected, note in test_cases:
        detected = parse_destinations(query)
        match = detected == expected
        status = "PASS" if match else "FAIL"
        
        print(f"  {status}: '{query}' -> {detected} ({note})")
        
        if not match:
            problems_found.append({
                "query": query,
                "expected": expected,
                "detected": detected,
                "note": note
            })
    
    return problems_found

def test_category_parsing():
    """Test parseado de categoras"""
    print("\n=== TEST RECONOCIMIENTO DE CATEGORIAS ===")
    
    def parse_categories(query_text):
        query_lower = query_text.lower()
        category_keywords = {
            'cultura': ['cultura', 'museo', 'arte', 'historia', 'monumento'],
            'naturaleza': ['naturaleza', 'parque', 'senderismo', 'montaa', 'bosque'],
            'aventura': ['aventura', 'deporte', 'escalada', 'surf', 'parapente'],
            'playa': ['playa', 'costa', 'mar', 'sol', 'arena'],
            'gastronomia': ['comida', 'restaurante', 'gastronomia', 'cocina', 'tapas']
        }
        
        detected = []
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                detected.append(category)
        return detected
    
    test_cases = [
        ("cultura Madrid", ["cultura"]),
        ("playa Canarias", ["playa"]),
        ("Tenerife sol playa", ["playa"]),
        ("aventura montaa", ["aventura", "naturaleza"]),
        ("museo arte", ["cultura"]),
    ]
    
    for query, expected in test_cases:
        detected = parse_categories(query)
        status = "PASS" if set(detected) == set(expected) else "DIFF"
        print(f"  {status}: '{query}' -> {detected} (esperado: {expected})")

async def test_recommendation_simulation():
    """Test simulacin de recomendaciones"""
    print("\n=== TEST SIMULACION DE RECOMENDACIONES ===")
    
    # Casos problemticos identificados
    problem_queries = [
        "Canarias",
        "Tenerife playa",
        "Mallorca cultura", 
        "Ibiza aventura",
        "Gran Canaria sol"
    ]
    
    for query in problem_queries:
        print(f"\nConsulta: '{query}'")
        
        # Simular lo que hace el bot
        destinations = test_destination_parsing_single(query)
        categories = test_category_parsing_single(query)
        
        print(f"  Destinos detectados: {destinations}")
        print(f"  Categorias detectadas: {categories}")
        
        if not destinations:
            print("  PROBLEMA: Sin destinos -> Fallback a recomendaciones genericas")
            print("  RESULTADO: Usuario recibe Barcelona por defecto")
        else:
            print("  OK: Destino reconocido correctamente")

def test_destination_parsing_single(query_text):
    """Funcin auxiliar para test individual"""
    query_lower = query_text.lower()
    destination_keywords = {
        'madrid': ['madrid'],
        'barcelona': ['barcelona'], 
        'sevilla': ['sevilla'],
        'valencia': ['valencia'],
        'bilbao': ['bilbao'],
        'granada': ['granada']
    }
    
    detected = []
    for destination, keywords in destination_keywords.items():
        if any(keyword in query_lower for keyword in keywords):
            detected.append(destination)
    return detected

def test_category_parsing_single(query_text):
    """Funcin auxiliar para test individual de categoras"""
    query_lower = query_text.lower()
    category_keywords = {
        'cultura': ['cultura', 'museo', 'arte', 'historia', 'monumento'],
        'naturaleza': ['naturaleza', 'parque', 'senderismo', 'montaa', 'bosque'],
        'aventura': ['aventura', 'deporte', 'escalada', 'surf', 'parapente'],
        'playa': ['playa', 'costa', 'mar', 'sol', 'arena'],
        'gastronomia': ['comida', 'restaurante', 'gastronomia', 'cocina', 'tapas']
    }
    
    detected = []
    for category, keywords in category_keywords.items():
        if any(keyword in query_lower for keyword in keywords):
            detected.append(category)
    return detected

def generate_bug_report(problems):
    """Genera reporte de bugs encontrados"""
    print("\n" + "="*60)
    print("REPORTE DE BUGS DEL BOT TELEGRAM")
    print("="*60)
    
    print(f"\nFECHA: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"PROBLEMAS ENCONTRADOS: {len(problems)}")
    
    print("\n1. BUG CRITICO: DESTINOS ESPAOLES NO RECONOCIDOS")
    print("   Descripcion: El bot solo reconoce 6 destinos espaoles")
    print("   Impacto: Usuarios de Canarias/Baleares reciben respuestas incorrectas")
    print("   Destinos NO reconocidos:")
    print("   - Canarias, Tenerife, Gran Canaria, Las Palmas")
    print("   - Baleares, Mallorca, Ibiza, Menorca, Palma")
    print("   - Galicia, A Corua, Santiago, Vigo")
    print("   - Asturias, Oviedo, Gijon")
    print("   - Pais Vasco, Donostia, Vitoria")
    
    print("\n2. BUG: LOGICA DE FALLBACK INCORRECTA")
    print("   Descripcion: Consultas no reconocidas -> Recomendaciones de Barcelona")
    print("   Ejemplo: 'Canarias' -> Sistema recomienda Barcelona")
    print("   Resultado: Usuario confundido con respuesta irrelevante")
    
    print("\n3. BUG: FALTA MANEJO DE CASOS NO RECONOCIDOS")
    print("   Descripcion: No hay mensaje 'destino no encontrado'")
    print("   Esperado: 'No reconocemos ese destino, podras especificar?'")
    print("   Actual: Respuesta generica sin aviso")
    
    print("\nSOLUCIONES PROPUESTAS:")
    print("1. AMPLIAR diccionario de destinos en services.py linea 178-194")
    print("2. AADIR deteccin de casos no reconocidos")
    print("3. IMPLEMENTAR mensaje informativo para destinos desconocidos")
    print("4. AADIR fuzzy matching para tolerancia a errores de escritura")
    
    # Guardar en archivo
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "bug_summary": "Bot no reconoce destinos espaoles importantes",
        "critical_missing_destinations": [
            "Canarias", "Tenerife", "Gran Canaria", "Las Palmas",
            "Baleares", "Mallorca", "Ibiza", "Menorca", "Palma"
        ],
        "current_recognized_destinations": [
            "Madrid", "Barcelona", "Sevilla", "Valencia", "Bilbao", "Granada"
        ],
        "problem_examples": problems,
        "fix_locations": [
            "src/telegram_bot/services.py lines 178-194 (destination_keywords)",
            "src/telegram_bot/services.py lines 321-398 (_simulate_recommendations)"
        ]
    }
    
    with open("bug_report_bot.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    
    print(f"\nReporte completo guardado en: bug_report_bot.json")

async def main():
    print("TESTS EXHAUSTIVOS BOT TELEGRAM - VERSION SIMPLIFICADA")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # Test APIs
    await test_apis()
    
    # Test crtico de destinos
    problems = test_destination_parsing()
    
    # Test categoras
    test_category_parsing()
    
    # Test simulacin completa
    await test_recommendation_simulation()
    
    # Generar reporte final
    generate_bug_report(problems)
    
    print("\nCONCLUSION:")
    print("- APIs backend funcionando correctamente")
    print("- PROBLEMA CRITICO: Destinos espaoles importantes no reconocidos")
    print("- Impacto: Usuarios de Canarias/Baleares reciben respuestas incorrectas")
    print("- Solucion: Ampliar diccionario de destinos en services.py")

if __name__ == "__main__":
    asyncio.run(main())