"""
Handlers para el bot de Telegram
"""

import logging
from typing import Dict, Any, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from .services import BotServices
from .messages import Messages
from .keyboards import Keyboards

logger = logging.getLogger(__name__)
services = BotServices()
messages = Messages()
keyboards = Keyboards()

# Inicializar servicios async una vez
_services_initialized = False

async def ensure_services_initialized():
    """Garantiza que los servicios estn inicializados"""
    global _services_initialized
    if not _services_initialized:
        await services.initialize()
        _services_initialized = True

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para el comando /start"""
    user = update.effective_user
    
    logger.info(f"Usuario {user.first_name} ({user.id}) inici el bot")
    
    welcome_message = messages.get_welcome_message(user.first_name)
    keyboard = keyboards.get_main_menu()
    
    await update.message.reply_text(
        text=welcome_message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para el comando /help"""
    
    help_message = messages.get_help_message()
    keyboard = keyboards.get_main_menu()
    
    await update.message.reply_text(
        text=help_message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def travel_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para el comando /viaje"""
    
    # Obtener texto del comando (argumentos)
    query_text = " ".join(context.args) if context.args else ""
    
    if not query_text:
        # Si no hay texto, mostrar gua para hacer consulta
        guide_message = messages.get_travel_guide()
        keyboard = keyboards.get_travel_options()
        
        await update.message.reply_text(
            text=guide_message,
            reply_markup=keyboard,
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        # Procesar consulta de viaje
        await process_travel_query(update, query_text)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para callbacks de botones inline (men de destinos por comunidades autnomas)"""
    query = update.callback_query
    await query.answer()
    callback_data = query.data
    user = query.from_user
    logger.info(f"Usuario {user.first_name} presion botn: {callback_data}")

    if callback_data.startswith("travel_"):
        await handle_travel_callback(query, callback_data)
    elif callback_data.startswith("comunidad_"):
        await handle_comunidad_callback(query, callback_data)
    elif callback_data.startswith("provincia_"):
        await handle_provincia_callback(query, callback_data)
    elif callback_data.startswith("destination_"):
        await handle_destination_callback(query, callback_data)
    elif callback_data.startswith("category_"):
        await handle_category_callback(query, callback_data)
    elif callback_data == "help":
        await handle_help_callback(query)
    elif callback_data == "main_menu":
        await show_main_menu(query)
    elif callback_data == "travel_destinations":
        keyboard = keyboards.get_destinations_menu()
        message = messages.get_destinations_message()
        await query.edit_message_text(
            text=message,
            reply_markup=keyboard,
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await query.edit_message_text("Opcin no reconocida o no disponible. Intenta nuevamente.")

async def general_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para mensajes de texto general"""
    
    message_text = update.message.text
    user = update.effective_user
    
    logger.info(f"Mensaje de {user.first_name}: {message_text}")
    
    # Procesar como consulta de viaje
    await process_travel_query(update, message_text)

# Funciones auxiliares

async def process_travel_query(update: Update, query_text: str) -> None:
    """Procesa una consulta de viaje usando IA"""
    
    try:
        # Inicializar servicios si es necesario
        await ensure_services_initialized()
        
        # Mostrar mensaje de "procesando"
        processing_msg = await update.message.reply_text(" Analizando tu consulta de viaje...")
        
        # Llamar al servicio de recomendaciones
        recommendations = await services.get_travel_recommendations(query_text)
        
        if recommendations:
            response = messages.format_recommendations_response(recommendations)
            keyboard = keyboards.get_more_options()
        else:
            response = messages.get_no_results_message()
            keyboard = keyboards.get_main_menu()
        
        # Editar mensaje de procesando
        await processing_msg.edit_text(
            text=response,
            reply_markup=keyboard,
            parse_mode=ParseMode.MARKDOWN
        )
        
    except Exception as e:
        logger.error(f"Error procesando consulta: {e}")
        await update.message.reply_text(
            " Ocurri un error procesando tu consulta. Intenta nuevamente."
        )

async def handle_travel_callback(query, callback_data: str) -> None:
    """Maneja callbacks relacionados con opciones de viaje (solo navegacin)"""
    action = callback_data.replace("travel_", "")
    if action == "destinations":
        keyboard = keyboards.get_destinations_menu()
        message = messages.get_destinations_message()
    elif action == "categories":
        keyboard = keyboards.get_categories_menu()
        message = messages.get_categories_message()
    elif action == "recommendations":
        keyboard = keyboards.get_recommendation_options()
        message = messages.get_recommendation_message()
    else:
        keyboard = keyboards.get_main_menu()
        message = "Opcin no disponible"
    await query.edit_message_text(
        text=message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_comunidad_callback(query, callback_data: str) -> None:
    """Maneja callbacks de seleccin de comunidad autnoma"""
    comunidad = callback_data.replace("comunidad_", "")
    keyboard = keyboards.get_provinces_menu(comunidad)
    message = f"Selecciona una provincia de {comunidad}:"
    await query.edit_message_text(
        text=message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_provincia_callback(query, callback_data: str) -> None:
    """Maneja callbacks de seleccin de provincia"""
    provincia = callback_data.replace("provincia_", "")
    message = f"Has seleccionado la provincia: {provincia}\n\nPuedes escribir tu consulta personalizada para recibir recomendaciones especficas."
    keyboard = keyboards.get_destinations_menu()
    await query.edit_message_text(
        text=message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_destination_callback(query, callback_data: str) -> None:
    """Maneja callbacks de destinos especficos (solo navegacin)"""
    destination = callback_data.replace("destination_", "")
    message = f"Has seleccionado el destino: {destination.title()}\n\nPuedes escribir tu consulta personalizada para recibir recomendaciones."
    keyboard = keyboards.get_main_menu()
    await query.edit_message_text(
        text=message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_category_callback(query, callback_data: str) -> None:
    """Maneja callbacks de categoras especficas (solo navegacin)"""
    category = callback_data.replace("category_", "")
    message = f"Has seleccionado la categora: {category.title()}\n\nPuedes escribir tu consulta personalizada para recibir recomendaciones."
    keyboard = keyboards.get_main_menu()
    await query.edit_message_text(
        text=message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_help_callback(query) -> None:
    help_message = messages.get_help_message()
    keyboard = keyboards.get_main_menu()
    await query.edit_message_text(
        text=help_message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )

async def show_main_menu(query) -> None:
    main_message = messages.get_main_menu_message()
    keyboard = keyboards.get_main_menu()
    await query.edit_message_text(
        text=main_message,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )