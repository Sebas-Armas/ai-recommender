# 🏗️ TUI Travel Agent - Arquitectura del Sistema

## 📋 Visión General

El **TUI Travel Agent** es un sistema de inteligencia artificial conversacional para recomendaciones turísticas que integra múltiples modelos de machine learning en una arquitectura de microservicios moderna.

## 🌐 Arquitectura de Microservicios

```
🤖 Telegram Bot (Cliente)
         ↓ (HTTP/HTTPS)
┌─────────────────────────────┐
│   🔮 Forecasting API        │ → Puerto 8001
│   • Prophet Models (9)      │   
│   • MAPE: 0.219            │   
├─────────────────────────────┤
│   😊 Sentiment API          │ → Puerto 8002  
│   • BERT RoBERTa Model      │   
│   • 400K reviews trained    │   
├─────────────────────────────┤
│   🎯 Recommender API        │ → Puerto 8003
│   • Content-based + Hybrid  │   
│   • 6K experiences indexed  │   
└─────────────────────────────┘
```

## 📊 Componentes Principales

### 🤖 **Bot de Telegram**
- **Framework:** python-telegram-bot 22.3
- **Funcionalidades:**
  - Procesamiento de lenguaje natural
  - Análisis de intenciones y entidades
  - Interfaz conversacional con menús interactivos
  - Integración asíncrona con APIs ML

### 🔮 **Forecasting Service**
- **Modelo:** Prophet (Facebook)
- **Datos:** 1.5M registros de bookings
- **Modelos:** 9 modelos entrenados (general + 8 destinos)
- **Métricas:** MAPE 0.219 (21.9% - excelente para turismo)
- **Funcionalidad:** Predicción de demanda turística 7 días

### 😊 **Sentiment Analysis Service**  
- **Modelo:** BERT RoBERTa (twitter-roberta-base-sentiment-latest)
- **Datos:** 400K reviews procesadas
- **Capacidad:** 320 textos/minuto
- **Idiomas:** Español, inglés (automático)
- **Funcionalidad:** Análisis de sentimientos para personalización

### 🎯 **Recommender Service**
- **Algoritmos:** Content-based + Collaborative filtering híbrido
- **Datos:** 6K experiencias turísticas indexadas
- **Features:** 188 características extraídas por experiencia
- **Funcionalidad:** Recomendaciones personalizadas por perfil

## 🔄 Flujo de Datos

```
Usuario Input
    ↓
🧠 NLP Processing (Bot)
    ↓
📊 Intent & Entity Extraction
    ↓
┌─────────────────────────────┐
│  Parallel API Calls        │
├─────────────────────────────┤
│ 🔮 Demand Forecast          │
│ 😊 Sentiment Analysis       │  
│ 🎯 Content Recommendations  │
└─────────────────────────────┘
    ↓
🎨 Response Generation
    ↓
💬 Personalized Telegram Response
```

## 📁 Estructura de Directorios

```
TUI_Agent/
├── src/                          # Código fuente
│   ├── forecasting/             # Servicio de predicción
│   ├── sentiment_analysis/      # Servicio de sentimientos  
│   ├── recommender/            # Servicio de recomendaciones
│   ├── telegram_bot/           # Bot conversacional
│   └── data_management/        # Procesamiento de datos
├── data/                        # Datos del proyecto
│   ├── raw/                    # Datos originales
│   ├── processed/              # Datos procesados
│   └── models/                 # Modelos entrenados
├── scripts/                     # Scripts de entrenamiento
├── tests/                      # Pruebas automatizadas
├── docs/                       # Documentación
└── config/                     # Configuración
```

## ⚡ Stack Tecnológico

### **Backend:**
- **Python 3.10+** - Lenguaje principal
- **FastAPI** - Framework APIs REST
- **Uvicorn** - Servidor ASGI
- **Pydantic** - Validación de datos

### **Machine Learning:**
- **Prophet** - Forecasting de series temporales
- **Transformers** - Modelos BERT para NLP
- **Scikit-learn** - Algoritmos de recomendación
- **PyTorch** - Deep learning backend

### **Data Processing:**
- **Pandas** - Manipulación de datos
- **NumPy** - Computación numérica
- **Python-dateutil** - Manejo de fechas

### **Integration:**
- **httpx** - Cliente HTTP asíncrono
- **python-telegram-bot** - API de Telegram
- **python-dotenv** - Variables de entorno

## 🚀 Deployment

### **Desarrollo:**
```bash
python run_forecasting_api.py    # Puerto 8001
python run_sentiment_api.py      # Puerto 8002  
python run_recommender_api.py    # Puerto 8003
python run_bot.py                # Bot principal
```

### **Producción:**
- **Contenedores:** Docker recomendado
- **Orquestación:** Docker Compose o Kubernetes
- **Proxy:** Nginx para load balancing
- **Monitoreo:** Prometheus + Grafana

## 📊 Métricas de Rendimiento

| Componente | Tiempo Respuesta | Throughput | Memoria |
|------------|------------------|------------|---------|
| Forecasting API | ~500ms | 120 req/min | 800MB |
| Sentiment API | ~530ms | 320 texts/min | 1.2GB |
| Recommender API | ~9ms | 6000 req/min | 400MB |
| Bot Response | 1-3s | Variable | 300MB |

## 🔒 Consideraciones de Seguridad

- **API Keys:** Variables de entorno (.env)
- **Validación:** Pydantic schemas en todas las APIs
- **Rate Limiting:** Implementado en bot de Telegram
- **Error Handling:** Manejo robusto de excepciones
- **Logging:** Registro detallado para auditoría

## 🔧 Escalabilidad

### **Horizontal:**
- Múltiples instancias de cada API
- Load balancer para distribución
- Base de datos distribuida (futuro)

### **Vertical:**
- Optimización de modelos ML
- Cache de predicciones frecuentes
- Procesamiento por lotes

## 📈 Monitoreo y Observabilidad

- **Health Checks:** Endpoints `/health` en cada API
- **Métricas:** Tiempo de respuesta, errores, throughput
- **Logs:** Structured logging con contexto
- **Alertas:** Notificaciones de fallos críticos