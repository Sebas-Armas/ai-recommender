#!/usr/bin/env python3
"""
Script para ejecutar la API de Sentiment Analysis
"""

import sys
import os

# Aadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from sentiment_analysis.api import main

if __name__ == "__main__":
    print(" Iniciando API de Sentiment Analysis TUI...")
    print(" Puerto: 8002")
    print(" Documentacin: http://localhost:8002/docs")
    print("-" * 50)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n API detenida por el usuario")
    except Exception as e:
        print(f" Error: {e}")
        sys.exit(1)