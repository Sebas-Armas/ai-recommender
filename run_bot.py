#!/usr/bin/env python3
"""
Script para ejecutar el bot de Telegram
"""

import sys
import os

# Aadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from telegram_bot.main import main

if __name__ == "__main__":
    print(" Iniciando Agente Inteligente TUI...")
    print(" Bot de Telegram")
    print("-" * 50)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n Bot detenido por el usuario")
    except Exception as e:
        print(f" Error: {e}")
        sys.exit(1)