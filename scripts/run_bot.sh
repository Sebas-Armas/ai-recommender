#!/bin/bash

# Script para ejecutar el Bot de Telegram
# Basado en BotLogic.md v2.0

echo "=== Iniciando TUI Travel Agent Bot ==="

# Verificar que estamos en el directorio correcto
if [ ! -f "requirements.txt" ]; then
    echo "Error: Ejecutar desde el directorio raíz del proyecto (donde está requirements.txt)"
    exit 1
fi

# Verificar variables de entorno
if [ ! -f ".env" ]; then
    echo "Error: Archivo .env no encontrado. Copiar desde .env.example y configurar"
    exit 1
fi

# Activar entorno virtual si existe
if [ -d "venv" ]; then
    echo "Activando entorno virtual..."
    source venv/bin/activate
elif [ -d ".venv" ]; then
    echo "Activando entorno virtual..."
    source .venv/bin/activate
fi

# Verificar variables de entorno críticas
echo "Verificando configuración..."
python -c "
import os
from dotenv import load_dotenv

load_dotenv()

# Verificar tokens
telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
gemini_key = os.getenv('GEMINI_API_KEY')

if not telegram_token:
    print('✗ TELEGRAM_BOT_TOKEN no configurado en .env')
    exit(1)
else:
    print('✓ TELEGRAM_BOT_TOKEN configurado')

if not gemini_key:
    print('✗ GEMINI_API_KEY no configurado en .env')
    exit(1)
else:
    print('✓ GEMINI_API_KEY configurado')
"

if [ $? -ne 0 ]; then
    echo "Error: Configuración de tokens incompleta"
    exit 1
fi

# Verificar que la API está ejecutándose
API_HOST=${API_HOST:-localhost}
API_PORT=${API_PORT:-8000}
API_URL="http://${API_HOST}:${API_PORT}"

echo "Verificando que la API esté ejecutándose en ${API_URL}..."
python -c "
import requests
try:
    response = requests.get('${API_URL}/health', timeout=5)
    if response.status_code == 200:
        data = response.json()
        print(f'✓ API disponible - {data.get(\"experiences_count\", 0)} experiencias')
    else:
        print('✗ API no responde correctamente')
        exit(1)
except Exception as e:
    print(f'✗ No se puede conectar a la API: {e}')
    print('Ejecutar primero: ./scripts/run_api.sh')
    exit(1)
"

if [ $? -ne 0 ]; then
    echo "Error: La API no está disponible"
    echo "Asegúrate de ejecutar primero: ./scripts/run_api.sh"
    exit 1
fi

echo ""
echo "🤖 Iniciando bot de Telegram..."
echo "El bot estará disponible para recibir mensajes"
echo "Presionar Ctrl+C para detener el bot"
echo ""

# Ejecutar bot
python -m src.bot.main

echo "Bot detenido"