#!/usr/bin/env python3
"""
Script para ejecutar la API del Motor de Recomendaciones
"""

import sys
import os

# Aadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from recommender.api import main

if __name__ == "__main__":
    print(" Iniciando API del Motor de Recomendaciones TUI...")
    print(" Puerto: 8003")
    print(" Documentacin: http://localhost:8003/docs")
    print("-" * 50)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n API detenida por el usuario")
    except Exception as e:
        print(f" Error: {e}")
        sys.exit(1)