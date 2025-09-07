# 🚀 Guía de Despliegue - TUI Agent v3.1

**Versión:** 3.1 - Sistema Multiidioma Universal LLM  
**Fecha:** 2025-08-08  
**Propósito:** Proporcionar instrucciones detalladas para desplegar el sistema TUI Agent v3.1 en diferentes entornos, desde un entorno local para desarrollo hasta un entorno de producción de alta disponibilidad.

---

## 1. Estrategias de Despliegue

El sistema está diseñado para ser desplegado en múltiples entornos, cada uno con sus propias características:

-   **Entorno Local**: Para desarrollo y pruebas rápidas. Todos los servicios se ejecutan en una sola máquina.
-   **Entorno de Staging**: Una réplica del entorno de producción para realizar pruebas de integración y QA antes de pasar a producción.
-   **Entorno de Producción**: Infraestructura de alta disponibilidad, escalable y monitorizada para servir a los usuarios finales.

Se recomienda una estrategia de despliegue **Blue-Green** para las actualizaciones en producción, lo que permite minimizar el tiempo de inactividad y realizar un rollback instantáneo si es necesario.

## 2. Requisitos de Infraestructura

| Recurso | Desarrollo Local | Producción (Recomendado) |
|---|---|---|
| **vCPU** | 4+ cores | 8+ cores (distribuidos) |
| **RAM** | 8+ GB | 16+ GB |
| **Almacenamiento** | 50+ GB | 500+ GB (SSD) |
| **Base de Datos** | MongoDB (local/Docker) | Cluster de MongoDB (Replica Set) |
| **Red** | Localhost | Balanceador de carga, red privada | 

## 3. Despliegue Local (Para Desarrollo y Pruebas)

Este es el método más rápido para poner en marcha el sistema en una máquina de desarrollo.

### 3.1. Prerrequisitos

-   Python 3.10.x
-   Git
-   MongoDB instalado y en ejecución (o Docker para ejecutar un contenedor de MongoDB).
-   Credenciales para Telegram y Google Gemini.

### 3.2. Pasos de Despliegue Local

1.  **Clonar y Configurar**:
    -   Clona el repositorio.
    -   Activa el entorno virtual: `.\E_TFM_Optimal\Scripts\Activate.ps1`
    -   Instala las dependencias: `pip install -r requirements.txt`
    -   Configura el archivo `.env` con tus credenciales.

2.  **Ejecutar el Pipeline de Datos**:
    -   Asegúrate de que tu MongoDB esté accesible.
    -   Ejecuta el pipeline para poblar la base de datos:
        ```bash
        python run_pipeline.py
        ```

3.  **Iniciar los Servicios**:
    Necesitarás dos terminales separadas (con el entorno virtual activado).

    -   **Terminal 1: API Backend**
        ```bash
        uvicorn src.api.main:app --host 0.0.0.0 --port 8080
        ```

    -   **Terminal 2: Bot de Telegram**
        ```bash
        python src/bot/main.py
        ```

En este punto, el sistema completo estará funcionando en tu máquina local.

## 4. Despliegue en Producción (con Docker)

Para un entorno de producción, se recomienda encarecidamente utilizar contenedores para aislar y gestionar los servicios. Aunque no se proporciona un `docker-compose.yml` en el proyecto, a continuación se describe la estrategia recomendada.

### 4.1. Creación de Imágenes Docker

Se necesitarían tres Dockerfiles distintos:

-   `Dockerfile.api`: Para la API de FastAPI.
-   `Dockerfile.bot`: Para el bot de Telegram.
-   `Dockerfile.pipeline`: Para la ejecución programada del pipeline de datos.

Estos archivos se basarían en una imagen de Python 3.10, copiarían el código fuente relevante y las dependencias, y definirían el comando de inicio para cada servicio.

### 4.2. Orquestación con Docker Compose (Ejemplo)

Un archivo `docker-compose.yml` para producción orquestaría los servicios:

```yaml
version: '3.8'
services:
  mongodb:
    image: mongo:7.0
    volumes:
      - mongo_data:/data/db
    # ... configuración de réplica y seguridad

  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    ports:
      - "8080:8080"
    depends_on:
      - mongodb
    environment:
      - MONGODB_URI=mongodb://mongodb:27017/tui_agent
      # ... otras variables de entorno desde un archivo de secretos

  bot:
    build:
      context: .
      dockerfile: Dockerfile.bot
    depends_on:
      - api
    environment:
      - API_URL=http://api:8080
      # ... tokens y claves desde un archivo de secretos

  pipeline:
    build:
      context: .
      dockerfile: Dockerfile.pipeline
    depends_on:
      - mongodb
    # ... configuración para ejecución programada (ej. cron)

volumes:
  mongo_data:
```

### 4.3. Consideraciones de Producción

-   **Gestión de Secretos**: Las claves de API y las credenciales de la base de datos NUNCA deben estar hardcodeadas. Utiliza un sistema de gestión de secretos como HashiCorp Vault, AWS Secrets Manager, o las variables de entorno seguras de tu proveedor de nube.
-   **Base de Datos**: Utiliza un clúster de MongoDB con un Replica Set para garantizar la alta disponibilidad y las copias de seguridad automáticas.
-   **Red**: Despliega los servicios en una red privada. Solo la API o un balanceador de carga debe estar expuesto a Internet.
-   **CI/CD**: Implementa un pipeline de Integración Continua y Despliegue Continuo (CI/CD) con herramientas como GitHub Actions para automatizar las pruebas y los despliegues.

## 5. Monitoreo y Health Checks

La API de TUI Agent v3.1 incluye un endpoint de `health check` para facilitar el monitoreo.

-   **Endpoint**: `GET /health`
-   **Respuesta Exitosa (200 OK)**: Devuelve el estado de los componentes clave (base de datos, modelos de ML, etc.).
-   **Uso**: Configura un sistema de monitoreo (como Prometheus con Grafana o un servicio de nube como AWS CloudWatch) para consultar este endpoint periódicamente y generar alertas si el estado no es "healthy".
