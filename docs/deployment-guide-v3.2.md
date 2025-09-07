# 🚀 Guía de Despliegue - TUI Agent v3.2

**Versión:** 3.2 - Sistema Multiidioma Universal LLM con Correcciones Críticas  
**Fecha:** 2025-08-09  
**Propósito:** Proporcionar instrucciones detalladas para desplegar el sistema TUI Agent v3.2 en diferentes entornos, incluyendo las correcciones críticas de arquitectura dual y configuración UTF-8.

**🆕 Cambios Críticos v3.2:**
- ⚠️ **Arquitectura Dual Obligatoria**: API y Bot en terminales/contenedores separados
- ⚙️ **Configuración UTF-8**: Requerida en Windows para manejo de emojis
- 📊 **Pipeline Corregido**: Datos sintéticos funcionales y MongoDB poblado
- 🔧 **Sentiment Analysis**: Labels y scores corregidos

---

## 1. Estrategias de Despliegue

El sistema v3.2 requiere arquitectura dual obligatoria donde API y Bot son componentes separados:

-   **Entorno Local**: API + Bot en terminales separadas con configuración UTF-8
-   **Entorno de Staging**: Contenedores independientes con health checks
-   **Entorno de Producción**: Infraestructura dual con alta disponibilidad

Se recomienda una estrategia de despliegue **Blue-Green** para las actualizaciones en producción.

## 2. Requisitos de Infraestructura

| Recurso | Desarrollo Local | Producción v3.2 (Recomendado) |
|---|---|---|
| **vCPU** | 4+ cores | 8+ cores (distribuidos) |
| **RAM** | 8+ GB | 16+ GB |
| **Almacenamiento** | 50+ GB | 500+ GB (SSD) |
| **Base de Datos** | MongoDB (local/Docker) | Cluster de MongoDB (Replica Set) |
| **Red** | Localhost | Balanceador de carga, red privada |
| **🆕 UTF-8 Support** | Configuración manual | Configurado en contenedores |
| **🆕 Arquitectura** | 2 terminales separadas | API + Bot en contenedores independientes |

## 3. Despliegue Local (Para Desarrollo y Pruebas)

### 3.1. Prerrequisitos

-   Python 3.10.x
-   Git
-   MongoDB instalado y en ejecución
-   Credenciales para Telegram y Google Gemini

### 3.2. Pasos de Despliegue Local v3.2 (⚠️ ARQUITECTURA DUAL OBLIGATORIA)

1.  **Clonar y Configurar**:
    ```bash
    git clone <REPO_URL>
    cd TUI_Agent
    .\E_TFM_Optimal\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env
    # Editar .env con tokens reales
    ```

2.  **🔧 PASO CRÍTICO v3.2: Configurar UTF-8 (Windows)**:
    ```powershell
    # OBLIGATORIO en CADA terminal antes de ejecutar
    set PYTHONIOENCODING=UTF-8
    ```

3.  **Ejecutar el Pipeline de Datos Corregido**:
    ```bash
    # Terminal de preparación
    set PYTHONIOENCODING=UTF-8
    python src/pipeline/enrich_data.py
    ```
    
    **✅ Verificar pipeline exitoso:**
    - Logs sin errores UnicodeEncodeError
    - MongoDB con 3 colecciones pobladas
    - Sentiment scores != 0.00

4.  **⚠️ ARQUITECTURA DUAL: Iniciar Servicios en Orden Específico**:
    
    **🎯 PASO 1 - Terminal 1: API Backend (PRIMERO)**
    ```bash
    # Terminal 1
    .\E_TFM_Optimal\Scripts\Activate.ps1
    set PYTHONIOENCODING=UTF-8
    uvicorn src.api.main:app --host 0.0.0.0 --port 8080
    ```
    
    **✅ Verificación API:** http://localhost:8080/health debe responder "OK"
    
    **🎯 PASO 2 - Terminal 2: Bot de Telegram (DESPUÉS)**
    ```bash
    # Terminal 2 (nueva terminal)
    .\E_TFM_Optimal\Scripts\Activate.ps1
    set PYTHONIOENCODING=UTF-8
    python src/bot/main.py
    ```
    
    **✅ Verificación Bot:** Debe mostrar "Iniciando TUI Travel Agent Bot..." sin errores

5.  **Validación Sistema Completo**:
    - ✅ API responde en puerto 8080
    - ✅ Bot conecta con API sin "Connection refused"
    - ✅ MongoDB con datos (experiences, reviews, bookings)
    - ✅ Test bot en Telegram funcional

**🚨 ERRORES COMUNES:**
- Bot "pensando" → API no iniciada o puerto bloqueado
- UnicodeEncodeError → Falta `set PYTHONIOENCODING=UTF-8`
- Connection refused → Verificar orden de inicio (API primero)
- Sentiment scores 0.00 → Pipeline no ejecutado correctamente

## 4. Despliegue en Producción (con Docker)

### 4.1. Creación de Imágenes Docker v3.2

**Dockerfile.api:**
```dockerfile
FROM python:3.10-slim

# Configurar UTF-8 (CRÍTICO v3.2)
ENV PYTHONIOENCODING=UTF-8
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

**Dockerfile.bot:**
```dockerfile
FROM python:3.10-slim

# Configurar UTF-8 (CRÍTICO v3.2)
ENV PYTHONIOENCODING=UTF-8
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# Esperar API antes de iniciar
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

CMD ["python", "src/bot/main.py"]
```

### 4.2. Orquestación con Docker Compose v3.2 (⚠️ ARQUITECTURA DUAL)

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  # Base de datos
  mongodb:
    image: mongo:7.0
    volumes:
      - mongo_data:/data/db
    environment:
      - MONGO_INITDB_ROOT_USERNAME=TFM_TUI
      - MONGO_INITDB_ROOT_PASSWORD=C0ntr@s3ñ@_TFM2025
    networks:
      - tui_network

  # 🔧 CORRECCIÓN v3.2: API con UTF-8 y MongoDB corregida
  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    ports:
      - "8080:8080"
    depends_on:
      - mongodb
    environment:
      - PYTHONIOENCODING=UTF-8  # CRÍTICO v3.2
      - MONGODB_URI=mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@mongodb:27017/admin
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - tui_network

  # 🔧 CORRECCIÓN v3.2: Bot con dependencia API y UTF-8
  bot:
    build:
      context: .
      dockerfile: Dockerfile.bot
    depends_on:
      api:
        condition: service_healthy  # Esperar API health
    environment:
      - PYTHONIOENCODING=UTF-8  # CRÍTICO v3.2
      - API_URL=http://api:8080
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    restart: unless-stopped
    networks:
      - tui_network

  # 🔧 CORRECCIÓN v3.2: Pipeline con UTF-8
  pipeline:
    build:
      context: .
      dockerfile: Dockerfile.pipeline
    depends_on:
      - mongodb
    environment:
      - PYTHONIOENCODING=UTF-8  # CRÍTICO v3.2
      - MONGODB_URI=mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@mongodb:27017/admin
    deploy:
      restart_policy:
        condition: on-failure
    networks:
      - tui_network

volumes:
  mongo_data:

networks:
  tui_network:
    driver: bridge
```

### 4.3. Consideraciones de Producción v3.2

#### 4.3.1. Configuración Crítica v3.2

-   **⚠️ UTF-8 Encoding**: OBLIGATORIO configurar `PYTHONIOENCODING=UTF-8` en todos los contenedores
-   **⚠️ Orden de Inicio**: API debe estar health antes de iniciar Bot (usar `condition: service_healthy`)
-   **⚠️ Variables de Entorno**: 
    ```bash
    PYTHONIOENCODING=UTF-8
    MONGODB_URI=mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@host:27017/admin
    TELEGRAM_BOT_TOKEN=<real_token>
    GEMINI_API_KEY=<real_key>
    ```

#### 4.3.2. Seguridad

-   **Gestión de Secretos**: Usar HashiCorp Vault, AWS Secrets Manager, o variables seguras
-   **MongoDB**: Usar contraseñas fuertes y certificados SSL/TLS en producción
-   **Red**: Red privada, solo API expuesta con HTTPS y rate limiting

#### 4.3.3. Alta Disponibilidad

-   **Base de Datos**: Replica Set de MongoDB (mínimo 3 nodos)
-   **API**: Múltiples instancias detrás de load balancer
-   **Bot**: Una sola instancia (Telegram bots no se pueden duplicar)
-   **Pipeline**: Ejecución programada con reintentos automáticos

## 5. Monitoreo y Health Checks v3.2

### 5.1. Health Checks Actualizados

-   **Endpoint Principal**: `GET /health`
-   **Respuesta Exitosa (200 OK)**:
    ```json
    {
      "status": "healthy",
      "mongodb": "connected",
      "experiences_count": 1250,
      "version": "3.2.0"
    }
    ```

### 5.2. Verificaciones Específicas v3.2

**Health Check Completo:**
```bash
# Verificar API
curl -f http://localhost:8080/health

# Verificar MongoDB poblada
curl http://localhost:8080/experiences/?limit=1

# Verificar sentiment scores corregidos
curl "http://localhost:8080/experiences/" | grep sentiment_score
```

**Criterios de Salud v3.2:**
- ✅ API responde en < 2 segundos
- ✅ MongoDB conectada y accesible
- ✅ Colecciones con datos (experiences > 100, reviews > 1000)
- ✅ Sentiment scores != 0.00
- ✅ Bot conecta con API sin errores

### 5.3. Monitoreo Automatizado

**Alerting Rules:**
```yaml
groups:
  - name: tui-agent-alerts
    rules:
      - alert: APIDown
        expr: up{job="tui-agent-api"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "TUI Agent API is down"
          
      - alert: LowSentimentScores
        expr: avg(sentiment_score) < 0.1
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Sentiment scores suspiciously low - check pipeline"
```

---

**Este documento refleja todas las correcciones críticas implementadas en TUI Agent v3.2 para garantizar un despliegue exitoso.**