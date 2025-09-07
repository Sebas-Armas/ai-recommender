#!/bin/bash

# Script para ejecutar tests con pytest
# Framework de pruebas completo para TUI Agent v2.0

echo "=== Ejecutando Tests TUI Agent v2.0 ==="

# Verificar que estamos en el directorio correcto
if [ ! -f "requirements.txt" ]; then
    echo "Error: Ejecutar desde el directorio raíz del proyecto (donde está requirements.txt)"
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

# Verificar que pytest está instalado
python -c "import pytest" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "pytest no encontrado. Instalando dependencias de testing..."
    pip install pytest pytest-asyncio httpx
fi

echo ""
echo "🧪 Ejecutando suite completa de tests..."
echo ""

# Ejecutar todos los tests con coverage básico
pytest tests/ -v --tb=short --durations=10

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Todos los tests pasaron exitosamente"
    echo ""
    
    # Ejecutar tests por categorías
    echo "📊 Resumen por categorías:"
    echo ""
    
    echo "🔧 Tests unitarios (unit):"
    pytest tests/ -m "unit" -v --tb=line
    
    echo ""
    echo "🔗 Tests de integración (integration):"
    pytest tests/ -m "integration" -v --tb=line
    
    echo ""
    echo "🌐 Tests de API (api):"
    pytest tests/ -m "api" -v --tb=line
    
    echo ""
    echo "🤖 Tests de Bot (bot):"
    pytest tests/ -m "bot" -v --tb=line
    
else
    echo ""
    echo "❌ Algunos tests fallaron"
    echo ""
    echo "Para debug detallado, ejecutar:"
    echo "pytest tests/ -v --tb=long --pdb"
    exit 1
fi

echo ""
echo "🎉 Suite de tests completada"