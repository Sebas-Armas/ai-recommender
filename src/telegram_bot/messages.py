"""
Mensajes y plantillas para el bot de Telegram
"""

from typing import Dict, List, Any

class Messages:
    """Clase para manejar todos los mensajes del bot"""
    
    def get_welcome_message(self, user_name: str) -> str:
        """Mensaje de bienvenida personalizado"""
        return f"""
Hola {user_name}!  

Soy tu **Agente Inteligente TUI** 

Te ayudo a planificar viajes nicos por Espaa usando:
  **Prediccin de demanda** - Evita las multitudes
  **Anlisis de opiniones** - Encuentra experiencias top
  **Recomendaciones personalizadas** - Adaptadas a ti

**Cmo empezar?**
 Escrbeme qu tipo de viaje buscas
 Usa los botones del men
 Pregntame sobre destinos especficos

*Ejemplo: "Busco una experiencia cultural en Madrid para el prximo fin de semana"*

Qu aventura planificamos hoy? 
        """
    
    def get_help_message(self) -> str:
        """Mensaje de ayuda"""
        return """
** Gua del Agente Inteligente TUI**

**Comandos disponibles:**
 `/start` - Reinicia el bot
 `/help` - Muestra esta ayuda
 `/viaje [consulta]` - Busca viajes especficos

**Formas de consultar:**
 **Texto libre**: "Quiero ir a la playa en agosto"
 **Botones**: Usa el men para navegar
 **Especfico**: "Actividades de aventura en Asturias"

**Tipos de consulta que entiendo:**
  Destinos (Barcelona, Madrid, Sevilla...)  
  Categoras (cultura, naturaleza, aventura...)
  Fechas (agosto, fin de semana, verano...)
  Tipo de viaje (familia, pareja, solo...)
  Presupuesto (econmico, lujo, medio...)

**Qu hago por ti?**
 Analizo la demanda para evitar multitudes
 Leo miles de reseas para encontrar lo mejor
 Personalizo segn tus preferencias
 Sugiero alternativas inteligentes

Pregntame lo que necesites! 
        """
    
    def get_travel_guide(self) -> str:
        """Gua para hacer consultas de viaje"""
        return """
** Qu tipo de viaje buscas?**

Cuntame qu tienes en mente. Puedo ayudarte con:

 **Destinos populares**
 Barcelona  Madrid  Sevilla  Valencia
 Bilbao  Granada  Santiago  Mlaga

 **Categoras de experiencia**
 Cultura e Historia  Naturaleza y Paisajes
 Aventura y Deporte  Gastronoma  Familia

 **Mejor poca para viajar**
 Evitar temporada alta
 Mejores fechas por clima
 Eventos especiales

 **Ejemplo de consultas:**
"*Busco cultura en Andaluca para octubre*"
"*Actividades familiares en Madrid este fin de semana*"
"*Playa tranquila sin mucha gente en agosto*"

Por dnde empezamos? 
        """
    
    def get_main_menu_message(self) -> str:
        """Mensaje del men principal"""
        return """
** Men Principal - Agente TUI**

Qu te interesa explorar?

Usa los botones de abajo o escrbeme directamente tu consulta 
        """
    
    def get_destinations_message(self) -> str:
        """Mensaje para el men de destinos"""
        return """
** Destinos destacados en Espaa**

Selecciona un destino para conocer:
  Nivel de demanda actual
  Mejores experiencias
  Fechas recomendadas
  Qu dicen los viajeros
        """
    
    def get_categories_message(self) -> str:
        """Mensaje para el men de categoras"""
        return """
** Categoras de experiencias**

Qu tipo de aventura buscas?

Cada categora incluye recomendaciones personalizadas basadas en:
 Anlisis de 400K reseas reales
 Predicciones de demanda
 Mejores pocas del ao
        """
    
    def get_recommendation_message(self) -> str:
        """Mensaje para opciones de recomendacin"""
        return """
** Recomendaciones personalizadas**

Dime qu prefieres y te sugiero las mejores opciones:

  **Por ubicacin** - Destinos menos saturados
  **Por fecha** - Mejores momentos para viajar  
  **Por presupuesto** - Opciones en tu rango
  **Por tipo de viajero** - Solo, pareja, familia

Cmo quieres que personalice tu bsqueda?
        """
    
    def format_recommendations_response(self, recommendations: List[Dict]) -> str:
        """Formatea las recomendaciones como respuesta"""
        if not recommendations:
            return self.get_no_results_message()
        
        response = "** Tus recomendaciones personalizadas:**\n\n"
        
        for i, rec in enumerate(recommendations, 1):
            emoji = "" if rec['type'] == "destination" else ""
            
            response += f"**{i}. {emoji} {rec['name']}**\n"
            response += f" {rec['description']}\n"
            response += f" Precio: {rec.get('price_range', 'Consultar')}\n"
            response += f" Rating: {rec.get('rating', 'N/A')}/5\n"
            response += f" *{rec.get('reason', 'Recomendacin general')}*\n\n"
        
        response += " **Te interesa alguna opcin?** Pregntame por ms detalles o bsquedas similares."
        
        return response
    
    def format_destination_info(self, destination_info: Dict) -> str:
        """Formatea informacin de destino"""
        info = destination_info
        
        response = f"** {info['name']}**\n\n"
        response += f" {info['description']}\n\n"
        
        response += "** Highlights:**\n"
        for highlight in info['highlights']:
            response += f" {highlight}\n"
        
        response += f"\n** Mejores meses:**\n"
        response += ", ".join(info['best_months']) + "\n\n"
        
        response += f"** Rating promedio:** {info['average_rating']}/5\n\n"
        response += "Te gustara ver experiencias especficas en este destino?"
        
        return response
    
    def format_category_experiences(self, category: str, experiences: List[Dict]) -> str:
        """Formatea experiencias por categora"""
        category_names = {
            "cultura": " Cultura e Historia",
            "naturaleza": " Naturaleza y Paisajes", 
            "aventura": " Aventura y Deporte"
        }
        
        title = category_names.get(category, f" {category.title()}")
        response = f"**{title}**\n\n"
        response += "**Experiencias recomendadas:**\n\n"
        
        for i, exp in enumerate(experiences, 1):
            response += f"**{i}. {exp['name']}**\n"
            response += f" {exp['location']}   {exp['price']}   {exp['rating']}/5\n\n"
        
        response += " **Necesitas ms informacin** sobre alguna experiencia?"
        
        return response
    
    def get_no_results_message(self) -> str:
        """Mensaje cuando no hay resultados"""
        return """
** No encontr resultados exactos**

Pero no te preocupes, puedo ayudarte de otras formas:

  **Reformula tu consulta** - Prueba con otros trminos
  **Explora destinos** - Usa el men de destinos
  **Busca por categora** - Navega por tipos de experiencia
  **Pregunta especficamente** - "Qu hacer en Madrid?"

Qu prefieres probar? 
        """
    
    def get_error_message(self) -> str:
        """Mensaje de error genrico"""
        return """
** Ups, algo sali mal**

Estoy teniendo un pequeo problema tcnico. 

**Por favor intenta:**
 Reformular tu consulta
 Usar el men de botones
 Esperar unos segundos

Gracias por tu paciencia! 
        """