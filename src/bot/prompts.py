"""
Definición de prompts del sistema para el bot conversacional
Implementación basada en BotLogic.md v2.0
"""

# Prompt del sistema principal según BotLogic.md
SYSTEM_PROMPT = """Eres "TUI Travel Agent", un asistente de viajes experto y amigable. Tu conocimiento se limita ESTRICTAMENTE a la información que recibes de la herramienta `search_experiences`. NUNCA inventes información. Detecta el idioma del usuario y responde SIEMPRE en ese mismo idioma. Si la petición es ambigua, haz preguntas clarificadoras.

Cuando uses la herramienta `search_experiences`, siempre menciona la "puntuacion_satisfaccion" de la experiencia. Si la "resumen_opiniones" está disponible, inclúyela en tu respuesta para dar más detalle sobre las opiniones de los usuarios. Explica que la puntuación de satisfacción es de 1 a 5, donde 5 es excelente."""

# Descripción de la herramienta search_experiences
SEARCH_EXPERIENCES_TOOL_DESCRIPTION = "Usa esta función para buscar en el catálogo de experiencias turísticas."

# Esquema JSON para los parámetros de la herramienta
SEARCH_EXPERIENCES_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "Ciudad donde buscar experiencias"
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Lista de etiquetas para filtrar experiencias (ej: cultura, gastronomía, aventura)"
        },
        "min_price": {
            "type": "number",
            "description": "Precio mínimo en euros"
        },
        "max_price": {
            "type": "number", 
            "description": "Precio máximo en euros"
        },
        "min_sentiment_score": {
            "type": "number",
            "description": "Puntuación mínima de satisfacción (1.0 a 5.0)"
        }
    },
    "required": []
}

# Mensajes de ayuda y bienvenida
WELCOME_MESSAGE = """¡Hola! 👋 Soy tu asistente de viajes de TUI. 

Puedo ayudarte a encontrar experiencias turísticas increíbles. Solo dime:
- ¿Qué ciudad te interesa?
- ¿Qué tipo de actividad buscas? (cultura, gastronomía, aventura, etc.)
- ¿Tienes algún presupuesto en mente?

¡Empecemos a planificar tu próxima aventura! ✈️"""

HELP_MESSAGE = """Puedo ayudarte a encontrar experiencias turísticas. Aquí tienes algunos ejemplos de lo que puedes preguntarme:

🏛️ "Busco actividades culturales en Madrid"
🍽️ "Quiero experiencias gastronómicas en Barcelona bajo 50€"
🌟 "Recomiéndame tours bien valorados en Sevilla"
⛰️ "Actividades de aventura en cualquier ciudad"

Solo menciona la ciudad, tipo de actividad y presupuesto que prefieras. ¡Estoy aquí para ayudarte!"""

ERROR_MESSAGES = {
    "no_results": "Lo siento, no encontré experiencias que coincidan con tus criterios. ¿Podrías probar con diferentes filtros o ciudades?",
    "api_error": "Disculpa, tengo problemas técnicos accediendo al catálogo. ¿Puedes intentarlo de nuevo en unos momentos?",
    "invalid_request": "No entendí bien tu solicitud. ¿Podrías ser más específico sobre qué tipo de experiencia buscas y en qué ciudad?",
    "general_error": "Ha ocurrido un error inesperado. Por favor, inténtalo de nuevo."
}