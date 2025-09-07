"""
TUI Agent V5 Bot - Main entry point
Telegram bot with complete V5 integration
"""
import os
import sys
import asyncio
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.bot.v5_orchestrator import TUIAgentV5Orchestrator, create_v5_orchestrator
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('tui_agent_v5_bot.log')
    ]
)
logger = logging.getLogger(__name__)

# Global orchestrator instance
orchestrator: TUIAgentV5Orchestrator = None

class TUIAgentV5Bot:
    """TUI Agent V5 Telegram Bot with full V5 integration"""
    
    def __init__(self, token: str):
        self.token = token
        self.app = Application.builder().token(token).build()
        self.setup_handlers()
        logger.info("🤖 TUI Agent V5 Bot initialized")
    
    def setup_handlers(self):
        """Setup bot command and message handlers"""
        # Command handlers
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("status", self.status_command))
        self.app.add_handler(CommandHandler("test", self.test_command))
        
        # Callback query handler for buttons
        self.app.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Message handler for natural language processing
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        logger.info("✅ Bot handlers configured")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        logger.info(f"👤 User {user.id} ({user.username}) started bot")
        
        welcome_message = f"""
🌟 **¡Bienvenido a TUI Agent V5!** 🌟

¡Hola {user.first_name}! Soy tu asistente de viajes inteligente con capacidades avanzadas:

🤖 **Análisis ABSA:** Análisis de sentimiento por aspectos
📊 **Forecasting:** Predicciones turísticas con datos INE reales
🌤️ **Datos Meteorológicos:** Información del tiempo actualizada
🎭 **Eventos Culturales:** Eventos turísticos por provincia
🌍 **50+ Idiomas:** Detección y respuesta multiidioma

**¿Qué puedo hacer por ti?**
• Recomendaciones de viaje personalizadas
• Análisis de destinos turísticos
• Previsiones de demanda turística
• Información de eventos y clima

Escríbeme cualquier consulta sobre turismo en España. ¡Estoy aquí para ayudarte! 🚀
        """
        
        # Create inline keyboard
        keyboard = [
            [InlineKeyboardButton("🔍 Buscar destino", callback_data="search_destination")],
            [InlineKeyboardButton("📊 Ver estado V5", callback_data="system_status")],
            [InlineKeyboardButton("🌍 Cambiar idioma", callback_data="change_language")],
            [InlineKeyboardButton("ℹ️ Ayuda", callback_data="help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = """
🆘 **TUI Agent V5 - Guía de Uso**

**Comandos disponibles:**
• `/start` - Iniciar el bot y ver bienvenida
• `/help` - Mostrar esta ayuda
• `/status` - Ver estado del sistema V5
• `/test` - Probar componentes V5

**Consultas en lenguaje natural:**
• "Busco cultura en Madrid"
• "¿Qué tiempo hace en Barcelona?"
• "Eventos en Canarias este mes"
• "Recomendaciones para Valencia"

**Idiomas soportados:**
🇪🇸 Español, 🇺🇸 English, 🇫🇷 Français, 🇩🇪 Deutsch, 🇮🇹 Italiano
Y 45 idiomas más detectados automáticamente.

**Características V5:**
✅ Análisis ABSA (aspectos de sentimiento)
✅ Predicciones turísticas con IA
✅ Datos meteorológicos en tiempo real
✅ Eventos culturales españoles
✅ Sistema híbrido con fallbacks

¿Necesitas ayuda específica? ¡Pregúntame lo que sea!
        """
        
        await update.message.reply_text(help_message, parse_mode='Markdown')
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command - show V5 system status"""
        try:
            if not orchestrator:
                await update.message.reply_text("❌ Orchestrator no disponible")
                return
            
            status = await orchestrator.get_system_status()
            
            status_message = f"""
🔧 **Estado del Sistema TUI Agent V5**

**Orquestador:** {status['orchestrator']}
**Modo API:** {'✅ Activo' if status['api_mode'] else '❌ Inactivo'}
**Fallback Local:** {'✅ Disponible' if status['local_fallback'] else '❌ No disponible'}

**Componentes:**
🧠 ABSA Analyzer: {'✅' if status['components']['absa_analyzer'] else '❌'}
📈 Forecasting: {'✅' if status['components']['forecasting_engine'] else '❌'}
🌐 Multilingual: {'✅' if status['components']['multilingual_system'] else '❌'}
📊 Data Coordinator: {'✅' if status['components']['data_coordinator'] else '❌'}
🔗 API Endpoints: {'✅' if status['components']['api_endpoints'] else '❌'}

**Salud de la API:** {status.get('api_health', 'No verificada')}

**Última verificación:** {datetime.now().strftime('%H:%M:%S')}
            """
            
            await update.message.reply_text(status_message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            await update.message.reply_text(f"❌ Error obteniendo estado: {str(e)}")
    
    async def test_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /test command - test V5 components"""
        try:
            await update.message.reply_text("🧪 Iniciando pruebas V5...")
            
            if not orchestrator:
                await update.message.reply_text("❌ Orchestrator no disponible para pruebas")
                return
            
            # Test message processing
            test_message = "Busco cultura en Madrid"
            result = await orchestrator.process_user_message(test_message, str(update.effective_user.id))
            
            test_result = f"""
✅ **Prueba V5 Completada**

**Mensaje de prueba:** "{test_message}"
**Idioma detectado:** {result.get('language', 'No detectado')}
**Provincias encontradas:** {', '.join(result.get('provinces', []))}
**Sentimiento:** {result.get('sentiment', {}).get('sentiment', 'No analizado')}
**Tiempo de procesamiento:** {result.get('processing_time', 0):.2f}s

**Componentes utilizados:**
{', '.join([k for k, v in result.get('components_used', {}).items() if v])}

**Respuesta generada:**
{result.get('response', 'Sin respuesta')}
            """
            
            await update.message.reply_text(test_result, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in test command: {e}")
            await update.message.reply_text(f"❌ Error en prueba V5: {str(e)}")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "search_destination":
            await query.edit_message_text(
                "🔍 **Búsqueda de Destinos**\n\n"
                "Escribe el nombre de una provincia española para obtener información completa:\n"
                "• Madrid, Barcelona, Valencia, Sevilla...\n"
                "• Canarias, Mallorca, Ibiza...\n"
                "• También puedes preguntar por actividades específicas\n\n"
                "Ejemplo: 'Busco cultura en Andalucía'",
                parse_mode='Markdown'
            )
        
        elif query.data == "system_status":
            # Redirect to status command
            await self.status_command(update, context)
        
        elif query.data == "change_language":
            await query.edit_message_text(
                "🌍 **Idiomas Disponibles**\n\n"
                "TUI Agent V5 detecta automáticamente tu idioma y responde en consecuencia.\n\n"
                "**Idiomas principales soportados:**\n"
                "🇪🇸 Español\n🇺🇸 English\n🇫🇷 Français\n🇩🇪 Deutsch\n🇮🇹 Italiano\n\n"
                "Y 45 idiomas más. ¡Simplemente escribe en tu idioma preferido!",
                parse_mode='Markdown'
            )
        
        elif query.data == "help":
            await self.help_command(update, context)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle natural language messages"""
        user = update.effective_user
        message_text = update.message.text
        
        logger.info(f"👤 User {user.id}: {message_text}")
        
        # Show typing indicator
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        try:
            if not orchestrator:
                await update.message.reply_text(
                    "❌ Sistema no disponible. Usa /start para reiniciar."
                )
                return
            
            # Process message with V5 orchestrator
            result = await orchestrator.process_user_message(message_text, str(user.id))
            
            # Send response
            response_text = result.get('response', 'Lo siento, no pude procesar tu mensaje.')
            
            # Add processing info if in debug mode
            if result.get('processing_time', 0) > 2.0:
                response_text += f"\n\n⏱️ Procesado en {result.get('processing_time', 0):.1f}s"
            
            await update.message.reply_text(response_text)
            
        except Exception as e:
            logger.error(f"Error handling message from user {user.id}: {e}")
            await update.message.reply_text(
                "❌ Error procesando tu mensaje. Por favor, inténtalo de nuevo."
            )
    
    async def run(self):
        """Start the bot"""
        global orchestrator
        
        try:
            # Initialize V5 orchestrator
            logger.info("🚀 Initializing V5 orchestrator...")
            orchestrator = await create_v5_orchestrator()
            logger.info("✅ V5 orchestrator ready")
            
            # Start bot
            logger.info("🤖 Starting TUI Agent V5 Bot...")
            await self.app.initialize()
            await self.app.start()
            await self.app.updater.start_polling()
            
            logger.info("🎉 TUI Agent V5 Bot is running!")
            
            # Keep running
            await asyncio.Event().wait()
            
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        except Exception as e:
            logger.error(f"❌ Bot error: {e}")
        finally:
            # Cleanup
            if orchestrator:
                await orchestrator.shutdown()
            await self.app.stop()
            await self.app.shutdown()
            logger.info("🔒 Bot shutdown completed")

async def main():
    """Main function"""
    # Get Telegram token
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("❌ TELEGRAM_BOT_TOKEN not found in environment variables")
        return
    
    # Create and run bot
    bot = TUIAgentV5Bot(token)
    await bot.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Application interrupted by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)