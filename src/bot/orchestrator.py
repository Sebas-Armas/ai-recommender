"""
Orquestador principal del bot conversacional
Implementación basada en BotLogic.md v2.0 usando Google Gemini API
"""
import os
import json
import logging
import requests
from datetime import datetime
from typing import Dict, List, Optional, Any
import google.generativeai as genai
from dotenv import load_dotenv
from pymongo import MongoClient
from urllib.parse import quote_plus

from .prompts import (
    SYSTEM_PROMPT,
    SEARCH_EXPERIENCES_TOOL_DESCRIPTION,
    SEARCH_EXPERIENCES_SCHEMA,
    ERROR_MESSAGES
)

# Importar reconocedor dinámico de provincias y sistema multiidioma
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from src.database.province_recognizer import get_province_recognizer
from src.i18n import get_multilingual_system, detect_language, translate_text, detect_provinces_any_language

# Configurar logging
logger = logging.getLogger(__name__)

# Cargar variables de entorno
load_dotenv()


class TUIBotOrchestrator:
    """
    Orquestador principal que implementa la lógica definida en BotLogic.md
    """
    
    def __init__(self):
        # Configurar API de Gemini
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key or self.gemini_api_key == "your_gemini_api_key_here":
            raise ValueError(
                "❌ GEMINI_API_KEY no configurado correctamente.\n"
                "💡 Para configurar:\n"
                "   1. Obtener API key de Google AI Studio (makersuite.google.com)\n"
                "   2. Editar archivo .env y reemplazar 'your_gemini_api_key_here'\n"
                "   3. Re-ejecutar el bot"
            )
        
        genai.configure(api_key=self.gemini_api_key)
        
        # Configurar modelo según especificación
        self.model_name = "gemini-1.5-flash-latest"
        
        # URL de la API Unificada
        self.api_base_url = "http://localhost:8080"
        
        # Configurar conexión MongoDB para conversaciones
        mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/tui_agent")
        
        # Extraer y codificar credenciales si están presentes en la URI
        if "://" in mongodb_uri and "@" in mongodb_uri:
            # Formato: mongodb://usuario:contraseña@host:puerto/database
            protocol_part, rest = mongodb_uri.split("://", 1)
            if "@" in rest:
                credentials_part, host_part = rest.rsplit("@", 1)
                if ":" in credentials_part:
                    username, password = credentials_part.split(":", 1)
                    # Codificar credenciales para caracteres especiales
                    username_encoded = quote_plus(username)
                    password_encoded = quote_plus(password)
                    mongodb_uri = f"{protocol_part}://{username_encoded}:{password_encoded}@{host_part}"
        
        self.mongo_client = MongoClient(mongodb_uri)
        self.conversations_db = self.mongo_client.tui_agent
        self.conversations_collection = self.conversations_db.conversations
        
        # Definir herramientas según BotLogic.md (actualizado para nueva API)
        self.search_experiences_function = genai.protos.FunctionDeclaration(
            name="search_experiences",
            description=SEARCH_EXPERIENCES_TOOL_DESCRIPTION,
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "city": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="Ciudad donde buscar experiencias"
                    ),
                    "tags": genai.protos.Schema(
                        type=genai.protos.Type.ARRAY,
                        items=genai.protos.Schema(type=genai.protos.Type.STRING),
                        description="Lista de etiquetas para filtrar experiencias (ej: cultura, gastronomía, aventura)"
                    ),
                    "min_price": genai.protos.Schema(
                        type=genai.protos.Type.NUMBER,
                        description="Precio mínimo en euros"
                    ),
                    "max_price": genai.protos.Schema(
                        type=genai.protos.Type.NUMBER,
                        description="Precio máximo en euros"
                    ),
                    "min_sentiment_score": genai.protos.Schema(
                        type=genai.protos.Type.NUMBER,
                        description="Puntuación mínima de satisfacción (1.0 a 5.0)"
                    )
                }
            )
        )
        
        self.tools = [genai.protos.Tool(function_declarations=[self.search_experiences_function])]
        
        # Inicializar modelo con herramientas
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            tools=self.tools,
            system_instruction=SYSTEM_PROMPT
        )
        
        # Cache en memoria para chats activos (mejorado con persistencia)
        self.chat_histories = {}
        
        # Inicializar reconocedor dinámico de provincias
        self.province_recognizer = get_province_recognizer()
        logger.info("Reconocedor dinámico de provincias inicializado")
        
        # Inicializar sistema multiidioma LLM
        self.multilingual_system = get_multilingual_system()
        logger.info("Sistema multiidioma LLM inicializado (50+ idiomas soportados)")
    
    def get_conversation_history(self, user_id: str) -> List[Dict[str, str]]:
        """
        Recuperar historial de conversación desde MongoDB
        
        Args:
            user_id: ID único del usuario
            
        Returns:
            Lista de mensajes del historial o lista vacía si no existe
        """
        try:
            conversation_doc = self.conversations_collection.find_one({"user_id": user_id})
            if conversation_doc:
                logger.debug(f"Historial cargado para usuario {user_id}: {len(conversation_doc['history'])} mensajes")
                return conversation_doc["history"]
            else:
                logger.debug(f"No se encontró historial para usuario {user_id}")
                return []
        except Exception as e:
            logger.error(f"Error cargando historial para {user_id}: {e}")
            return []
    
    def save_conversation_history(self, user_id: str, history: List[Dict[str, str]]):
        """
        Guardar historial de conversación en MongoDB
        
        Args:
            user_id: ID único del usuario
            history: Lista completa de mensajes de la conversación
        """
        try:
            conversation_doc = {
                "user_id": user_id,
                "history": history,
                "last_updated": datetime.utcnow()
            }
            
            result = self.conversations_collection.update_one(
                {"user_id": user_id},
                {"$set": conversation_doc},
                upsert=True
            )
            
            if result.upserted_id:
                logger.debug(f"Nueva conversación creada para usuario {user_id}")
            else:
                logger.debug(f"Conversación actualizada para usuario {user_id}: {len(history)} mensajes")
                
        except Exception as e:
            logger.error(f"Error guardando historial para {user_id}: {e}")
    
    def _analyze_user_intent(self, user_message: str) -> Dict[str, any]:
        """
        Analizar intención del usuario usando reconocimiento dinámico y multiidioma
        
        Args:
            user_message: Mensaje del usuario
            
        Returns:
            Diccionario con análisis de intención
        """
        analysis = {
            "provinces": [],
            "categories": [],
            "is_spanish_territory": False,
            "has_location": False,
            "location_type": "unknown",
            "user_language": "es",
            "language_confidence": 0.0,
            "provinces_multilingual": []
        }
        
        try:
            # 1. Detectar idioma del usuario usando LLM
            user_language, confidence = detect_language(user_message)
            analysis["user_language"] = user_language
            analysis["language_confidence"] = confidence
            logger.info(f"Idioma detectado: {user_language} (confianza: {confidence:.2f})")
            
            # 2. Reconocer provincias usando el sistema multiidioma LLM
            provinces_llm = detect_provinces_any_language(user_message)
            analysis["provinces_multilingual"] = provinces_llm
            
            # 3. Reconocer provincias usando el reconocedor tradicional (fallback)
            provinces = self.province_recognizer.recognize_provinces_in_text(user_message)
            analysis["provinces"] = provinces
            
            # 4. Combinar resultados (LLM tiene prioridad)
            all_provinces = list(set(provinces_llm + provinces))
            analysis["provinces"] = all_provinces
            
            # 5. Reconocer categorías mencionadas
            categories = self.province_recognizer.recognize_categories_in_text(user_message)
            analysis["categories"] = categories
            
            # 6. Verificar si es territorio español
            analysis["is_spanish_territory"] = self.province_recognizer.is_spanish_territory(user_message)
            analysis["has_location"] = len(all_provinces) > 0
            
            if len(all_provinces) > 0:
                analysis["location_type"] = "spanish_province"
            elif analysis["is_spanish_territory"]:
                analysis["location_type"] = "spanish_general"
            else:
                # Buscar indicios de ubicaciones no españolas (multiidioma)
                international_keywords = [
                    # Español
                    "francia", "italia", "portugal", "alemania", "reino unido", "paris", "roma", "lisboa",
                    # Inglés
                    "france", "italy", "portugal", "germany", "united kingdom", "paris", "rome", "lisbon",
                    # Francés
                    "france", "italie", "portugal", "allemagne", "royaume-uni", "paris", "rome", "lisbonne"
                ]
                text_lower = user_message.lower()
                for keyword in international_keywords:
                    if keyword in text_lower:
                        analysis["location_type"] = "international"
                        break
            
            logger.info(f"Análisis de intención multiidioma: {analysis}")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analizando intención: {e}")
            return analysis
    
    def _enrich_message_with_context(self, user_message: str, intent_analysis: Dict) -> str:
        """
        Enriquecer mensaje del usuario con contexto de provincias, categorías e idioma
        
        Args:
            user_message: Mensaje original del usuario
            intent_analysis: Análisis de intención previo
            
        Returns:
            Mensaje enriquecido con contexto adicional
        """
        try:
            context_parts = [user_message]
            
            # Añadir información de idioma detectado
            user_language = intent_analysis.get("user_language", "es")
            language_confidence = intent_analysis.get("language_confidence", 0.0)
            if user_language != "es":
                language_name = self.multilingual_system.LANGUAGE_NAMES.get(user_language, user_language)
                context_parts.append(f"\n[CONTEXTO MULTIIDIOMA - Usuario escribe en {language_name} ({user_language}). Responder en el mismo idioma.]")
            
            # Añadir información de provincias detectadas (LLM + tradicional)
            if intent_analysis["provinces"]:
                province_info = []
                for province_code in intent_analysis["provinces"]:
                    province_data = self.province_recognizer.get_province_info(province_code)
                    if province_data:
                        info = f"{province_data['province_name']} ({province_code}, capital: {province_data['capital']})"
                        province_info.append(info)
                
                if province_info:
                    llm_provinces = intent_analysis.get("provinces_multilingual", [])
                    traditional_provinces = [p for p in intent_analysis["provinces"] if p not in llm_provinces]
                    
                    detection_info = ""
                    if llm_provinces:
                        detection_info += f" [LLM detectó: {', '.join(llm_provinces)}]"
                    if traditional_provinces:
                        detection_info += f" [Tradicional detectó: {', '.join(traditional_provinces)}]"
                    
                    context_parts.append(f"\n[CONTEXTO DINÁMICO - Provincias detectadas: {', '.join(province_info)}{detection_info}]")
            
            # Añadir información sobre ubicaciones no españolas
            if intent_analysis["location_type"] == "international":
                if user_language != "es":
                    context_parts.append(f"\n[CONTEXTO - El usuario menciona destinos fuera de España. Responder en {user_language} indicando que TUI se especializa en territorio español y ofrecer alternativas españolas similares.]")
                else:
                    context_parts.append("\n[CONTEXTO - El usuario menciona destinos fuera de España. Indicar que el servicio TUI se especializa en territorio español y ofrecer alternativas españolas similares.]")
            
            # Añadir información de categorías detectadas
            if intent_analysis["categories"]:
                categories_text = ', '.join(intent_analysis["categories"])
                context_parts.append(f"\n[CONTEXTO - Categorías de interés detectadas: {categories_text}]")
            
            # Si no se detectaron provincias pero el mensaje parece buscar destinos españoles
            if not intent_analysis["provinces"] and intent_analysis["is_spanish_territory"]:
                context_parts.append("\n[CONTEXTO - El usuario busca destinos en España pero no especificó provincia. Sugerir opciones de múltiples provincias.]")
            
            enriched_message = "".join(context_parts)
            return enriched_message
            
        except Exception as e:
            logger.error(f"Error enriqueciendo mensaje: {e}")
            return user_message
    
    def handle_message(self, user_id: str, user_message: str) -> str:
        """
        Lógica principal de orquestación según BotLogic.md con persistencia
        
        Args:
            user_id: ID único del usuario
            user_message: Mensaje del usuario
            
        Returns:
            Respuesta del bot en lenguaje natural
        """
        try:
            # Analizar intención del mensaje usando reconocimiento dinámico
            intent_analysis = self._analyze_user_intent(user_message)
            
            # Cargar historial persistente al inicio
            persistent_history = self.get_conversation_history(user_id)
            
            # Obtener o crear chat session
            if user_id not in self.chat_histories:
                chat = self.model.start_chat()
                
                # Restaurar historial previo si existe
                if persistent_history:
                    logger.info(f"Restaurando {len(persistent_history)} mensajes para usuario {user_id}")
                    # Recrear el contexto enviando mensajes previos
                    for msg in persistent_history[-10:]:  # Últimos 10 para no sobrecargar
                        if msg["role"] == "user":
                            try:
                                chat.send_message(msg["content"])
                            except Exception as e:
                                logger.warning(f"Error restaurando mensaje: {e}")
                                break
                
                self.chat_histories[user_id] = chat
            
            chat = self.chat_histories[user_id]
            
            # Preparar contexto enriquecido basado en el análisis de intención
            enriched_message = self._enrich_message_with_context(user_message, intent_analysis)
            
            # Enviar mensaje al LLM con herramientas
            logger.info(f"Usuario {user_id}: {user_message}")
            logger.info(f"Mensaje enriquecido: {enriched_message}")
            response = chat.send_message(enriched_message)
            
            bot_response = ""
            
            # Verificar si el LLM quiere usar herramientas
            if response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if hasattr(part, 'function_call') and part.function_call:
                        # El LLM llamó a una herramienta
                        user_language = intent_analysis.get("user_language", "es")
                        bot_response = self._handle_function_call(chat, part.function_call, user_language)
                        break
            
            if not bot_response:
                # El LLM NO llamó a una herramienta, responder directamente
                bot_response = response.text
                logger.info(f"Bot respuesta directa: {bot_response}")
            
            # Traducir respuesta al idioma del usuario si no es español
            user_language = intent_analysis.get("user_language", "es")
            if user_language != "es" and bot_response:
                try:
                    translated_response = translate_text(bot_response, user_language)
                    logger.info(f"Respuesta traducida de ES → {user_language}")
                    bot_response = translated_response
                except Exception as e:
                    logger.warning(f"Error traduciendo respuesta a {user_language}: {e}")
                    # Mantener respuesta original en español si la traducción falla
            
            # Actualizar historial persistente
            updated_history = persistent_history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": bot_response}
            ]
            
            # Limitar historial a últimos 50 mensajes para eficiencia
            if len(updated_history) > 50:
                updated_history = updated_history[-50:]
            
            # Guardar historial actualizado
            self.save_conversation_history(user_id, updated_history)
            
            return bot_response
            
        except Exception as e:
            logger.error(f"Error en handle_message: {e}")
            return ERROR_MESSAGES["general_error"]
    
    def _handle_function_call(self, chat, function_call, user_language: str = "es") -> str:
        """
        Manejar llamada a función del LLM según BotLogic.md
        
        Args:
            chat: Sesión de chat de Gemini
            function_call: Llamada a función del LLM
            user_language: Idioma del usuario para traducción
            
        Returns:
            Respuesta final del bot
        """
        try:
            function_name = function_call.name
            function_args = dict(function_call.args)
            
            logger.info(f"LLM llamó función: {function_name} con args: {function_args}")
            
            if function_name == "search_experiences":
                # Llamar a la API Unificada
                api_results = self._call_experiences_api(function_args)
                
                # Enviar resultados de vuelta al LLM para respuesta final
                function_response = genai.protos.Part(
                    function_response=genai.protos.FunctionResponse(
                        name=function_name,
                        response={"content": api_results}
                    )
                )
                
                # Generar respuesta final en lenguaje natural
                final_response = chat.send_message(function_response)
                response_text = final_response.text
                
                # Traducir respuesta si el usuario no habla español
                if user_language != "es" and response_text:
                    try:
                        translated_response = translate_text(response_text, user_language)
                        logger.info(f"Respuesta función traducida de ES → {user_language}")
                        response_text = translated_response
                    except Exception as e:
                        logger.warning(f"Error traduciendo respuesta función a {user_language}: {e}")
                
                logger.info(f"Bot respuesta final: {response_text}")
                return response_text
            
            else:
                logger.warning(f"Función no reconocida: {function_name}")
                return ERROR_MESSAGES["general_error"]
                
        except Exception as e:
            logger.error(f"Error manejando función: {e}")
            return ERROR_MESSAGES["api_error"]
    
    def _call_experiences_api(self, args: Dict[str, Any]) -> Dict:
        """
        Llamar a la API Unificada de experiencias
        
        Args:
            args: Argumentos de búsqueda extraídos por el LLM
            
        Returns:
            Resultados de la API en formato JSON
        """
        try:
            # Construir URL y parámetros
            url = f"{self.api_base_url}/experiences/"
            params = {}
            
            # Mapear argumentos a parámetros de API
            if "city" in args and args["city"]:
                params["city"] = args["city"]
            
            if "tags" in args and args["tags"]:
                # Convertir array a string separado por comas para query param
                params["tags"] = args["tags"]
            
            if "min_price" in args and args["min_price"] is not None:
                params["min_price"] = args["min_price"]
            
            if "max_price" in args and args["max_price"] is not None:
                params["max_price"] = args["max_price"]
            
            if "min_sentiment_score" in args and args["min_sentiment_score"] is not None:
                params["min_sentiment_score"] = args["min_sentiment_score"]
            
            # Limitar resultados para respuesta manejable
            params["limit"] = 10
            
            logger.info(f"Llamando API: {url} con parámetros: {params}")
            
            # Realizar petición HTTP
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            api_data = response.json()
            
            # Formatear resultados para el LLM
            if not api_data:
                return {"error": "no_results", "message": ERROR_MESSAGES["no_results"]}
            
            # Simplificar datos para el LLM (solo campos relevantes)
            simplified_results = []
            for exp in api_data:
                simplified_exp = {
                    "nombre": exp["name"],
                    "ciudad": exp["city"],
                    "descripcion": exp["description"],
                    "precio": exp["price"],
                    "puntuacion_satisfaccion": exp["sentiment_score"],
                    "resumen_opiniones": exp["sentiment_summary"],
                    "etiquetas": exp["tags"]
                }
                simplified_results.append(simplified_exp)
            
            logger.info(f"API devolvió {len(simplified_results)} experiencias")
            return {"experiencias": simplified_results, "total": len(simplified_results)}
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error de red llamando API: {e}")
            return {"error": "api_error", "message": ERROR_MESSAGES["api_error"]}
        
        except Exception as e:
            logger.error(f"Error procesando respuesta API: {e}")
            return {"error": "api_error", "message": ERROR_MESSAGES["api_error"]}
    
    def clear_chat_history(self, user_id: str):
        """Limpiar historial de chat de un usuario (memoria y persistencia)"""
        try:
            # Limpiar cache en memoria
            if user_id in self.chat_histories:
                del self.chat_histories[user_id]
            
            # Limpiar historial persistente en MongoDB
            result = self.conversations_collection.delete_one({"user_id": user_id})
            
            if result.deleted_count > 0:
                logger.info(f"Historial persistente eliminado para usuario {user_id}")
            else:
                logger.info(f"No se encontró historial persistente para usuario {user_id}")
                
            logger.info(f"Historial completo limpiado para usuario {user_id}")
            
        except Exception as e:
            logger.error(f"Error limpiando historial para {user_id}: {e}")
    
    def get_chat_count(self) -> int:
        """Obtener número de chats activos"""
        return len(self.chat_histories)