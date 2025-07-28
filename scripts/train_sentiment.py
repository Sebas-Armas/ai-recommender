#!/usr/bin/env python3
"""
Script para entrenar/procesar anlisis de sentimientos
"""

import sys
import os

# Añadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from sentiment_analysis.train_sentiment import main

if __name__ == "__main__":
    main()