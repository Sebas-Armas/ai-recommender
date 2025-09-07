#!/bin/bash

# Script para ejecutar el pipeline de enriquecimiento de datos
# Basado en PipelineSpec.md v2.0

echo "=== Iniciando Pipeline de Enriquecimiento de Datos TUI ==="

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
    print('✓ MongoDB conectado exitosamente')
except Exception as e:
    print(f'✗ Error conectando a MongoDB: {e}')
    exit(1)
"

if [ $? -ne 0 ]; then
    echo "Error: No se puede conectar a MongoDB. Verificar que esté ejecutándose."
    exit 1
fi

# Crear directorio de datos si no existe
mkdir -p data

# Ejecutar pipeline
echo "Ejecutando pipeline de enriquecimiento..."
python -m src.pipeline.enrich_data data/

if [ $? -eq 0 ]; then
    echo "✓ Pipeline completado exitosamente"
    echo "Los datos enriquecidos están disponibles en MongoDB (colección: experiences)"
else
    echo "✗ Error ejecutando pipeline"
    exit 1
fi