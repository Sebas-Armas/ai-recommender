#!/bin/bash

# Script para ejecutar la API Unificada de Experiencias
# Basado en APISpec.md v2.0

echo "=== Iniciando API Unificada de Experiencias TUI ==="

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

# Verificar si MongoDB está ejecutándose
echo "Verificando conexión a MongoDB..."
python -c "
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/tui_agent')

try:
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    collection = client.tui_agent.experiences
    count = collection.count_documents({})
    print(f'✓ MongoDB conectado - {count} experiencias en la colección')
except Exception as e:
    print(f'✗ Error conectando a MongoDB: {e}')
    exit(1)
"

if [ $? -ne 0 ]; then
    echo "Error: No se puede conectar a MongoDB o la colección está vacía."
    echo "Ejecutar primero: ./scripts/run_pipeline.sh"
    exit 1
fi

# Obtener configuración de puerto
API_PORT=${API_PORT:-8000}
API_HOST=${API_HOST:-localhost}

echo "Iniciando servidor FastAPI en http://${API_HOST}:${API_PORT}"
echo "Documentación disponible en: http://${API_HOST}:${API_PORT}/docs"
echo ""
echo "Presionar Ctrl+C para detener el servidor"

# Ejecutar API con uvicorn
uvicorn src.api.main:app \
    --host ${API_HOST} \
    --port ${API_PORT} \
    --reload \
    --log-level info

echo "API detenida"