"""
Bot principal de Telegram para TUI Travel Agent
Implementación basada en BotLogic.md v2.0
"""
import os
import logging
from typing import Optional
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

import sys
import os
# Añadir el directorio src al path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.bot.orchestrator import TUIBotOrchestrator
from src.bot.prompts import WELCOME_MESSAGE, HELP_MESSAGE

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Reducir logging de librerías externas
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('telegram').setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Cargar variables de entorno
load_dotenv()


class TUITelegramBot:
    """
    Bot principal de Telegram que integra el orquestador conversacional
    """
    
    def __init__(self):
        # Configuración del bot
        self.telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.telegram_token or self.telegram_token == "your_telegram_bot_token_here":
            raise ValueError(
                "❌ TELEGRAM_BOT_TOKEN no configurado correctamente.\n"
                "💡 Para configurar:\n"
                "   1. Obtener token real de @BotFather en Telegram\n"
                "   2. Editar archivo .env y reemplazar 'your_telegram_bot_token_here'\n"
                "   3. Re-ejecutar el bot"
            )
        
        # Inicializar orquestador
        self.orchestrator = TUIBotOrchestrator()
        
        # Configurar aplicación de Telegram
        self.application = Application.builder().token(self.telegram_token).build()
        
        # Registrar handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Registrar manejadores de comandos y mensajes"""
        
        # Comandos
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("clear", self.clear_command))
        
        # Mensajes de texto
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Manejo de errores
        self.application.add_error_handler(self.error_handler)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /start - Mensaje de bienvenida"""
        user_name = update.effective_user.first_name or "Viajero"
        personalized_welcome = f"¡Hola {user_name}! " + WELCOME_MESSAGE
        
        await update.message.reply_text(personalized_welcome)
        logger.info(f"Usuario {update.effective_user.id} inició conversación")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /help - Información de ayuda"""
        await update.message.reply_text(HELP_MESSAGE)
        logger.info(f"Usuario {update.effective_user.id} solicitó ayuda")
    
    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /clear - Limpiar historial de conversación"""
        user_id = str(update.effective_user.id)
        self.orchestrator.clear_chat_history(user_id)
        
        await update.message.reply_text(
            "✅ Historial de conversación limpiado. ¡Empecemos de nuevo!"
        )
        logger.info(f"Historial limpiado para usuario {user_id}")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Manejar mensajes de texto usando el orquestador conversacional
        """
        try:
            user_id = str(update.effective_user.id)
            user_message = update.message.text
            
            # Mostrar indicador de "escribiendo..."
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id, 
                action="typing"
            )
            
            # Procesar mensaje con el orquestador
            bot_response = self.orchestrator.handle_message(user_id, user_message)
            
            # Enviar respuesta (dividir si es muy larga)
            await self._send_long_message(update, bot_response)
            
        except Exception as e:
            logger.error(f"Error manejando mensaje: {e}")
            await update.message.reply_text(
                "Disculpa, ha ocurrido un error procesando tu mensaje. ¿Puedes intentarlo de nuevo?"
            )
    
    async def _send_long_message(self, update: Update, message: str, max_length: int = 4096):
        """
        Enviar mensaje largo dividiéndolo si es necesario (límite de Telegram)
        """
        if len(message) <= max_length:
            await update.message.reply_text(message)
        else:
            # Dividir mensaje en chunks
            chunks = []
            while message:
                if len(message) <= max_length:
                    chunks.append(message)
                    break
                
                # Buscar punto de corte natural (final de párrafo o frase)
                split_index = max_length
                for separator in ['\n\n', '\n', '. ', ', ']:
                    last_sep = message.rfind(separator, 0, max_length)
                    if last_sep > max_length * 0.8:  # No cortar muy al principio
                        split_index = last_sep + len(separator)
                        break
                
                chunks.append(message[:split_index])
                message = message[split_index:]
            
            # Enviar chunks
            for i, chunk in enumerate(chunks):
                await update.message.reply_text(chunk)
                if i < len(chunks) - 1:
                    # Pequeña pausa entre mensajes
                    await context.bot.send_chat_action(
                        chat_id=update.effective_chat.id, 
                        action="typing"
                    )
    
    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Manejar errores globales del bot"""
        logger.error(f"Error en bot: {context.error}")
        
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text(
                "Ha ocurrido un error técnico. Nuestro equipo ha sido notificado. "
                "Por favor, inténtalo de nuevo en unos momentos."
            )
    
    def run(self):
        """Ejecutar el bot"""
        logger.info("Iniciando TUI Travel Agent Bot...")
        logger.info(f"Chats activos: {self.orchestrator.get_chat_count()}")
        
        try:
            # Ejecutar bot
            self.application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )
        except KeyboardInterrupt:
            logger.info("Bot detenido por el usuario")
        except Exception as e:
            logger.error(f"Error ejecutando bot: {e}")
            raise


def main():
    """Función principal para ejecutar el bot"""
    try:
        bot = TUITelegramBot()
        bot.run()
    except Exception as e:
        logger.error(f"Error iniciando bot: {e}")
        exit(1)


if __name__ == "__main__":
    main()