# 🤖 TUI Travel Agent v3.1: Asistente de Viajes Multiidioma Universal

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116+-green.svg)](https://fastapi.tiangolo.com)
[![MongoDB](https://img.shields.io/badge/MongoDB-Dynamic%20Recognition-green.svg)](https://mongodb.com)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-blue.svg)](https://core.telegram.org/bots/api)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-LLM%20Multilingual-blue.svg)](https://ai.google.dev)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**TUI Travel Agent v3.1** es un asistente de viajes virtual e inteligente diseñado para revolucionar la planificación de viajes a España. Funciona como un agente de viajes personal disponible 24/7 en Telegram, capaz de comunicarse en más de 50 idiomas y ofrecer recomendaciones para las 52 provincias y territorios españoles.

Este proyecto integra una pila de tecnologías de IA de vanguardia para ofrecer una experiencia de usuario fluida, personalizada y sin barreras idiomáticas.

## 🎯 Características Clave de la v3.1

- **🌍 Soporte Multiidioma Universal**: Gracias a la integración con **Google Gemini AI**, el bot detecta automáticamente el idioma del usuario (más de 50 soportados) y mantiene toda la conversación en ese idioma, incluyendo la traducción de recomendaciones.

- **🗺️ Cobertura Total de España**: El sistema reconoce y ofrece recomendaciones para las **50 provincias españolas y las 2 ciudades autónomas (Ceuta y Melilla)**. Esta funcionalidad es dinámica y se gestiona a través de una base de datos **MongoDB**.

- **🧠 Inteligencia Artificial Avanzada**: 
  - **Procesamiento de Lenguaje Natural (NLP)**: Impulsado por Google Gemini para entender consultas complejas y conversacionales.
  - **Análisis de Sentimiento**: Utiliza un modelo **BERT (RoBERTa)** para analizar las preferencias implícitas del usuario.
  - **Predicción de Demanda**: Emplea modelos **Prophet** para sugerir los mejores momentos para viajar.
  - **Motor de Recomendaciones**: Un sistema híbrido **TF-IDF** ofrece sugerencias de experiencias personalizadas.

- **🤖 Interfaz Conversacional Intuitiva**: Accesible a través de un bot de **Telegram** que permite una interacción natural y fluida.

- **🏗️ Arquitectura Escalable**: Construido sobre una arquitectura de microservicios con **FastAPI**, garantizando un sistema robusto y de alto rendimiento.

## 🚀 Quick Start

### Prerequisitos

- Python 3.10 o superior.
- Acceso a una instancia de MongoDB (local o remota).
- Una clave de API de Google Gemini (para la funcionalidad multiidioma completa).
- Un token de bot de Telegram (obtenido de @BotFather).

### Instalación y Ejecución

1.  **Clonar el Repositorio**:
    ```bash
    git clone <URL_DEL_REPOSITORIO>
    cd TUI_Agent
    ```

2.  **Configurar el Entorno**:
    - Activa el entorno virtual: `.\E_TFM_Optimal\Scripts\Activate.ps1`
    - Instala las dependencias: `pip install -r requirements.txt`
    - Configura tus claves y URIs en el archivo `.env` (creado a partir de `.env.example`).

3.  **Ejecutar el Sistema**:
    El sistema consta de dos componentes principales que deben ejecutarse en terminales separadas:

    - **Terminal 1: Iniciar la API Backend**
      ```bash
      uvicorn src.api.main:app --host 0.0.0.0 --port 8080
      ```
    - **Terminal 2: Iniciar el Bot de Telegram**
      ```bash
      python src/bot/main.py
      ```

4.  **Interactuar con el Bot**: Busca tu bot en Telegram y comienza a planificar tu viaje en tu idioma preferido.

## 📚 Documentación Detallada

Para una comprensión más profunda del proyecto, consulta las siguientes guías:

- **Para empezar**: [Guía de Inicio Rápido para Usuarios No Técnicos](./getting-started/quick-start-for-non-technical.md)
- **Arquitectura**: [Visión General de la Arquitectura v3.1](./architecture/architecture-v3.1.md)
- **Desarrollo**: [Guía de Desarrollo v3.1](./development/development-guide-v3.1.md)
- **Modelos de Datos**: [Esquema de Datos de MongoDB v3.1](./data-management/data-model-schema-v3.1.md)
- **Modelos de ML**: [Guía de Modelos de Machine Learning v3.1](./machine-learning/ml-models-v3.1.md)
- **Pruebas**: [Guía de Pruebas de QA v3.1](./testing/qa-testing-guide-v3.1.md)
