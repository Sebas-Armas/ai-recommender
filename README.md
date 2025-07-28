# 🤖 TUI Travel Agent

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116+-green.svg)](https://fastapi.tiangolo.com)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-blue.svg)](https://core.telegram.org/bots/api)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Un sistema de inteligencia artificial conversacional para recomendaciones turísticas que integra múltiples modelos de machine learning en una arquitectura de microservicios moderna.

## 🎯 Características Principales

- **🤖 Bot Conversacional Inteligente** - Interfaz natural en Telegram con NLP avanzado
- **🔮 Predicción de Demanda** - Modelos Prophet para forecasting turístico (MAPE: 21.9%)
- **😊 Análisis de Sentimientos** - BERT RoBERTa para personalización de respuestas
- **🎯 Sistema de Recomendaciones** - Algoritmos híbridos con 6K experiencias indexadas
- **🌐 Arquitectura de Microservicios** - APIs REST escalables con documentación automática

## 🚀 Quick Start

### Prerequisitos
- Python 3.10+
- 4GB+ RAM recomendado
- Token de Telegram Bot (obtener de [@BotFather](https://t.me/BotFather))

### 🐳 Instalación con Docker (Recomendado)

```bash
# Clonar el repositorio
git clone <repository-url>
cd TUI_Agent

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu TELEGRAM_BOT_TOKEN

# Ejecutar con Docker Compose
docker-compose up -d

# Verificar servicios
curl http://localhost:8001/docs  # Forecasting API
curl http://localhost:8002/docs  # Sentiment API  
curl http://localhost:8003/docs  # Recommender API
```

### 🐍 Instalación Manual

```bash
# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu configuración

# Entrenar modelos (primera ejecución)
python scripts/train_forecasting.py
python scripts/train_sentiment.py
python scripts/train_recommender.py

# Ejecutar servicios (terminales separadas)
python run_forecasting_api.py    # Puerto 8001
python run_sentiment_api.py      # Puerto 8002
python run_recommender_api.py    # Puerto 8003
python run_bot.py                # Bot principal
```

## 📊 Arquitectura del Sistema

```
🤖 Telegram Bot
    ↓ (HTTP async)
┌─────────────────────────────┐
│ 🔮 Forecasting API          │ → :8001
│ • Prophet models (9)        │
│ • MAPE: 0.219              │
├─────────────────────────────┤
│ 😊 Sentiment API            │ → :8002
│ • BERT RoBERTa             │
│ • 400K reviews trained     │
├─────────────────────────────┤
│ 🎯 Recommender API          │ → :8003
│ • Content + Collaborative   │
│ • 6K experiences indexed   │
└─────────────────────────────┘
```

## 🛠️ Estructura del Proyecto

```
TUI_Agent/
├── src/                     # 📁 Código fuente
│   ├── forecasting/         # 🔮 Servicio de predicción
│   ├── sentiment_analysis/  # 😊 Análisis de sentimientos
│   ├── recommender/         # 🎯 Sistema de recomendaciones
│   ├── telegram_bot/        # 🤖 Bot conversacional
│   └── data_management/     # 📊 Procesamiento de datos
├── data/                    # 💾 Datos del proyecto
│   ├── raw/                # 📄 Datos originales
│   ├── processed/          # ⚙️ Datos procesados
│   └── models/             # 🧠 Modelos entrenados
├── scripts/                 # 🔧 Scripts de entrenamiento
├── tests/                   # 🧪 Pruebas automatizadas
├── docs/                    # 📚 Documentación
└── config/                  # ⚙️ Configuración
```

## 🤖 Uso del Bot

### Comandos Disponibles

- `/start` - Iniciar conversación y mostrar menú principal
- `/help` - Ayuda y guía de uso completa
- `/viaje [consulta]` - Búsqueda directa de recomendaciones
- **Texto libre** - Procesamiento de lenguaje natural

### Ejemplos de Consultas

```
✅ "Busco cultura en Madrid para octubre"
✅ "Actividades familiares económicas en Barcelona"
✅ "¡Estoy muy emocionado por viajar a Sevilla!"
✅ "Playa tranquila sin mucha gente en agosto"
✅ "Qué hacer en Valencia este fin de semana"
```

## 📊 APIs Disponibles

### 🔮 Forecasting API (Puerto 8001)
```bash
POST /predict    # Predicción de demanda
GET /health      # Estado del servicio
GET /models      # Modelos disponibles
```

### 😊 Sentiment API (Puerto 8002)
```bash
POST /analyze    # Análisis de sentimientos
POST /batch      # Análisis por lotes
GET /health      # Estado del servicio
```

### 🎯 Recommender API (Puerto 8003)
```bash
POST /recommend  # Obtener recomendaciones
GET /experiences # Listar experiencias
GET /health      # Estado del servicio
```

**📖 Documentación completa:** `http://localhost:800X/docs`

## 🧠 Modelos de Machine Learning

### 🔮 **Forecasting (Prophet)**
- **Datos:** 1.5M registros de bookings históricos
- **Modelos:** 9 modelos entrenados (general + 8 destinos)
- **Precisión:** MAPE 0.219 (21.9% - excelente para turismo)
- **Funcionalidad:** Predicción de demanda turística a 7 días

### 😊 **Sentiment Analysis (BERT)**
- **Modelo:** twitter-roberta-base-sentiment-latest
- **Datos:** 400K reviews procesadas
- **Capacidad:** 320 textos/minuto
- **Idiomas:** Español, inglés (detección automática)

### 🎯 **Recommender System**
- **Algoritmos:** Content-based + Collaborative filtering híbrido
- **Datos:** 6K experiencias turísticas indexadas
- **Features:** 188 características extraídas por experiencia
- **Cobertura:** 50+ provincias españolas + destinos internacionales

## 🧪 Testing

```bash
# Ejecutar tests unitarios
python -m pytest tests/

# Test específicos del bot
python tests/test_bot_simple.py

# Test de APIs
python tests/test_api_endpoints.py

# Test de integración completa
python tests/test_integration.py
```

## 📈 Monitoreo

### Health Checks
```bash
curl http://localhost:8001/health  # Forecasting
curl http://localhost:8002/health  # Sentiment  
curl http://localhost:8003/health  # Recommender
```

### Métricas (con Docker Compose)
- **Prometheus:** http://localhost:9090
- **Grafana:** http://localhost:3000 (admin/admin)

## 🔧 Configuración Avanzada

### Variables de Entorno Principales
```bash
# Bot de Telegram
TELEGRAM_BOT_TOKEN=tu_token_aqui

# APIs
FORECASTING_API_PORT=8001
SENTIMENT_API_PORT=8002
RECOMMENDER_API_PORT=8003

# Modelos
PROPHET_MODEL_PATH=data/models/
SENTIMENT_MODEL_NAME=cardiffnlp/twitter-roberta-base-sentiment-latest
```

Ver `.env.example` para configuración completa.

## 🚀 Deployment en Producción

### Docker Compose (Recomendado)
```bash
docker-compose -f docker-compose.yml up -d
```

### Kubernetes
```bash
kubectl apply -f k8s/
```

### Consideraciones de Producción
- **Recursos:** 4GB+ RAM, 2+ CPU cores
- **Almacenamiento:** 5GB+ para modelos y datos
- **Red:** Puertos 8001-8003 expuestos
- **Seguridad:** Variables de entorno para secrets
- **Monitoring:** Prometheus + Grafana incluidos

## 📊 Métricas de Rendimiento

| Componente | Tiempo Respuesta | Throughput | Memoria |
|------------|------------------|------------|---------|
| Forecasting API | ~500ms | 120 req/min | 800MB |
| Sentiment API | ~530ms | 320 texts/min | 1.2GB |
| Recommender API | ~9ms | 6000 req/min | 400MB |
| Bot Response | 1-3s | Variable | 300MB |

## 🤝 Contribución

1. Fork el repositorio
2. Crear branch para feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Añadir nueva funcionalidad'`)
4. Push al branch (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para detalles.

## 📞 Soporte

- **Issues:** [GitHub Issues](../../issues)
- **Documentación:** [docs/](docs/)
- **Bot Demo:** [@tui_travel_agent_bot](https://t.me/tui_travel_agent_bot)

## 🏆 Créditos

Desarrollado con ❤️ utilizando:
- **Python 3.10** + **FastAPI** + **Uvicorn**
- **Prophet** (Meta) para forecasting
- **BERT RoBERTa** (Hugging Face) para NLP
- **Scikit-learn** para recomendaciones
- **python-telegram-bot** para integración Telegram

---

**⭐ Si este proyecto te resulta útil, ¡dale una estrella!**