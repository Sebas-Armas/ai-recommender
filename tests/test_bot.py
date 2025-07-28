#!/usr/bin/env python3
"""
Script de prueba simplificado para el bot de Telegram
"""

import sys
import os
import asyncio
import logging
from telegram.ext import Application, CommandHandler

# Aadir el directorio src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from config.settings import settings

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def start_command(update, context):
    """Handler para comando /start"""
    await update.message.reply_text(
        " Hola! Soy el TUI Travel Agent Bot\n"
        " Bot funcionando correctamente\n"
        " Integracin con APIs exitosa\n\n"
        "Comandos disponibles:\n"
        " /start - Iniciar bot\n"
        " /help - Ayuda\n"
        " /test - Probar conexin APIs"
    )

async def help_command(update, context):
    """Handler para comando /help"""
    await update.message.reply_text(
        " TUI Travel Agent Bot - Ayuda\n\n"
        "Este bot conecta con:\n"
        "  Forecasting API (puerto 8001)\n"
        "  Sentiment API (puerto 8002)\n"
        "  Recommender API (puerto 8003)\n\n"
        "Pregntame sobre viajes y experiencias!"
    )

async def test_command(update, context):
    """Handler para comando /test"""
    import requests
    
    status_msg = " Probando conexiones APIs...\n\n"
    
    # Probar APIs
    apis = [
        (" Forecasting", "http://localhost:8001/health"),
        (" Sentiment", "http://localhost:8002/health"), 
        (" Recommender", "http://localhost:8003/health")
    ]
    
    for name, url in apis:
        try:
            response = requests.get(url, timeout=3)
            if response.status_code == 200:
                status_msg += f"{name}:  HEALTHY\n"
            else:
                status_msg += f"{name}:  ERROR {response.status_code}\n"
        except:
            status_msg += f"{name}:  NO RESPONDE\n"
    
    await update.message.reply_text(status_msg)

def main():
    """Funcin principal simplificada"""
    print(" Iniciando TUI Travel Agent Bot...")
    print(f" Token: {settings.TELEGRAM_BOT_TOKEN[:10]}...")
    
    # Crear application
    application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
    
    # Registrar handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("test", test_command))
    
    print(" Bot inicializado")
    print(" Iniciando polling...")
    
    # Ejecutar bot
    application.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()