#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TUI Agent V5.0 - System Verification Script
Verifica que todos los componentes estén funcionando correctamente
"""

import sys
import os

# SOLUCION 1: Forzar UTF-8 en Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# SOLUCION 3: Safe print function
def safe_print(text):
    """Print text safely handling encoding issues"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Fallback: replace problematic characters
        safe_text = text.encode('ascii', 'replace').decode('ascii')
        print(safe_text)

def verify_environment():
    """Verificar que estamos en el entorno correcto"""
    print('1. ENVIRONMENT VERIFICATION:')
    print(f'   Python executable: {sys.executable}')
    print(f'   Virtual environment: {sys.prefix}')
    
    # Verificar que estamos en tui_hybrid
    if 'tui_hybrid' in sys.executable:
        print('   Status: [OK] CORRECT tui_hybrid environment')
        return True
    else:
        print('   Status: [WARNING] Not using tui_hybrid environment')
        return False

def verify_absa():
    """Verificar ABSA Analyzer"""
    print('\n2. ABSA ANALYZER VERIFICATION:')
    try:
        from absa_v5.hybrid_absa_analyzer import HybridABSAAnalyzer
        analyzer = HybridABSAAnalyzer()
        
        print(f'   Framework: {analyzer.framework}')
        print(f'   Model loaded: {analyzer.model_loaded}')
        
        # Test functionality
        test_result = analyzer.analyze_aspects(
            'La comida excelente, servicio lento', 
            ['comida', 'servicio']
        )
        print(f'   Test result: {test_result}')
        
        if analyzer.framework == 'pytorch':
            print('   Status: [OK] REAL ML ACTIVE')
            return True
        else:
            print('   Status: [WARNING] FALLBACK MODE')
            return False
            
    except Exception as e:
        print(f'   Status: ❌ ERROR - {e}')
        return False

def verify_forecasting():
    """Verificar Forecasting Engine"""
    print('\n3. FORECASTING VERIFICATION:')
    try:
        from forecasting_v5.hybrid_engine import TUIAgentForecastingEngine
        engine = TUIAgentForecastingEngine()
        
        # Test prediction
        result = engine.predict_demand('Madrid', 3)
        prediction = result.get('prediction', 'N/A')
        
        print(f'   Madrid prediction: {prediction}')
        print('   Status: [OK] FUNCTIONING')
        return True
        
    except Exception as e:
        print(f'   Status: [ERROR] {e}')
        return False

def verify_mongodb():
    """Verificar conexiones MongoDB - FIXED VERSION"""
    print('\n4. MONGODB VERIFICATION:')
    try:
        from database.mongodb_manager import MongoDBManager
        db = MongoDBManager()
        
        # FIXED: Usar 'is not None' en lugar de bool()
        if db.db is not None:
            collections = db.db.list_collection_names()
            print(f'   Collections: {len(collections)} active')
            
            # Verificar collections clave
            key_collections = ['places', 'provinces', 'weather', 'events', 'forecasting']
            for col in key_collections:
                try:
                    count = db.db[col].count_documents({})
                    print(f'   - {col}: {count:,} documents')
                except Exception as e:
                    print(f'   - {col}: [ERROR] {e}')
            
            print('   Status: [OK] MONGODB CONNECTED')
            return True
        else:
            print('   Status: [WARNING] FALLBACK MODE - MongoDB not available')
            return False
            
    except Exception as e:
        print(f'   Status: [ERROR] {e}')
        return False

def verify_external_data():
    """Verificar External Data Managers"""
    print('\n5. EXTERNAL DATA VERIFICATION:')
    success = True
    
    try:
        from external_data_v5.weather_manager import WeatherManager
        weather = WeatherManager()
        madrid_weather = weather.get_weather_score('Madrid')
        print(f'   Weather Manager - Madrid score: {madrid_weather}')
    except Exception as e:
        print(f'   Weather Manager: [ERROR] {e}')
        success = False
        
    try:
        from external_data_v5.events_manager import EventsManager
        events = EventsManager()
        madrid_events = events.get_events_by_province('Madrid')
        print(f'   Events Manager - Madrid events: {len(madrid_events)} found')
    except Exception as e:
        print(f'   Events Manager: [ERROR] {e}')
        success = False
    
    if success:
        print('   Status: [OK] EXTERNAL DATA FUNCTIONING')
    else:
        print('   Status: [WARNING] PARTIAL FUNCTIONALITY')
    
    return success

def main():
    """Ejecutar verificación completa del sistema"""
    print('=' * 60)
    print('TUI AGENT V5.0 - SYSTEM VERIFICATION')
    print('=' * 60)
    
    results = {
        'environment': verify_environment(),
        'absa': verify_absa(),
        'forecasting': verify_forecasting(),
        'mongodb': verify_mongodb(),
        'external_data': verify_external_data()
    }
    
    print('\n' + '=' * 60)
    print('VERIFICATION SUMMARY:')
    print('=' * 60)
    
    for component, status in results.items():
        status_icon = '[OK]' if status else '[WARNING]'
        print(f'   {component.title()}: {status_icon}')
    
    all_good = all(results.values())
    overall_status = 'FULLY OPERATIONAL' if all_good else 'PARTIAL FUNCTIONALITY'
    
    print(f'\nOVERALL SYSTEM STATUS: {overall_status}')
    
    if not results['environment']:
        print('\n[CRITICAL] Please ensure you are using tui_hybrid environment:')
        print('   .\\tui_hybrid\\Scripts\\Activate.ps1')
    
    return all_good

if __name__ == '__main__':
    main()