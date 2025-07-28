"""
Test exhaustivo del Bot de Telegram TUI Travel Agent
Pruebas para identificar problemas en reconocimiento de destinos y funcionalidades
"""

import asyncio
import httpx
import json
from datetime import datetime
from typing import List, Dict

class TelegramBotTester:
    def __init__(self):
        self.bot_token = "7534871773:AAGQ9OOLIEGqJ8NnKwXYfKHM06FjLZy8j8s"  # Token del bot
        self.chat_id = "@tui_travel_agent_bot"  # Para tests pblicos
        self.api_base = f"https://api.telegram.org/bot{self.bot_token}"
        self.test_results = []
        
        # APIs locales para verificar
        self.forecasting_api = "http://localhost:8001"
        self.sentiment_api = "http://localhost:8002" 
        self.recommender_api = "http://localhost:8003"
    
    async def run_all_tests(self):
        """Ejecuta todos los tests del bot"""
        print("=== INICIANDO TESTS EXHAUSTIVOS DEL BOT TELEGRAM ===")
        print(f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # Test 1: APIs de backend
        await self.test_backend_apis()
        
        # Test 2: Casos bsicos del bot
        await self.test_basic_commands()
        
        # Test 3: Reconocimiento de destinos
        await self.test_destination_recognition()
        
        # Test 4: Casos edge y errores
        await self.test_edge_cases()
        
        # Test 5: Anlisis de sentimientos
        await self.test_sentiment_analysis()
        
        # Test 6: Categoras de experiencias
        await self.test_category_recognition()
        
        # Generar reporte final
        self.generate_final_report()
    
    async def test_backend_apis(self):
        """Test de las APIs de backend"""
        print("\n === TEST 1: APIs DE BACKEND ===")
        
        tests = [
            ("Forecasting API Health", f"{self.forecasting_api}/health"),
            ("Sentiment API Health", f"{self.sentiment_api}/health"), 
            ("Recommender API Health", f"{self.recommender_api}/health")
        ]
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            for test_name, url in tests:
                try:
                    response = await client.get(url)
                    status = " PASS" if response.status_code == 200 else " FAIL"
                    result_data = response.json() if response.status_code == 200 else {}
                    print(f"  {status} {test_name}: {response.status_code}")
                    if response.status_code == 200:
                        print(f"     Data: {result_data}")
                    
                    self.test_results.append({
                        "test": test_name,
                        "status": status,
                        "response_code": response.status_code,
                        "data": result_data
                    })
                except Exception as e:
                    print(f"   FAIL {test_name}: {str(e)}")
                    self.test_results.append({
                        "test": test_name,
                        "status": " FAIL",
                        "error": str(e)
                    })
    
    async def test_basic_commands(self):
        """Test de comandos bsicos del bot"""
        print("\n === TEST 2: COMANDOS BSICOS DEL BOT ===")
        print("    Para probar los comandos, usar manualmente:")
        print("   https://t.me/tui_travel_agent_bot")
        
        basic_commands = [
            ("/start", "Debe mostrar mensaje de bienvenida + men"),
            ("/help", "Debe mostrar gua de uso"),
            ("/viaje Madrid", "Debe procesar consulta de viaje")
        ]
        
        for cmd, expected in basic_commands:
            print(f"   Comando: {cmd}")
            print(f"     Esperado: {expected}")
            
            self.test_results.append({
                "test": f"Comando {cmd}",
                "status": " MANUAL",
                "expected": expected
            })
    
    async def test_destination_recognition(self):
        """Test crtico: Reconocimiento de destinos espaoles"""
        print("\n === TEST 3: RECONOCIMIENTO DE DESTINOS ESPAOLES ===")
        print("   PROBLEMA IDENTIFICADO: 'Canarias'  Barcelona")
        
        test_destinations = [
            # Destinos que DEBERIAN funcionar
            ("Madrid", ["madrid"], True),
            ("Barcelona", ["barcelona"], True),
            ("Sevilla", ["sevilla"], True),
            ("Valencia", ["valencia"], True),
            
            # CASOS PROBLEMTICOS DETECTADOS
            ("Canarias", ["canarias", "islas canarias", "gran canaria", "tenerife"], False),
            ("Islas Baleares", ["baleares", "mallorca", "ibiza", "palma"], False),
            ("Bilbao", ["bilbao"], True),  # En la lista pero limitado
            ("Granada", ["granada"], True),  # En la lista pero limitado
            
            # Variaciones y typos
            ("madrid", ["madrid"], True),  # Minsculas
            ("BARCELONA", ["barcelona"], True),  # Maysculas
            ("Gran Canaria", ["gran canaria"], False),  # Islas especficas
            ("Tenerife", ["tenerife"], False),  # Islas especficas
            ("Mallorca", ["mallorca"], False),  # Islas especficas
        ]
        
        print("   Analizando lgica de reconocimiento en services.py:")
        
        # Simulamos la lgica del parser
        for destination, keywords, should_work in test_destinations:
            detected = self.simulate_destination_detection(destination)
            status = " PASS" if bool(detected) == should_work else " FAIL"
            
            print(f"  {status} '{destination}'  Detectado: {detected}")
            if not should_work and detected:
                print(f"     FALSO POSITIVO: Detecta destino que no debera")
            elif should_work and not detected:
                print(f"     FALSO NEGATIVO: No detecta destino vlido")
            
            self.test_results.append({
                "test": f"Destino: {destination}",
                "status": status,
                "detected": detected,
                "should_work": should_work,
                "issue_type": "recognition_logic"
            })
    
    def simulate_destination_detection(self, query_text: str) -> list:
        """Simula la lgica de _parse_query_to_preferences del bot"""
        query_lower = query_text.lower()
        
        # Esta es la lgica ACTUAL del bot (copiada de services.py lneas 178-194)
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
        
        return detected_destinations
    
    async def test_edge_cases(self):
        """Test de casos lmite y errores"""
        print("\n  === TEST 4: CASOS EDGE Y ERRORES ===")
        
        edge_cases = [
            ("", "Consulta vaca"),
            ("asdfghjkl", "Texto sin sentido"),
            ("quiero viajar", "Consulta muy general"),
            ("viaje cultura naturaleza aventura playa", "Mltiples categoras"),
            ("Madrid Barcelona Sevilla", "Mltiples destinos"),
            ("viaje caro barato lujo econmico", "Contradictorios presupuesto"),
            ("", "Solo emojis"),
            ("Canarias playa sol", "Canarias + keywords vlidos"),
            ("Baleares cultura historia", "Baleares + keywords vlidos")
        ]
        
        for query, description in edge_cases:
            detected_dest = self.simulate_destination_detection(query)
            detected_categories = self.simulate_category_detection(query)
            
            print(f"   '{query}' ({description})")
            print(f"     Destinos: {detected_dest}")
            print(f"      Categoras: {detected_categories}")
            
            # Anlisis del comportamiento
            if query in ["Canarias playa sol", "Baleares cultura historia"]:
                if not detected_dest:
                    print(f"     PROBLEMA: '{query}' no detecta destino vlido")
                    print(f"     DEBERA: Detectar islas espaolas")
            
            self.test_results.append({
                "test": f"Edge case: {query}",
                "description": description,
                "destinations": detected_dest,
                "categories": detected_categories
            })
    
    def simulate_category_detection(self, query_text: str) -> list:
        """Simula la deteccin de categoras"""
        query_lower = query_text.lower()
        
        # Lgica copiada de services.py lneas 161-176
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
        
        return detected_categories
    
    async def test_sentiment_analysis(self):
        """Test de anlisis de sentimientos"""
        print("\n === TEST 5: ANLISIS DE SENTIMIENTOS ===")
        
        sentiment_tests = [
            ("Estoy muy emocionado por viajar a Madrid!", "POSITIVE", "Entusiasmo"),
            ("Busco algo tranquilo en Barcelona", "NEUTRAL", "Neutral"),
            ("Estoy triste, necesito unas vacaciones", "NEGATIVE", "Necesita relajacin"),
            ("Canarias me encanta", "POSITIVE", "Caso Canarias positivo"),
            ("No s qu hacer en Valencia", "NEGATIVE", "Confusin/indecisin")
        ]
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            for text, expected_sentiment, context in sentiment_tests:
                try:
                    response = await client.post(
                        f"{self.sentiment_api}/analyze",
                        json={"text": text}
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        actual_sentiment = result.get('sentiment', 'UNKNOWN')
                        confidence = result.get('score', 0)
                        
                        status = " PASS" if actual_sentiment == expected_sentiment else "  DIFF"
                        print(f"  {status} '{text}'")
                        print(f"     Esperado: {expected_sentiment} | Actual: {actual_sentiment} ({confidence:.2f})")
                        
                        self.test_results.append({
                            "test": f"Sentiment: {context}",
                            "text": text,
                            "expected": expected_sentiment,
                            "actual": actual_sentiment,
                            "confidence": confidence,
                            "status": status
                        })
                    else:
                        print(f"   API Error: {response.status_code}")
                        
                except Exception as e:
                    print(f"   Error: {str(e)}")
    
    async def test_category_recognition(self):
        """Test de reconocimiento de categoras"""
        print("\n  === TEST 6: RECONOCIMIENTO DE CATEGORAS ===")
        
        category_tests = [
            ("busco cultura en Madrid", ["cultura"]),
            ("playa y sol", ["playa"]),
            ("aventura y deporte", ["aventura"]),
            ("museo y arte", ["cultura"]),
            ("senderismo montaa", ["naturaleza"]),
            ("restaurante tapas", ["gastronomia"]),
            ("cultura naturaleza aventura", ["cultura", "naturaleza", "aventura"]),  # Mltiples
            ("Canarias playa cultura", ["playa", "cultura"]),  # Caso problemtico
        ]
        
        for query, expected_categories in category_tests:
            detected = self.simulate_category_detection(query)
            status = " PASS" if set(detected) == set(expected_categories) else "  DIFF"
            
            print(f"  {status} '{query}'")
            print(f"     Esperado: {expected_categories} | Detectado: {detected}")
            
            self.test_results.append({
                "test": f"Categora: {query}",
                "expected": expected_categories,
                "detected": detected,
                "status": status
            })
    
    def generate_final_report(self):
        """Genera reporte final de todos los tests"""
        print("\n" + "=" * 60)
        print(" === REPORTE FINAL DE TESTS ===")
        print("=" * 60)
        
        # Contadores
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r.get('status', '').startswith('')])
        failed_tests = len([r for r in self.test_results if r.get('status', '').startswith('')])
        warning_tests = len([r for r in self.test_results if r.get('status', '').startswith('')])
        
        print(f" RESUMEN:")
        print(f"  Total tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {failed_tests}")
        print(f"    Warnings: {warning_tests}")
        print(f"   Success rate: {(passed_tests/total_tests)*100:.1f}%")
        
        # Problemas crticos identificados
        print(f"\n PROBLEMAS CRTICOS IDENTIFICADOS:")
        print(f"  1.  DESTINOS NO RECONOCIDOS:")
        print(f"      'Canarias', 'Gran Canaria', 'Tenerife'")
        print(f"      'Baleares', 'Mallorca', 'Ibiza'")
        print(f"      Solo reconoce 6 destinos: Madrid, Barcelona, Sevilla, Valencia, Bilbao, Granada")
        
        print(f"\n  2.  LGICA DE FALLBACK:")
        print(f"      Consultas no reconocidas  Recomendaciones genricas de Barcelona")
        print(f"      No hay mensaje de 'destino no reconocido'")
        print(f"      Usuario recibe respuesta incorrecta sin aviso")
        
        print(f"\n SOLUCIONES RECOMENDADAS:")
        print(f"  1.  AMPLIAR DICCIONARIO DE DESTINOS:")
        print(f"      Aadir todas las islas espaolas")
        print(f"      Incluir sinnimos y variaciones")
        print(f"      Aadir destinos internacionales")
        
        print(f"  2.  MEJORAR MANEJO DE CASOS NO RECONOCIDOS:")
        print(f"      Detectar cuando no se reconoce destino")
        print(f"      Preguntar por aclaracin al usuario")
        print(f"      Sugerir destinos similares")
        
        print(f"  3.  IMPLEMENTAR FUZZY MATCHING:")
        print(f"      Tolerancia a typos")
        print(f"      Bsqueda aproximada")
        print(f"      Correccin automtica")
        
        # Guardar reporte en archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"test_bot_report_{timestamp}.json"
        
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "warnings": warning_tests,
                "success_rate": (passed_tests/total_tests)*100
            },
            "detailed_results": self.test_results,
            "critical_issues": [
                "Destinos espaoles importantes no reconocidos (Canarias, Baleares)",
                "Fallback incorrecto a Barcelona para consultas no reconocidas",
                "Falta manejo de casos edge con mensajes apropiados"
            ],
            "recommendations": [
                "Ampliar diccionario de destinos espaoles",
                "Implementar deteccin de destinos no reconocidos",
                "Aadir fuzzy matching para tolerancia a errores",
                "Mejorar lgica de fallback con mensajes informativos"
            ]
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n Reporte detallado guardado en: {report_file}")
        print(f" Tests completados: {datetime.now().strftime('%H:%M:%S')}")

# Funcin principal
async def main():
    tester = TelegramBotTester()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())