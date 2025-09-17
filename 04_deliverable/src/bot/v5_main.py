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
from src.bot.llm_nlp_parser import LLMNLPParser
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging - V2 CLEAN (eliminar spam HTTP/Telegram)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('tui_agent_v5_bot.log')
    ]
)

# 🚨 CRÍTICO: Silenciar log spam HTTP/Telegram para developer UX
logging.getLogger("httpx").setLevel(logging.WARNING)           # Solo HTTP errors
logging.getLogger("telegram").setLevel(logging.ERROR)          # Solo Telegram errors
logging.getLogger("telegram.ext").setLevel(logging.ERROR)      # Solo Telegram ext errors
logging.getLogger("telegram.ext.Updater").setLevel(logging.ERROR)  # Silenciar polling spam
logging.getLogger("urllib3").setLevel(logging.WARNING)         # Solo HTTP connection errors

# Mantener logs útiles para debugging
logging.getLogger("src.bot.llm_nlp_parser").setLevel(logging.INFO)      # LLM metrics importantes
logging.getLogger("AntiSaturationEngineV3").setLevel(logging.DEBUG)       # DEBUG para troubleshooting
logging.getLogger("forecasting_v5.anti_saturation_engine_v3").setLevel(logging.DEBUG)  # DEBUG detallado
logging.getLogger("src.bot.v5_main").setLevel(logging.INFO)             # Bot eventos importantes

logger = logging.getLogger(__name__)
logger.info("🔧 Logging configurado - DEBUG Anti-Saturación activado")

# Global orchestrator instance
orchestrator: TUIAgentV5Orchestrator = None

class TUIAgentV5Bot:
    """TUI Agent V5 Telegram Bot with full V5 integration + LLM NLP Parser"""

    def __init__(self, token: str, groq_api_key: str):
        self.token = token
        self.groq_api_key = groq_api_key
        self.app = Application.builder().token(token).build()

        # Initialize LLM NLP Parser
        self.llm_parser = LLMNLPParser(groq_api_key)

        self.setup_handlers()
        logger.info("🤖 TUI Agent V5 Bot initialized with LLM NLP Parser")
    
    def setup_handlers(self):
        """Setup bot command and message handlers"""
        # Command handlers
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("status", self.status_command))
        self.app.add_handler(CommandHandler("test", self.test_command))

        # V3.0 specific commands
        self.app.add_handler(CommandHandler("scenarios", self.scenarios_command))
        self.app.add_handler(CommandHandler("cultural", self.cultural_command))
        self.app.add_handler(CommandHandler("gastronomico", self.gastronomico_command))
        self.app.add_handler(CommandHandler("naturaleza", self.naturaleza_command))
        self.app.add_handler(CommandHandler("templado", self.templado_command))
        
        # Callback query handler for buttons
        self.app.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Message handler for natural language processing
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        logger.info("✅ Bot handlers configured")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command with old bot UX structure"""
        user = update.effective_user
        logger.info(f"👤 User {user.id} ({user.username}) started bot")

        welcome_message = f"""
🌟 **Welcome to TUI Agent V5!**

🤖 Your intelligent Spain travel assistant supporting 50+ languages

🔍 **Capabilities:**
• ABSA Analysis: Sentiment analysis by aspects
• Anti-Saturation Engine: AI-powered tourism predictions with INE data
• Weather Data: Updated meteorological information
• Cultural Events: Tourist events by province
• Multilingual: Auto-detection and response in your language

💬 **Write in any language - automatic detection supported**
🌍 English • Español • Français • Deutsch • Italiano • 45+ more

🚀 Send your tourism query about Spain
        """
        
        # Create inline keyboard - Old bot style
        keyboard = [
            [InlineKeyboardButton("🔍 Quick Examples", callback_data="examples")],
            [InlineKeyboardButton("🌍 Languages Info", callback_data="languages")],
            [InlineKeyboardButton("ℹ️ Help & Guide", callback_data="help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='HTML')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command - old bot style"""
        help_message = """
ℹ️ **TUI Agent V5 - User Guide**

**Available Commands:**
• `/start` - Show welcome message
• `/help` - Display this guide
• `/status` - View system status
• `/test` - Test V5 components
• `/scenarios` - View 12 scenarios V3.0 available
• `/cultural` - Cultural destinations less crowded
• `/gastronomico` - Madrid gastronomic
• `/naturaleza` - Nature destinations
• `/templado` - Temperate climate destinations

**Natural Language Queries (V3.0 Scenarios):**
• "Cultural destinations less crowded" (Scenario I)
• "Madrid gastronomic" (Scenario J)
• "Nature destinations" (Scenario I)
• "Temperate climate places" (Scenario E)
• "Best destinations July" (Scenario C)
• "Sevilla cultural" (Scenario J)
• "Nature temperate July" (Scenario K)

**Supported Parameters:**
• **Experiences:** cultural, gastronomic, nature, sports, shopping
• **Climates:** templado, calor, fresco
• **Provinces:** Any single Spanish province
• **Months:** Any single month name

**Supported Languages:**
🇺🇸 English • 🇪🇸 Español • 🇫🇷 Français • 🇩🇪 Deutsch • 🇮🇹 Italiano
And 45+ more languages detected automatically.

**V5 Features:**
✅ Anti-Saturation Engine V3.0 (12 scenarios A-L)
✅ ABSA Analysis (sentiment by aspects)
✅ Tourism predictions with INE data
✅ Real-time weather scoring
✅ Cultural events integration

Write ONE experience + ONE location for best results!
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
        """Handle button callbacks - old bot style with Back navigation"""
        query = update.callback_query
        await query.answer()

        if query.data == "examples":
            # Add back button
            back_keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]
            back_markup = InlineKeyboardMarkup(back_keyboard)

            await query.edit_message_text(
                "🔍 **Try these examples (V3.0 Scenarios):**\n\n"
                "🏦 **Cultural:** \"Cultural destinations less crowded\"\n"
                "🍷 **Gastronomic:** \"Madrid gastronomic\"\n"
                "🌳 **Nature:** \"Nature destinations\"\n"
                "🌤️ **Climate:** \"Temperate climate places\"\n"
                "📅 **Monthly:** \"Best destinations July\"\n"
                "🎯 **Combined:** \"Sevilla cultural\" or \"Nature temperate July\"\n\n"
                "ℹ️ **Supported:** cultural, gastronomic, nature, sports, shopping\n"
                "ℹ️ **Climates:** templado, calor, fresco\n\n"
                "💬 Type naturally - automatic language detection",
                reply_markup=back_markup,
                parse_mode='HTML'
            )

        elif query.data == "back_to_menu":
            # Return to main menu - old bot style
            welcome_message = """
🌟 **Welcome to TUI Agent V5!**

🤖 Your intelligent Spain travel assistant supporting 50+ languages

🔍 **Capabilities:**
• ABSA Analysis: Sentiment analysis by aspects
• Anti-Saturation Engine: AI-powered tourism predictions with INE data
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
• `/scenarios` - View 12 scenarios V3.0 available
• `/cultural` - Cultural destinations less crowded
• `/gastronomico` - Madrid gastronomic
• `/naturaleza` - Nature destinations
• `/templado` - Temperate climate destinations

**Natural Language Queries (V3.0 Scenarios):**
• "Cultural destinations less crowded" (Scenario I)
• "Madrid gastronomic" (Scenario J)
• "Nature destinations" (Scenario I)
• "Temperate climate places" (Scenario E)
• "Best destinations July" (Scenario C)
• "Sevilla cultural" (Scenario J)
• "Nature temperate July" (Scenario K)

**Supported Parameters:**
• **Experiences:** cultural, gastronomic, nature, sports, shopping
• **Climates:** templado, calor, fresco
• **Provinces:** Any single Spanish province
• **Months:** Any single month name

**Supported Languages:**
🇺🇸 English • 🇪🇸 Español • 🇫🇷 Français • 🇩🇪 Deutsch • 🇮🇹 Italiano
And 45+ more languages detected automatically.

**V5 Features:**
✅ Anti-Saturation Engine V3.0 (12 scenarios A-L)
✅ ABSA Analysis (sentiment by aspects)
✅ Tourism predictions with INE data
✅ Real-time weather scoring
✅ Cultural events integration

📝 Write ONE experience + ONE location for best results.
            """

            await query.edit_message_text(
                help_message,
                reply_markup=back_markup,
                parse_mode='HTML'
            )

        # Preserve V3.0 advanced functionality - callback handlers
        elif query.data.startswith("exp_"):
            experiencia = query.data.replace("exp_", "")
            await self._handle_v3_recommendation(update, None, None, None, experiencia)
        elif query.data.startswith("clima_"):
            clima = query.data.replace("clima_", "")
            await self._handle_v3_recommendation(update, None, None, clima, None)
        elif query.data == "scenario_a":
            await self._handle_v3_recommendation(update, None, None, None, None)
        elif query.data == "search_custom":
            # Add back button for V3.0 functionality
            back_keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]]
            back_markup = InlineKeyboardMarkup(back_keyboard)

            await query.edit_message_text(
                "🔍 **V3.0 Anti-Saturation Search**\n\n"
                "Write your specific query (12 scenarios A-L):\n\n"
                "• 'Madrid gastronomic' (Scenario J)\n"
                "• 'Cultural destinations less crowded' (Scenario I)\n"
                "• 'Nature temperate July' (Scenario K)\n"
                "• 'Best destinations July' (Scenario C)\n"
                "• 'Temperate climate places' (Scenario E)\n\n"
                "**Supported:** cultural, gastronomic, nature, sports, shopping\n"
                "**Climates:** templado, calor, fresco\n\n"
                "Use ONE experience + ONE location for optimal results.",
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

            # Universal LLM parsing for ANY language - no fallback
            v3_params = await self.llm_parser.parse_user_intent_v3(message_text)

            # Always route to V3 if any parameters detected OR if language detected
            if (any([v3_params.get('provincia'), v3_params.get('mes'),
                    v3_params.get('clima'), v3_params.get('experiencia')])
                or v3_params.get('confidence', 0) >= 0.3):
                # Handle with V3.0 engine - multiidioma support
                await self._handle_v3_recommendation(
                    update, v3_params.get('provincia'), v3_params.get('mes'),
                    v3_params.get('clima'), v3_params.get('experiencia'),
                    v3_params.get('detected_language', 'unknown'),
                    v3_params.get('confidence', 0)
                )
                return

            # Smart V5 fallback with V3 guidance
            await self._handle_smart_fallback(
                update, message_text,
                v3_params.get('detected_language', 'unknown'),
                v3_params.get('confidence', 0.0)
            )
            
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

    # V3.0 Command Handlers
    async def scenarios_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /scenarios command - Show V3.0 scenarios"""
        scenarios_message = """
🎯 **TUI Agent V3.0 - 12 Escenarios Disponibles**

**🏛️ ESCENARIOS BASE (A-D):**
**A.** Top 5 provincias menos saturadas
**B.** Madrid + alternativas menos saturadas
**C.** Mejores provincias para julio
**D.** Madrid en julio + alternativas

**🌡️ ESCENARIOS CLIMA (E-H):**
**E.** Provincias templadas menos saturadas
**F.** Madrid templado + alternativas
**G.** Provincias templadas en julio
**H.** Madrid julio clima templado

**🎭 ESCENARIOS EXPERIENCIALES (I-L):**
**I.** 🏛️ Destinos culturales menos saturados
**J.** 🍽️ Madrid gastronómico menos saturado
**K.** 🌲 Naturaleza templada en julio
**L.** 🎯 Query híper-específica personalizada

**💡 Comandos específicos:**
• `/cultural` - Destinos culturales (Escenario I)
• `/gastronomico` - Madrid gastronómico (Escenario J)
• `/naturaleza` - Destinos naturales
• `/templado` - Destinos clima templado

**🤖 ¿Sabías que?** El sistema utiliza datos ABSA reales de 3,811+ reviews analizadas y modelos Prophet con datos INE verificados.
        """

        # Create enhanced keyboard
        keyboard = self.create_v3_keyboard()

        await update.message.reply_text(scenarios_message, reply_markup=keyboard, parse_mode='Markdown')

    async def cultural_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /cultural command - Cultural destinations"""
        await self._handle_v3_recommendation(update, None, None, None, "cultural")

    async def gastronomico_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /gastronomico command - Gastronomic destinations"""
        await self._handle_v3_recommendation(update, "Madrid", None, None, "gastronomic")

    async def naturaleza_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /naturaleza command - Nature destinations"""
        await self._handle_v3_recommendation(update, None, None, None, "nature_adventure")

    async def templado_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /templado command - Temperate climate destinations"""
        await self._handle_v3_recommendation(update, None, None, "templado", None)

    def create_v3_keyboard(self):
        """Enhanced keyboard with V3.0 scenarios"""
        keyboard = [
            [
                InlineKeyboardButton("🏛️ Cultural", callback_data="exp_cultural"),
                InlineKeyboardButton("🍽️ Gastronómico", callback_data="exp_gastronomic")
            ],
            [
                InlineKeyboardButton("🌲 Naturaleza", callback_data="exp_nature_adventure"),
                InlineKeyboardButton("🏃 Bienestar", callback_data="exp_health_wellness")
            ],
            [
                InlineKeyboardButton("🌡️ Clima templado", callback_data="clima_templado"),
                InlineKeyboardButton("☀️ Clima cálido", callback_data="clima_calor")
            ],
            [
                InlineKeyboardButton("📊 Top 5 general", callback_data="scenario_a"),
                InlineKeyboardButton("🔍 Buscar específico", callback_data="search_custom")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    async def _handle_smart_fallback(self, update, message_text: str, detected_language: str, confidence: float):
        """Smart fallback que guía al usuario hacia consultas V3"""
        try:
            # Determinar razón del fallback
            if confidence < 0.1:
                reason = "no_tourism_content"
            elif confidence < 0.3:
                reason = "unclear_request"
            else:
                reason = "low_confidence"

            # Generar respuesta contextual basada en idioma
            response = self._generate_fallback_response(detected_language, reason, confidence)

            # Añadir ejemplos específicos para guiar hacia V3
            examples = self._get_v3_examples(detected_language)
            response += f"\n\n{examples}"

            # Metadata de procesamiento
            language_flag = {'es': '🇪🇸', 'en': '🇬🇧', 'zh': '🇨🇳', 'pl': '🇵🇱', 'ru': '🇷🇺', 'fr': '🇫🇷', 'de': '🇩🇪'}.get(detected_language, '🌍')
            response += f"\n\n🤖 *TUI Agent V3.0* | {language_flag} {detected_language.upper()}"
            if confidence > 0:
                response += f" | Conf: {confidence:.2f}"

            await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            logger.error(f"Smart fallback error: {e}")
            await update.message.reply_text(
                "❌ Lo siento, no pude procesar tu mensaje. ¿Puedes intentar con una consulta más específica sobre turismo en España?"
            )

    def _generate_fallback_response(self, language: str, reason: str, confidence: float) -> str:
        """Generar respuesta fallback contextual"""

        # Templates por idioma
        templates = {
            'es': {
                'no_tourism_content': "🤔 No he detectado una consulta turística específica.",
                'unclear_request': "🤔 Tu consulta no está completamente clara.",
                'low_confidence': "🤔 He detectado algo relacionado con turismo, pero necesito más detalles."
            },
            'en': {
                'no_tourism_content': "🤔 I haven't detected a specific tourism query.",
                'unclear_request': "🤔 Your request isn't completely clear.",
                'low_confidence': "🤔 I detected something tourism-related, but need more details."
            },
            'zh': {
                'no_tourism_content': "🤔 我没有检测到具体的旅游查询。",
                'unclear_request': "🤔 您的请求不够清楚。",
                'low_confidence': "🤔 我检测到与旅游相关的内容，但需要更多细节。"
            },
            'default': {
                'no_tourism_content': "🤔 I haven't detected a specific tourism query.",
                'unclear_request': "🤔 Your request isn't completely clear.",
                'low_confidence': "🤔 I detected something tourism-related, but need more details."
            }
        }

        # Seleccionar template
        lang_templates = templates.get(language, templates['default'])
        base_message = lang_templates.get(reason, lang_templates['unclear_request'])

        # Añadir explicación del sistema
        if language == 'es':
            explanation = "\n\n🎯 *Soy especialista en recomendaciones anti-saturación para España.*"
        elif language == 'en':
            explanation = "\n\n🎯 *I specialize in anti-saturation recommendations for Spain.*"
        elif language == 'zh':
            explanation = "\n\n🎯 *我专门提供西班牙的反饱和旅游推荐。*"
        else:
            explanation = "\n\n🎯 *I specialize in anti-saturation tourism recommendations for Spain.*"

        return base_message + explanation

    def _get_v3_examples(self, language: str) -> str:
        """Obtener ejemplos específicos para activar motor V3"""

        examples = {
            'es': """💡 **Prueba consultas como (Escenarios V3.0):**
• "Madrid gastronómico" (Escenario J)
• "Destinos culturales menos saturados" (Escenario I)
• "Naturaleza clima templado julio" (Escenario K)
• "Mejores destinos julio" (Escenario C)""",

            'en': """💡 **Try queries like (V3.0 Scenarios):**
• "Madrid gastronomic" (Scenario J)
• "Cultural destinations less crowded" (Scenario I)
• "Nature temperate July" (Scenario K)
• "Best destinations July" (Scenario C)""",

            'zh': """💡 **尝试这样的查询：**
• "马德里美食" (场景J)
• "文化目的地人流较少" (场景I)
• "自然温和七月" (场景K)
• "七月最佳目的地" (场景C)""",

            'pl': """💡 **Spróbuj zapytań jak:**
• "Madrid gastronomiczny" (Scenariusz J)
• "Miejsca kulturalne mniej zatłoczone" (Scenariusz I)
• "Natura umiarkowany lipiec" (Scenariusz K)
• "Najlepsze miejsca lipiec" (Scenariusz C)""",

            'ru': """💡 **Попробуйте запросы типа:**
• "Мадрид гастрономический" (Сценарий J)
• "Культурные места менее многолюдные" (Сценарий I)
• "Природа умеренный июль" (Сценарий K)
• "Лучшие направления июль" (Сценарий C)""",

            'fr': """💡 **Essayez des requêtes comme:**
• "musées à Madrid"
• "restaurants Barcelone juillet"
• "destinations nature climat tempéré"
• "lieux culturels moins bondés""",

            'de': """💡 **Versuchen Sie Anfragen wie:**
• "Museen in Madrid"
• "Restaurants Barcelona Juli"
• "Naturziele gemäßigtes Klima"
• "kulturelle Orte weniger überfüllt"""
        }

        return examples.get(language, examples['en'])

    async def translate_response(self, spanish_text: str, target_language: str) -> str:
        """Traducir respuesta completa usando Gemma2-9B-IT"""
        try:
            # Map language codes to full names for better prompt clarity
            language_names = {
                'en': 'English',
                'zh': 'Chinese (Simplified)',
                'pl': 'Polish',
                'ru': 'Russian',
                'fr': 'French',
                'de': 'German',
                'it': 'Italian',
                'pt': 'Portuguese',
                'ja': 'Japanese',
                'ko': 'Korean'
            }

            target_lang_name = language_names.get(target_language, target_language.title())

            logger.info(f"🔄 Translating response to {target_lang_name} (code: {target_language})...")

            translation_prompt = f"""Translate the following Spanish tourism recommendation to {target_lang_name}.

CRITICAL TRANSLATION RULES:
1. Preserve ALL markdown formatting exactly (**, *, 🎯, 📊, etc.)
2. Keep ALL emojis exactly as they are - DO NOT change or remove any emoji
3. Translate content but preserve complete structure and formatting
4. Keep technical terms unchanged: "V3.0", "Gemma2-9B-IT", "ABSA", "TUI Agent"
5. Keep province names in Spanish: "Madrid", "Barcelona", "Valencia", etc.
6. Maintain professional tourism recommendation tone
7. Preserve all numbers, percentages, and scores exactly
8. Keep all bullet points and list formatting identical

Spanish text to translate:
{spanish_text}"""

            # Translation logging moved above to avoid duplicate

            response = await self.llm_parser.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": "You are a professional tourism translator. Translate accurately while preserving ALL formatting, emojis, and structure exactly."},
                    {"role": "user", "content": translation_prompt}
                ],
                model="gemma2-9b-it",
                temperature=0.1,  # Very low for consistent translation
                max_tokens=1800,  # Increased for longer responses
                timeout=12.0      # Extended timeout for translation
            )

            translated_text = response.choices[0].message.content.strip()

            logger.info(f"✅ Translation completed to {target_lang_name}")
            return translated_text

        except Exception as e:
            logger.error(f"❌ Translation failed to {target_language}: {e}")
            # Fallback to Spanish if translation fails
            return spanish_text + f"\n\n⚠️ (Translation to {target_language} failed, showing in Spanish)"

    # DEPRECATED: Old keywords parser removed - now using LLM only
    # parse_user_intent_v3() moved to LLMNLPParser class



    async def _handle_v3_recommendation(self, update, provincia=None, mes=None, clima=None, experiencia=None, detected_language='unknown', confidence=0.0):
        """Handle V3.0 recommendation with enhanced formatting + LLM metadata"""
        try:
            # Show typing indicator with language info
            processing_msg = f"🔍 Analizando con motor V3.0... 🌍{detected_language.upper()}"
            if confidence < 0.7:
                processing_msg += f" (conf: {confidence:.2f})"

            if hasattr(update, 'message'):
                await update.message.reply_text(processing_msg)
                context = update
            else:
                await update.callback_query.edit_message_text(processing_msg)
                context = update.callback_query

            # Get recommendation from orchestrator
            result = await orchestrator.get_anti_saturation_recommendations(
                provincia, mes, clima, experiencia
            )

            # Accept 'success', 'success_fallback', and 'success_emergency' as valid results
            if not result.get('status') or result.get('status') not in ['success', 'success_fallback', 'success_emergency']:
                error_msg = f"❌ {result.get('message', 'Error desconocido')}"
                if hasattr(context, 'message'):
                    await context.message.reply_text(error_msg)
                else:
                    await context.edit_message_text(error_msg)
                return

            # Format enhanced response with LLM metadata
            formatted_response = self.format_v3_recommendations(result, detected_language, confidence)

            # 🆕 TRADUCIR RESPUESTA SI NO ES ESPAÑOL
            if detected_language != 'es' and detected_language != 'unknown':
                formatted_response = await self.translate_response(formatted_response, detected_language)

            # Send response
            if hasattr(context, 'message'):
                await context.message.reply_text(formatted_response)
            else:
                # Split message if too long for callback edit
                if len(formatted_response) > 4000:
                    await context.message.reply_text(formatted_response)
                else:
                    await context.edit_message_text(formatted_response)

        except Exception as e:
            logger.error(f"Error in V3.0 recommendation: {e}")
            error_response = f"❌ Error generando recomendación V3.0: {str(e)}"
            if hasattr(update, 'message'):
                await update.message.reply_text(error_response)
            else:
                await update.callback_query.edit_message_text(error_response)

    def format_v3_recommendations(self, recommendations: dict, detected_language: str, confidence: float):
        """Format V3.0 recommendations with ABSA insights + LLM metadata"""
        # Accept 'success', 'success_fallback', and 'success_emergency' as valid results
        valid_statuses = ['success', 'success_fallback', 'success_emergency']
        if recommendations.get('status') not in valid_statuses:
            return "❌ No se encontraron recomendaciones"

        response = f"🎯 {recommendations['scenario_description']}\n"
        response += f"📊 Escenario {recommendations['scenario']}\n\n"

        for i, rec in enumerate(recommendations.get('recommendations', [])[:5]):
            response += f"{i+1}. {rec['provincia']} (#{rec['ranking_anti_saturacion']})\n"
            response += f"   📊 Saturación: {rec['saturation_level']} ({rec['ocupacion_tipica']:.1f}%)\n"

            # ABSA insights si están disponibles
            if 'experiencia_info' in rec:
                exp = rec['experiencia_info']
                response += f"   🎭 {exp['categoria_dominante'].title()}: {exp['total_places']} lugares analizados\n"

                # Top lugares (después del contador)
                if 'lugares_destacados' in exp:
                    lugares = exp['lugares_destacados'][:3]  # Top 3 para podio
                    if lugares:
                        response += f"   🏆 Top lugares:\n"
                        medals = ['🥇', '🥈', '🥉']
                        for j, lugar in enumerate(lugares):
                            medal = medals[j] if j < len(medals) else '🏅'
                            response += f"      {medal} {lugar}\n"

                # Sentiment highlights (después del podio)
                if 'sentiment_insights' in exp:
                    sentiment = exp['sentiment_insights']
                    if sentiment and len(sentiment) > 0:
                        best_aspect = max(sentiment.items(), key=lambda x: float(x[1].split('%')[0]))
                        response += f"   💚 ABSA: {best_aspect[0]} ({best_aspect[1]})\n"

            # Eventos culturales (información adicional valiosa)
            if 'eventos_destacados' in rec:
                eventos_info = rec['eventos_destacados']
                if eventos_info:
                    response += f"   🎭 Eventos: {eventos_info[0]}\n"

            # Climate info
            if 'clima_info' in rec:
                clima = rec['clima_info']
                response += f"   🌡️ Clima: {clima['temperatura_media']:.1f}°C, {clima['clasificacion']}\n"

            # Ranking y ocupación separados (más legible)
            response += f"   🏆 Ranking: #{rec['ranking_anti_saturacion']} nacionalmente\n"
            response += f"   📊 Ocupación típica: {rec['ocupacion_tipica']:.1f}%\n"

            response += "\n"

        # ABSA summary
        if 'absa_insights' in recommendations:
            absa = recommendations['absa_insights']
            response += f"📈 Análisis ABSA Global:\n"
            response += f"Reviews analizadas: {absa.get('total_reviews_analizadas', 0)}\n"
            if 'aspectos_promedio' in absa:
                aspectos = absa['aspectos_promedio']
                if aspectos and len(aspectos) > 0:
                    # Ordenar aspectos por puntuación
                    sorted_aspects = sorted(aspectos.items(), key=lambda x: x[1], reverse=True)

                    # Mostrar top 2 aspectos
                    if len(sorted_aspects) >= 1:
                        best_aspect = sorted_aspects[0]
                        response += f"🥇 Mejor aspecto: {best_aspect[0]} ({best_aspect[1]:.1%})\n"

                    if len(sorted_aspects) >= 2:
                        second_aspect = sorted_aspects[1]
                        response += f"🥈 Segundo: {second_aspect[0]} ({second_aspect[1]:.1%})\n"

                    # Mostrar número de provincias analizadas
                    num_provincias = len(recommendations.get('recommendations', []))
                    response += f"🎯 Provincias analizadas: {num_provincias}\n"

        # Add LLM processing info - Fixed language flags
        language_flag = {'es': '🇪🇸', 'en': '🇬🇧', 'zh': '🇨🇳', 'pl': '🇵🇱', 'ru': '🇷🇺', 'fr': '🇫🇷', 'de': '🇩🇪'}.get(detected_language, '🌍')

        response += f"\n\n🤖 *Powered by TUI Agent V3.0 + Gemma2-9B-IT*"
        response += f"\n{language_flag} Idioma detectado: {detected_language.upper()}"
        if confidence < 0.8:
            response += f" | Confianza: {confidence:.2f}"

        return response

async def main():
    """Main function"""
    # Get tokens from environment
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    groq_api_key = os.getenv('GROQ_API_KEY')

    if not token:
        logger.error("❌ TELEGRAM_BOT_TOKEN not found in environment variables")
        return

    if not groq_api_key:
        logger.error("❌ GROQ_API_KEY not found in environment variables")
        return

    # Create and run bot with LLM support
    bot = TUIAgentV5Bot(token, groq_api_key)
    await bot.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Application interrupted by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)