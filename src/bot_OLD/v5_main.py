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
from telegram.ext import Application, ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

# Change working directory to project root so relative paths work
project_root = os.path.join(os.path.dirname(__file__), '..', '..')
os.chdir(os.path.abspath(project_root))
print(f"🔧 Working directory changed to: {os.getcwd()}")

from src.bot.simplified_orchestrator import SimplifiedTUIOrchestrator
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

# Silenciar logs verbosos de httpx polling para mejor UX
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram.ext.Updater").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# Global simplified orchestrator instance
orchestrator: SimplifiedTUIOrchestrator = None

class TUIAgentV5Bot:
    """TUI Agent V5 Telegram Bot with full V5 integration"""
    
    def __init__(self, token: str):
        self.token = token
        # CONFIGURACIÓN OPTIMIZADA - TIMEOUTS REDUCIDOS
        self.app = (
            Application.builder()
            .token(token)
            .read_timeout(15)        # Reducido de 30s
            .write_timeout(15)       # Reducido de 30s
            .connect_timeout(10)     # Reducido de 30s
            .pool_timeout(10)        # Reducido de 30s
            .concurrent_updates(2)   # Procesamiento concurrente
            .build()
        )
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
🌟 **Welcome to TUI Agent V5!**

🤖 Your intelligent Spain travel assistant supporting 50+ languages

🔍 **Capabilities:**
• ABSA Analysis: Sentiment analysis by aspects
• Forecasting: Tourism predictions with real INE data  
• Weather Data: Updated meteorological information
• Cultural Events: Tourist events by province
• Multilingual: Auto-detection and response in your language

💬 **Write in any language - automatic detection supported**
🌍 English • Español • Français • Deutsch • Italiano • 45+ more

🚀 Send your tourism query about Spain
        """
        
        # Create inline keyboard
        keyboard = [
            [InlineKeyboardButton("🔍 Quick Examples", callback_data="examples")],
            [InlineKeyboardButton("🌍 Languages Info", callback_data="languages")], 
            [InlineKeyboardButton("ℹ️ Help & Guide", callback_data="help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='HTML')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = """
ℹ️ **TUI Agent V5 - User Guide**

**Available Commands:**
• `/start` - Show welcome message
• `/help` - Display this guide
• `/status` - View system status
• `/test` - Test V5 components

**Natural Language Queries:**
• "I want culture in Madrid"
• "What's the weather like in Barcelona?"
• "Events in Canary Islands this month"
• "Recommendations for Valencia"

**Supported Languages:**
🇺🇸 English • 🇪🇸 Español • 🇫🇷 Français • 🇩🇪 Deutsch • 🇮🇹 Italiano
And 45+ more languages detected automatically.

**V5 Features:**
✅ ABSA Analysis (sentiment by aspects)
✅ Tourism predictions with AI
✅ Real-time weather data
✅ Spanish cultural events
✅ Hybrid system with fallbacks

Need specific help? Just ask me anything!
        """
        
        await update.message.reply_text(help_message, parse_mode='HTML')
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command - show V5 system status"""
        try:
            if not orchestrator:
                await update.message.reply_text("❌ Orchestrator no disponible")
                return
            
            # SimplifiedOrchestrator status check
            components_status = {
                'MongoDB': orchestrator.db_manager is not None,
                'Forecasting': orchestrator.forecasting_engine is not None,
                'Weather': orchestrator.weather_manager is not None,
                'Events': orchestrator.events_manager is not None,
                'Multilingual': orchestrator.llm_multilingual is not None
            }
            
            status_message = f"""
🔧 **Estado del Sistema SimplifiedTUIOrchestrator**

**Orquestador:** ✅ SimplifiedTUIOrchestrator Activo
**Arquitectura:** ✅ Refactorizada - Simple y Potente

**Componentes Core:**
🗄️ MongoDB Manager: {'✅' if components_status['MongoDB'] else '❌'}
📈 Prophet Forecasting: {'✅' if components_status['Forecasting'] else '❌'}  
🌤️ Weather Manager: {'✅' if components_status['Weather'] else '❌'}
🎭 Events Manager: {'✅' if components_status['Events'] else '❌'}
🌐 LLM Multilingual: {'✅' if components_status['Multilingual'] else '❌'}

**Ventajas del Nuevo Sistema:**
✅ 80% menos código vs anterior
✅ Sin filtrado excesivo - Datos reales
✅ Groq inteligente para respuestas naturales
✅ 12+ provincias analizables vs 5 anterior

**Última verificación:** {datetime.now().strftime('%H:%M:%S')}
            """
            
            await update.message.reply_text(status_message, parse_mode='HTML')
            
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
            import time
            start_time = time.time()
            response = await orchestrator.process_query(test_message)
            processing_time = time.time() - start_time
            
            test_result = f"""
✅ **Prueba SimplifiedOrchestrator Completada**

**Mensaje de prueba:** "{test_message}"
**Tiempo de procesamiento:** {processing_time:.2f}s
**Sistema:** SimplifiedTUIOrchestrator

**Respuesta generada:**
{response[:200]}...
            """
            
            await update.message.reply_text(test_result, parse_mode='HTML')
            
        except Exception as e:
            logger.error(f"Error in test command: {e}")
            await update.message.reply_text(f"❌ Error en prueba V5: {str(e)}")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "examples":
            # Add back button
            back_keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]
            back_markup = InlineKeyboardMarkup(back_keyboard)
            
            await query.edit_message_text(
                "🔍 **Try these examples:**\n\n"
                "🏛️ Culture: \"I want museums and art in Madrid\"\n"
                "🏖️ Beach: \"Best beaches in Valencia for July\"\n"  
                "🌤️ Weather: \"Places with good weather in April\"\n"
                "🎭 Events: \"Festivals in Barcelona this month\"\n"
                "🍷 Food: \"Best tapas bars in Sevilla\"\n\n"
                "💬 Type naturally - automatic language detection",
                reply_markup=back_markup,
                parse_mode='HTML'
            )
        
        elif query.data == "back_to_menu":
            # Return to main menu
            welcome_message = f"""
🌟 **Welcome to TUI Agent V5!**

🤖 Your intelligent Spain travel assistant supporting 50+ languages

🔍 **Capabilities:**
• ABSA Analysis: Sentiment analysis by aspects
• Forecasting: Tourism predictions with real INE data  
• Weather Data: Updated meteorological information
• Cultural Events: Tourist events by province
• Multilingual: Auto-detection and response in your language

💬 **Write in any language - automatic detection supported**
🌍 English • Español • Français • Deutsch • Italiano • 45+ more

🚀 Send your tourism query about Spain
            """
            
            # Create inline keyboard
            keyboard = [
                [InlineKeyboardButton("🔍 Quick Examples", callback_data="examples")],
                [InlineKeyboardButton("🌍 Languages Info", callback_data="languages")], 
                [InlineKeyboardButton("ℹ️ Help & Guide", callback_data="help")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                welcome_message, 
                reply_markup=reply_markup, 
                parse_mode='HTML'
            )
        
        elif query.data == "system_status":
            # Redirect to status command
            await self.status_command(update, context)
        
        elif query.data == "languages":
            # Add back button
            back_keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]
            back_markup = InlineKeyboardMarkup(back_keyboard)
            
            await query.edit_message_text(
                "🌍 **Multilingual Support**\n\n"
                "💬 Write in ANY language - 50+ supported:\n"
                "🇺🇸 English • 🇪🇸 Español • 🇫🇷 Français • 🇩🇪 Deutsch • 🇮🇹 Italiano\n\n"
                "✨ Automatic language detection and response\n\n"
                "🚀 No configuration needed - direct query processing",
                reply_markup=back_markup,
                parse_mode='HTML'
            )
        
        elif query.data == "help":
            # Add back button
            back_keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]
            back_markup = InlineKeyboardMarkup(back_keyboard)
            
            help_message = """
ℹ️ **TUI Agent V5 - User Guide**

**Available Commands:**
• `/start` - Show welcome message
• `/help` - Display this guide
• `/status` - View system status
• `/test` - Test V5 components

**Natural Language Queries:**
• "I want culture in Madrid"
• "What's the weather like in Barcelona?"
• "Events in Canary Islands this month"
• "Recommendations for Valencia"

**Supported Languages:**
🇺🇸 English • 🇪🇸 Español • 🇫🇷 Français • 🇩🇪 Deutsch • 🇮🇹 Italiano
And 45+ more languages detected automatically.

**V5 Features:**
✅ ABSA Analysis (sentiment by aspects)
✅ Tourism predictions with AI
✅ Real-time weather data
✅ Spanish cultural events
✅ Hybrid system with fallbacks

📝 Simply write your travel query in any language.
            """
            
            await query.edit_message_text(
                help_message, 
                reply_markup=back_markup,
                parse_mode='HTML'
            )
    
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
            
            # Process message with SimplifiedOrchestrator
            import time
            start_time = time.time()
            response_text = await orchestrator.process_query(message_text)
            processing_time = time.time() - start_time
            
            # Add processing info if in debug mode
            if processing_time > 2.0:
                response_text += f"\n\n⏱️ Procesado en {processing_time:.1f}s"
            
            # ⚠️ EMERGENCY FIX: Disable HTML parsing to prevent crashes
            await update.message.reply_text(response_text)
            
        except Exception as e:
            logger.error(f"Error handling message from user {user.id}: {e}")
            await update.message.reply_text(
                "❌ Error procesando tu mensaje. Por favor, inténtalo de nuevo."
            )
    
    async def run(self):
        """Start the bot - OFFICIAL PATTERN"""
        global orchestrator
        
        try:
            # Initialize orchestrator BEFORE running bot
            logger.info("🚀 Initializing Simplified orchestrator...")
            orchestrator = SimplifiedTUIOrchestrator()
            await orchestrator.initialize()
            logger.info("✅ Simplified orchestrator ready")
            
            # Start bot using OFFICIAL PATTERN + PERFORMANCE TIMING
            logger.info("🤖 Starting TUI Agent V5 Bot...")
            
            # MEASURE TELEGRAM PERFORMANCE
            import time
            
            start_time = time.time()
            await self.app.initialize()
            init_time = time.time() - start_time
            logger.info(f"⏱️ Telegram initialize: {init_time:.2f}s")
            
            start_time = time.time() 
            await self.app.start()
            start_time_elapsed = time.time() - start_time
            logger.info(f"⏱️ Telegram start: {start_time_elapsed:.2f}s")
            
            start_time = time.time()
            await self.app.updater.start_polling(drop_pending_updates=True)
            polling_time = time.time() - start_time
            logger.info(f"⏱️ Telegram polling: {polling_time:.2f}s")
            
            total_telegram_time = init_time + start_time_elapsed + polling_time
            logger.info(f"🎯 Total Telegram startup: {total_telegram_time:.2f}s")
            
            # Keep running
            try:
                import asyncio
                await asyncio.Future()  # Run forever until interrupted
            except KeyboardInterrupt:
                pass
                
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        except Exception as e:
            logger.error(f"❌ Bot error: {e}")
        finally:
            # Cleanup
            try:
                if hasattr(self.app, 'updater'):
                    await self.app.updater.stop()
                await self.app.stop()
                await self.app.shutdown()
                if orchestrator:
                    await orchestrator.shutdown()
            except Exception as cleanup_error:
                logger.error(f"⚠️ Cleanup error: {cleanup_error}")
            logger.info("🔒 Bot shutdown completed")

async def main():
    """Main function - OFFICIAL ASYNC PATTERN"""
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
        import asyncio
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Application interrupted by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)