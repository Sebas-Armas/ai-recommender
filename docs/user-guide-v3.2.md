# 📝 Guía de Usuario - TUI Agent v3.2

**Versión:** 3.2 - Sistema Multiidioma Universal LLM - Completamente Funcional  
**Fecha:** 2025-08-09  
**Propósito:** Proporcionar a los usuarios finales una guía completa sobre cómo interactuar con el TUI Agent v3.2, ahora completamente funcional con todas las correcciones críticas implementadas.

**🆕 Novedades v3.2 para Usuarios:**
- ✅ **Sistema 100% Funcional**: Bot responde sin "pensando" infinito
- 🌍 **50+ Idiomas**: Detección y respuesta automática en tu idioma
- 🗺️ **52 Provincias Españolas**: Canarias, Mallorca, Asturias funcionando correctamente
- 🤖 **IA Avanzada**: Análisis de sentimiento y recomendaciones inteligentes

---

## 1. Introducción al TUI Agent

¡Bienvenido a TUI Agent v3.2! Somos tu asistente de viajes personal e inteligente, **ahora completamente funcional** tras las correcciones críticas implementadas. Estamos diseñados para ayudarte a descubrir las mejores experiencias en toda España con **IA avanzada**, **detección automática de idioma** en más de 50 idiomas, y **cobertura total** de las 52 provincias y territorios españoles.

### 🆕 ¿Qué puedes hacer con TUI Agent v3.2?

-   **🌍 Conversar en tu idioma nativo**: Detección automática en 50+ idiomas con IA
-   **🗺️ Descubrir TODA España**: 52 provincias y territorios reconocidos correctamente
-   **🤖 Recomendaciones con IA**: Análisis de sentimiento real + predicciones de demanda
-   **⚡ Respuestas instantáneas**: Sin "pensando" infinito - sistema completamente funcional
-   **🔧 Sistema corregido**: Todos los bugs críticos de versiones anteriores solucionados

## 2. Uso del Bot de Telegram

La forma más fácil de interactuar con TUI Agent es a través de nuestro bot de Telegram.

### 2.1. Primeros Pasos

1.  **Encuentra el bot**: Busca `@tui_travel_agent_bot` en Telegram
2.  **Inicia la conversación**: Envía el comando `/start`
3.  **🆕 Nuevo en v3.2**: El bot detectará automáticamente tu idioma desde el primer mensaje

El bot te dará la bienvenida personalizada y responderá en tu idioma detectado. **Ya no hay "pensando" infinito** - las respuestas son inmediatas y precisas.

### 2.2. Comandos Principales

-   `/start`: Inicia o reinicia la conversación
-   `/help`: Muestra un mensaje de ayuda con los comandos disponibles
-   `/clear`: Borra tu historial de conversación para empezar de cero

### 2.3. Conversando con el Bot

Puedes hablar con el bot como lo harías con una persona. ¡No necesitas saber comandos!

**🆕 Ejemplos de Consultas v3.2 (Multiidioma - TODAS FUNCIONAN):**

-   **🇺🇸 Búsqueda simple (inglés)**:
    > `I want to visit Madrid`
    
    *Respuesta automática en inglés con recomendaciones de Madrid*

-   **🇫🇷 Búsqueda con categoría (francés)**:
    > `Je cherche des expériences de gastronomie en Andalousie`
    
    *Respuesta en francés con experiencias gastronómicas de Andalucía*

-   **🇪🇸 Búsqueda con filtros (español)**:
    > `Busco algo de aventura en el País Vasco por menos de 100 euros`
    
    *Respuesta en español con aventuras económicas del País Vasco*

-   **🇩🇪 Consulta temporal (alemán)**:
    > `Wann ist die beste Zeit, um die Kanarischen Inseln zu besuchen?`
    
    *Respuesta en alemán con predicción de demanda para Canarias*

-   **🆕 CORREGIDO v3.2 - Provincias que antes fallaban:**
    > `Busco cultura en Canarias` ✅ **Ahora funciona** (antes iba a Barcelona)
    > `I want beaches in Mallorca` ✅ **Reconoce Mallorca correctamente**
    > `Qué ver en Asturias` ✅ **Asturias reconocida sin problemas**

### 2.4. Consejos para Obtener las Mejores Recomendaciones

-   **🆕 Habla en tu idioma nativo**: El sistema detecta automáticamente y responde en tu idioma
-   **Sé específico**: Cuanta más información proporciones (intereses, presupuesto, fechas, número de personas), mejores serán las recomendaciones
-   **Usa un lenguaje natural**: No es necesario que uses palabras clave. Simplemente escribe lo que buscas
-   **Menciona provincias específicas**: "Canarias", "Mallorca", "Asturias" ahora funcionan perfectamente
-   **Pide aclaraciones**: Si una recomendación no te convence, puedes preguntar "¿tienes algo más tranquilo?" o "¿y algo más barato?"
-   **🆕 Respuestas instantáneas**: Ya no hay "pensando" infinito - las respuestas son rápidas y precisas

## 3. Uso de la API REST (Para Usuarios Técnicos)

Si eres un desarrollador, puedes interactuar directamente con nuestra API para integrar nuestros datos en tus propias aplicaciones.

-   **Documentación Interactiva**: [http://localhost:8080/docs](http://localhost:8080/docs) (cuando se ejecuta localmente)

### Endpoint Principal: `GET /experiences/`

Este endpoint te permite buscar y filtrar experiencias. Acepta los siguientes parámetros:

-   `city` (string): Filtra por ciudad
-   `tags` (array de strings): Filtra por categorías o etiquetas
-   `min_price` / `max_price` (float): Filtra por rango de precios
-   `min_sentiment_score` (float): Filtra por la puntuación mínima de satisfacción
-   `limit` (integer): Limita el número de resultados

**Ejemplo de consulta**:

```bash
curl -X GET "http://localhost:8080/experiences/?city=Sevilla&tags=cultura&max_price=50"
```

### 🆕 Health Check v3.2:

```bash
curl -X GET "http://localhost:8080/health"
```

Respuesta esperada:
```json
{
  "status": "healthy",
  "mongodb": "connected", 
  "experiences_count": 1250,
  "version": "3.2.0"
}
```

## 4. Preguntas Frecuentes (FAQ) v3.2

-   **¿Es gratis?**
    Sí, el uso del bot TUI Agent v3.2 es completamente gratuito.

-   **🆕 ¿Por qué v3.2 es mejor que versiones anteriores?**
    v3.2 corrige todos los bugs críticos: sentiment analysis funcional, reconocimiento de 52 provincias, arquitectura dual estable, sin "pensando" infinito.

-   **¿Cómo se manejan mis datos?**
    Tu privacidad es importante. Solo almacenamos el historial de conversación de forma anónima para mejorar el servicio, y puedes borrarlo en cualquier momento con `/clear`.

-   **¿El bot puede hacer reservas por mí?**
    Actualmente, el bot proporciona información y recomendaciones con análisis de sentimiento real. Para las reservas, te dirigirá al sitio del proveedor.

-   **🆕 ¿Qué idiomas soporta realmente?**
    Más de 50 idiomas con detección automática usando Google Gemini AI. Si Gemini no está disponible, el sistema tiene fallback para idiomas principales.

-   **🆕 ¿Por qué antes Canarias me llevaba a Barcelona?**
    Ese era un bug crítico de reconocimiento geográfico que fue completamente corregido en v3.2. Ahora todas las 52 provincias españolas son reconocidas correctamente.

-   **¿Qué pasa si el bot no responde o dice "pensando"?**
    En v3.2 esto NO debería ocurrir. Si pasa, significa que el sistema backend no está funcionando correctamente. El bot ahora responde inmediatamente.

-   **¿Cómo sé que las recomendaciones son de calidad?**
    v3.2 utiliza análisis de sentimiento real con modelo BERT (scores 0.2-0.8), predicción de demanda Prophet, y recomendaciones TF-IDF. Todos los algoritmos están funcionando correctamente.

## 5. 🆕 Indicadores de Que v3.2 Está Funcionando Correctamente

### ✅ Señales de Sistema Saludable:

-   Bot responde inmediatamente (sin "pensando" prolongado)
-   Detecta tu idioma automáticamente desde el primer mensaje
-   Reconoce "Canarias", "Mallorca", "Asturias" y otras provincias
-   Proporciona recomendaciones específicas y coherentes
-   Mantiene conversación fluida en tu idioma

### 🚨 Señales de Problema (reportar):

-   Bot se queda "pensando" por más de 10 segundos
-   No detecta el idioma o responde en idioma incorrecto
-   "Canarias" te lleva a Barcelona u otras provincias incorrectas
-   Respuestas genéricas o sin sentido
-   Errores de conexión constantes

---

**TUI Agent v3.2 está diseñado para ser tu compañero de viajes más inteligente y confiable. ¡Explora España como nunca antes!**