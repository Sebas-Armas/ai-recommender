import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock
from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))
from telegram_bot import handlers, keyboards, messages

@pytest_asyncio.fixture
async def mock_update():
    update = MagicMock()
    update.effective_user.first_name = "TestUser"
    update.effective_user.id = 12345
    update.message = AsyncMock()
    update.message.reply_text = AsyncMock()
    update.callback_query = AsyncMock()
    update.callback_query.answer = AsyncMock()
    update.callback_query.edit_message_text = AsyncMock()
    update.callback_query.data = ""
    update.callback_query.from_user.first_name = "TestUser"
    return update

@pytest.mark.asyncio
async def test_menu_principal(mock_update):
    context = MagicMock()
    await handlers.start_handler(mock_update, context)
    mock_update.message.reply_text.assert_called()
    args, kwargs = mock_update.message.reply_text.call_args
    # Corregido: buscar texto relevante en el mensaje de bienvenida
    assert "Agente Inteligente TUI" in kwargs["text"] or "TestUser" in kwargs["text"]
    assert isinstance(kwargs["reply_markup"], InlineKeyboardMarkup)

@pytest.mark.asyncio
async def test_menu_comunidades(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "travel_destinations"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "destacados en Espaa" in kwargs["text"]
    markup = kwargs["reply_markup"]
    comunidades = [btn.text for row in markup.inline_keyboard for btn in row if btn.text != " Volver"]
    assert "Andaluca" in comunidades
    assert "Madrid" in comunidades

@pytest.mark.asyncio
async def test_menu_provincias(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "comunidad_Andaluca"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Selecciona una provincia de Andaluca" in kwargs["text"]
    markup = kwargs["reply_markup"]
    provincias = [btn.text for row in markup.inline_keyboard for btn in row if btn.text != " Comunidades"]
    assert "Sevilla" in provincias
    assert "Cdiz" in provincias

@pytest.mark.asyncio
async def test_seleccion_provincia(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "provincia_Sevilla"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Has seleccionado la provincia: Sevilla" in kwargs["text"]
    markup = kwargs["reply_markup"]
    comunidades = [btn.text for row in markup.inline_keyboard for btn in row if btn.text != " Volver"]
    assert "Andaluca" in comunidades or "Madrid" in comunidades

@pytest.mark.asyncio
async def test_callback_no_reconocido(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "callback_inexistente"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    # Corregido: buscar el texto en args o en cualquier valor de kwargs
    found = any("Opcin no reconocida" in str(arg) for arg in args)
    found = found or any("Opcin no reconocida" in str(val) for val in kwargs.values())
    assert found 

@pytest.mark.asyncio
async def test_menu_categorias(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "travel_categories"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Categoras de experiencias" in kwargs["text"]
    markup = kwargs["reply_markup"]
    categorias = [btn for row in markup.inline_keyboard for btn in row if btn.text != " Volver"]
    assert any("Cultura e Historia" in btn.text for btn in categorias)
    assert any("Naturaleza" in btn.text for btn in categorias)

@pytest.mark.asyncio
async def test_seleccion_categoria(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "category_cultura"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Has seleccionado la categora: Cultura" in kwargs["text"]
    markup = kwargs["reply_markup"]
    assert any("Destinos" in btn.text or "Volver" in btn.text for row in markup.inline_keyboard for btn in row)

@pytest.mark.asyncio
async def test_menu_recomendaciones(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "travel_recommendations"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Recomendaciones personalizadas" in kwargs["text"]
    markup = kwargs["reply_markup"]
    assert any("Volver" in btn.text for row in markup.inline_keyboard for btn in row)

@pytest.mark.asyncio
async def test_menu_ayuda(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "help"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Gua del Agente Inteligente TUI" in kwargs["text"]
    markup = kwargs["reply_markup"]
    assert any("Destinos" in btn.text for row in markup.inline_keyboard for btn in row)

@pytest.mark.asyncio
async def test_volver_a_principal_desde_submenu(mock_update):
    context = MagicMock()
    mock_update.callback_query.data = "main_menu"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    assert "Men Principal" in kwargs["text"] or "Agente Inteligente TUI" in kwargs["text"]

@pytest.mark.asyncio
async def test_opciones_tras_recomendaciones(mock_update):
    # Simular que el bot muestra recomendaciones y luego el usuario pulsa "Nueva bsqueda"
    context = MagicMock()
    mock_update.callback_query.data = "main_menu"
    await handlers.button_handler(mock_update, context)
    mock_update.callback_query.edit_message_text.assert_called()
    args, kwargs = mock_update.callback_query.edit_message_text.call_args
    markup = kwargs["reply_markup"]
    assert any("Destinos" in btn.text for row in markup.inline_keyboard for btn in row)

@pytest.mark.asyncio
async def test_consulta_personalizada_tras_provincia(mock_update):
    # Simular seleccin de provincia y luego envo de mensaje de texto
    context = MagicMock()
    mock_update.callback_query.data = "provincia_Sevilla"
    await handlers.button_handler(mock_update, context)
    # Ahora simular mensaje de texto
    mock_update.message.text = "Busco cultura en Sevilla"
    await handlers.general_message_handler(mock_update, context)
    mock_update.message.reply_text.assert_called()
    args, kwargs = mock_update.message.reply_text.call_args
    text_value = kwargs.get("text", args[0] if args else "")
    assert "procesando" in text_value.lower() or "Analizando" in text_value

@pytest.mark.asyncio
async def test_consulta_personalizada_tras_categoria(mock_update):
    # Simular seleccin de categora y luego envo de mensaje de texto
    context = MagicMock()
    mock_update.callback_query.data = "category_cultura"
    await handlers.button_handler(mock_update, context)
    # Ahora simular mensaje de texto
    mock_update.message.text = "Quiero actividades culturales"
    await handlers.general_message_handler(mock_update, context)
    mock_update.message.reply_text.assert_called()
    args, kwargs = mock_update.message.reply_text.call_args
    text_value = kwargs.get("text", args[0] if args else "")
    assert "procesando" in text_value.lower() or "Analizando" in text_value 