# 🎓 Guía de Inicio Rápido para Usuarios No Técnicos (v3.1)

**Objetivo:** Entender, ejecutar y presentar el proyecto TUI Travel Agent v3.1 sin necesidad de conocimientos técnicos previos.

---

## 🎯 ¿Qué es TUI Agent v3.1?

En palabras sencillas, hemos creado un **asistente de viajes virtual e inteligente** que vive en Telegram. Su misión es ayudar a cualquier persona, de cualquier parte del mundo, a planificar un viaje por España.

Piensa en él como un **agente de viajes personal que habla más de 50 idiomas** y está disponible 24/7 en tu móvil.

### ¿Cómo Funciona?

1.  **El usuario escribe en su idioma**: Un turista de Japón puede escribir en japonés, uno de Alemania en alemán, etc.
2.  **El bot detecta el idioma**: Utiliza la IA de Google (Gemini) para saber en qué idioma le están hablando.
3.  **Entiende la petición**: Analiza el mensaje para saber qué busca el usuario (playa, cultura, aventura...) y dónde (reconoce las 50 provincias de España y las 2 ciudades autónomas).
4.  **Busca las mejores opciones**: Consulta su base de datos (MongoDB) con miles de experiencias y las filtra.
5.  **Responde en el idioma del usuario**: Ofrece recomendaciones personalizadas, traducidas de forma inteligente al idioma original del usuario.

---

## 🚀 Cómo Poner en Marcha el Sistema

**Importante**: No necesitas programar. El sistema ya está completo, solo tienes que "encenderlo" siguiendo estos pasos.

### Paso 1: Preparar tu Ordenador (5 min)

- **Verifica Python**: Asegúrate de que tienes instalada la versión 3.10. Para ello, abre una terminal (`cmd` o `PowerShell`) y escribe `python --version`. Debe devolver `Python 3.10.x`.
- **Navega a la Carpeta**: Asegúrate de que estás en el directorio principal del proyecto: `D:\TUI_Agent`.

### Paso 2: Activar el Entorno Virtual (1 min)

En la misma terminal, dentro de `D:\TUI_Agent`, ejecuta este comando para activar el entorno que contiene todas las herramientas necesarias:

```powershell
.\E_TFM_Optimal\Scripts\Activate.ps1
```

Verás `(E_TFM_Optimal)` al principio de la línea de la terminal, lo que indica que el entorno está activo.

### Paso 3: Ejecutar el Sistema (2 min)

El sistema se compone de dos partes que deben ejecutarse al mismo tiempo en **dos terminales diferentes**.

**Terminal 1: Inicia la API (el "cerebro")**

```powershell
# Desde D:\TUI_Agent
uvicorn src.api.main:app --host 0.0.0.0 --port 8080
```

**Terminal 2: Inicia el Bot (el "asistente")**

```powershell
# Desde D:\TUI_Agent
set PYTHONIOENCODING=UTF-8
python src\bot\main.py
```

¡Listo! El bot ya está funcionando en Telegram y conectado a su cerebro.

### Paso 4: Probar el Bot

Abre Telegram y busca tu bot (`@tui_travel_agent_bot`). Puedes probar las siguientes funcionalidades clave:

- **Multiidioma**: `I want to visit Barcelona` o `Je cherche nature en Galicia`.
- **Cobertura Nacional**: `Busco cultura en Canarias` o `Aventura en el País Vasco`.
- **Conversación Natural**: `Quiero una playa tranquila y barata para agosto`.

---

## 🎤 Cómo Explicarlo a un Jurado o Cliente

### Elementos Únicos y Frases Poderosas

- **"Hemos creado el primer asistente de viajes verdaderamente universal para España."**
- **"Mientras otros sistemas cubren 5 o 6 ciudades, nosotros cubrimos las 52 provincias y territorios de España."**
- **"Rompemos la barrera del idioma: un turista japonés puede planificar un viaje a Asturias en su idioma nativo, algo que antes era imposible."**
- **"Utilizamos la tecnología de IA más avanzada de Google (Gemini) para ofrecer una experiencia conversacional que no se limita a comandos, sino que entiende la intención real del viajero."**
- **"Nuestro sistema no solo recomienda, sino que también analiza miles de opiniones con IA para medir la satisfacción real y predice la demanda para evitar aglomeraciones."**

### Estructura de Presentación Sugerida

1.  **Introducción Impactante**: Presenta el proyecto como la solución definitiva a las barreras del turismo en España (idioma y desconocimiento geográfico).
2.  **El Problema Real**: Explica cómo el 89% de los turistas no hispanohablantes se pierden la mayor parte de España.
3.  **Nuestra Solución Tecnológica**: Describe los pilares de la IA (Gemini, MongoDB, BERT, Prophet) de forma sencilla.
4.  **Demo en Vivo**: Realiza pruebas con ejemplos en varios idiomas y con provincias poco comunes para demostrar la potencia del sistema.
5.  **Impacto y Visión a Futuro**: Muestra las métricas de rendimiento y el potencial de negocio (escalabilidad a otros países, nuevas funcionalidades).

---

## 🆘 Solución de Problemas Comunes

- **El bot no responde**: Asegúrate de que tanto la **API** como el **Bot** se están ejecutando en sus respectivas terminales.
- **Error de `MONGODB_URI`**: Verifica que el archivo `.env` está correctamente configurado con la cadena de conexión a MongoDB. Si no, el sistema funcionará en un modo de simulación limitado.
- **Error de `GEMINI_API_KEY`**: Comprueba la clave en el archivo `.env`. Sin ella, el soporte multiidioma se verá reducido a un sistema de fallback menos preciso.
