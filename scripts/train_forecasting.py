#!/usr/bin/env python3
"""
Script para entrenar los modelos de forecasting
"""

import sys
import os

# Aadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from forecasting.train_model import main

if __name__ == "__main__":
    main()