"""
Bot de Telegram para el Agente Inteligente TUI
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    filters, 
    ContextTypes
)
from telegram.constants import ParseMode

from config.settings import settings
from .handlers import (
    start_handler,
    help_handler,
    travel_query_handler,
    button_handler,
    general_message_handler
)
from .services import BotServices

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TUITravelBot:
    """Bot principal de Telegram para el Agente Inteligente TUI"""
    
    def __init__(self):
        self.application = None
        self.services = BotServices()
        
    async def initialize(self):
        """Inicializa el bot y sus servicios"""
        try:
            # Crear aplicacin de Telegram
            self.application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
            
            # Inicializar servicios
            await self.services.initialize()
            
            # Registrar handlers
            self._register_handlers()
            
            logger.info("Bot inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando bot: {e}")
            return False
    
    def _register_handlers(self):
        """Registra todos los handlers del bot"""
        
        # Comandos principales
        self.application.add_handler(CommandHandler("start", start_handler))
        self.application.add_handler(CommandHandler("help", help_handler))
        self.application.add_handler(CommandHandler("viaje", travel_query_handler))
        
        # Callback queries (botones)
        self.application.add_handler(CallbackQueryHandler(button_handler))
        
        # Mensajes de texto general
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, general_message_handler)
        )
        
        logger.info("Handlers registrados correctamente")
    
    async def start_polling(self):
        """Inicia el bot en modo polling"""
        if not self.application:
            await self.initialize()
            
        logger.info("Iniciando bot en modo polling...")
        await self.application.run_polling(drop_pending_updates=True)
    
    async def start_webhook(self, webhook_url: str):
        """Inicia el bot en modo webhook"""
        if not self.application:
            await self.initialize()
            
        logger.info(f"Configurando webhook: {webhook_url}")
        await self.application.run_webhook(
            listen="0.0.0.0",
            port=settings.API_PORT,
            webhook_url=webhook_url
        )

# Instancia global del bot
bot = TUITravelBot()

def main():
    """Funcin principal para ejecutar el bot"""
    try:
        # Configurar poltica de event loop para Windows
        if hasattr(asyncio, 'WindowsProactorEventLoopPolicy'):
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        # Crear aplicacin directamente sin instancia global
        application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
        
        # Crear servicios
        services = BotServices()
        
        # Registrar handlers
        application.add_handler(CommandHandler("start", start_handler))
        application.add_handler(CommandHandler("help", help_handler))
        application.add_handler(CommandHandler("viaje", travel_query_handler))
        application.add_handler(CallbackQueryHandler(button_handler))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, general_message_handler))
        
        logger.info("Bot inicializado correctamente")
        logger.info("Iniciando bot en modo polling...")
        
        # Ejecutar bot directamente
        application.run_polling(drop_pending_updates=True)
        
    except KeyboardInterrupt:
        logger.info("Bot detenido por el usuario")
    except Exception as e:
        logger.error(f"Error ejecutando bot: {e}")

if __name__ == "__main__":
    main()