"""
ABSA (Aspect-Based Sentiment Analysis) - TUI Agent v3.2 UPGRADE
Sistema avanzado para análisis de sentimientos por aspectos específicos
Reemplaza el BERT básico anterior con análisis mucho más granular y útil
"""
import logging
import re
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import asyncio
from dataclasses import dataclass
import numpy as np
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class AspectSentiment:
    """Estructura para sentiment de un aspecto específico"""
    aspect: str
    sentiment: float  # -1 (muy negativo) to 1 (muy positivo)
    confidence: float  # 0 to 1
    mentions: List[str]  # Frases que mencionan este aspecto
    

@dataclass
class ABSAResult:
    """Resultado completo de ABSA para una review"""
    overall_sentiment: float
    aspects: Dict[str, AspectSentiment]
    language: str
    confidence: float
    processing_time: float


class ABSAAnalyzer:
    """
    Analizador ABSA especializado para turismo español
    Mucho más útil que BERT básico: identifica qué aspectos específicos
    gustan o disgustan a los usuarios
    """
    
    # Aspectos turísticos principales
    TOURISM_ASPECTS = {
        "food": {
            "keywords": [
                # Español
                "comida", "plato", "carta", "menú", "cocina", "chef", "sabor", "sabroso", "delicioso",
                "paella", "tapas", "jamón", "queso", "vino", "sangría", "postre", "desayuno",
                "almuerzo", "cena", "marisco", "pescado", "carne", "verdura", "pan",
                # Inglés
                "food", "dish", "menu", "cuisine", "chef", "taste", "delicious", "meal",
                "breakfast", "lunch", "dinner", "seafood", "meat", "bread", "wine",
                # Francés
                "nourriture", "plat", "cuisine", "repas", "déjeuner", "dîner", "goût"
            ],
            "weight": 1.0
        },
        "service": {
            "keywords": [
                # Español
                "servicio", "camarero", "personal", "atención", "amable", "profesional",
                "rápido", "lento", "educado", "maleducado", "ayuda", "trato", "staff",
                "recepción", "empleado", "trabajador",
                # Inglés  
                "service", "waiter", "staff", "professional", "friendly", "helpful",
                "fast", "slow", "polite", "rude", "attention", "employee",
                # Francés
                "service", "serveur", "personnel", "professionnel", "aimable", "rapide"
            ],
            "weight": 1.0
        },
        "ambiance": {
            "keywords": [
                # Español
                "ambiente", "atmósfera", "decoración", "música", "ruido", "tranquilo",
                "ruidoso", "acogedor", "bonito", "feo", "limpio", "sucio", "cómodo",
                "incómodo", "espacio", "local", "sitio", "lugar", "terraza",
                # Inglés
                "ambiance", "atmosphere", "decoration", "music", "noisy", "quiet",
                "cozy", "beautiful", "clean", "dirty", "comfortable", "space", "terrace",
                # Francés
                "ambiance", "atmosphère", "décoration", "musique", "calme", "bruyant"
            ],
            "weight": 1.0
        },
        "price": {
            "keywords": [
                # Español
                "precio", "caro", "barato", "económico", "costoso", "vale", "cuesta",
                "dinero", "euro", "pagar", "cobrar", "tarifa", "coste", "gasto",
                "relación calidad-precio", "calidad precio",
                # Inglés
                "price", "expensive", "cheap", "cost", "money", "euro", "pay",
                "value", "worth", "affordable", "value for money",
                # Francés
                "prix", "cher", "pas cher", "coût", "argent", "euro", "payer"
            ],
            "weight": 1.0
        },
        "location": {
            "keywords": [
                # Español
                "ubicación", "localización", "sitio", "lugar", "zona", "barrio", "centro",
                "cerca", "lejos", "acceso", "transporte", "metro", "bus", "parking",
                "aparcamiento", "vistas", "vista", "mar", "playa", "montaña",
                # Inglés
                "location", "place", "area", "neighborhood", "center", "close", "far",
                "access", "transport", "metro", "bus", "parking", "view", "sea", "beach",
                # Francés
                "emplacement", "lieu", "quartier", "centre", "près", "loin", "vue"
            ],
            "weight": 1.0
        }
    }
    
    def __init__(self, model_name: str = "nlptown/bert-base-multilingual-uncased-sentiment"):
        """
        Inicializar ABSA analyzer
        
        Args:
            model_name: Modelo de sentiment analysis multiidioma
        """
        self.model_name = model_name
        self.sentiment_pipeline = None
        self.tokenizer = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"🧠 ABSA Analyzer inicializando en {self.device}")
        
    def initialize(self):
        """Cargar modelos ML (lazy loading)"""
        try:
            logger.info(f"📥 Cargando modelo: {self.model_name}")
            
            # Pipeline para sentiment general
            self.sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model=self.model_name,
                tokenizer=self.model_name,
                device=0 if self.device == "cuda" else -1,
                return_all_scores=True
            )
            
            # Tokenizer para análisis detallado
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            
            logger.info("✅ Modelos ABSA cargados correctamente")
            
        except Exception as e:
            logger.error(f"❌ Error cargando modelos ABSA: {e}")
            # Fallback a análisis basado en keywords
            logger.warning("⚠️ Usando fallback keyword-based ABSA")
            
    def analyze_review(self, review_text: str, language: str = "es") -> ABSAResult:
        """
        Analizar review completa con ABSA
        
        Args:
            review_text: Texto de la review
            language: Idioma detectado (es, en, fr, etc)
            
        Returns:
            ABSAResult con sentiment por aspectos
        """
        start_time = datetime.now()
        
        try:
            # 1. Detectar aspectos mencionados
            aspect_mentions = self._extract_aspects(review_text, language)
            
            # 2. Analizar sentiment por aspecto  
            aspects_sentiment = {}
            
            for aspect, mentions in aspect_mentions.items():
                if mentions:  # Solo si se menciona el aspecto
                    aspect_sentiment = self._analyze_aspect_sentiment(
                        review_text, aspect, mentions, language
                    )
                    aspects_sentiment[aspect] = aspect_sentiment
            
            # 3. Sentiment general (fallback si no hay aspectos)
            overall_sentiment = self._get_overall_sentiment(review_text, aspects_sentiment)
            
            # 4. Calcular confianza general
            confidence = self._calculate_confidence(aspects_sentiment, review_text)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return ABSAResult(
                overall_sentiment=overall_sentiment,
                aspects=aspects_sentiment,
                language=language,
                confidence=confidence,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"❌ Error en ABSA: {e}")
            # Fallback básico
            return ABSAResult(
                overall_sentiment=0.0,
                aspects={},
                language=language,
                confidence=0.1,
                processing_time=0.0
            )
    
    def _extract_aspects(self, text: str, language: str) -> Dict[str, List[str]]:
        """Extraer aspectos mencionados en el texto"""
        text_lower = text.lower()
        aspect_mentions = {}
        
        for aspect_name, aspect_config in self.TOURISM_ASPECTS.items():
            mentions = []
            keywords = aspect_config["keywords"]
            
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    # Extraer contexto alrededor de la keyword
                    context = self._extract_keyword_context(text, keyword)
                    if context:
                        mentions.append(context)
            
            if mentions:
                aspect_mentions[aspect_name] = mentions
        
        return aspect_mentions
    
    def _extract_keyword_context(self, text: str, keyword: str, context_words: int = 3) -> str:
        """Extraer contexto específico alrededor de una keyword usando palabras"""
        text_lower = text.lower()
        keyword_lower = keyword.lower()
        
        # Dividir en palabras para análisis granular
        words = text.split()
        keyword_word_index = -1
        
        # Encontrar posición de la keyword en las palabras
        for i, word in enumerate(words):
            if keyword_lower in word.lower():
                keyword_word_index = i
                break
        
        if keyword_word_index == -1:
            return ""
        
        # Extraer contexto de palabras alrededor de la keyword
        start_word = max(0, keyword_word_index - context_words)
        end_word = min(len(words), keyword_word_index + context_words + 1)
        
        context = " ".join(words[start_word:end_word])
        
        # Para frases muy cortas (≤6 palabras), usar más contexto
        if len(words) <= 6:
            # Usar toda la frase pero priorizando la mitad donde está la keyword
            if keyword_word_index <= len(words) // 2:
                # Keyword en primera mitad, tomar desde inicio hasta mitad
                context = " ".join(words[:len(words)//2 + 2])
            else:
                # Keyword en segunda mitad, tomar desde mitad hasta final
                context = " ".join(words[len(words)//2 - 1:])
        
        return context.strip()
    
    def _analyze_aspect_sentiment(
        self, 
        full_text: str, 
        aspect: str, 
        mentions: List[str], 
        language: str
    ) -> AspectSentiment:
        """Analizar sentiment de un aspecto específico"""
        
        # Si tenemos pipeline ML, usarlo
        if self.sentiment_pipeline:
            return self._ml_aspect_sentiment(full_text, aspect, mentions, language)
        else:
            return self._keyword_aspect_sentiment(full_text, aspect, mentions, language)
    
    def _ml_aspect_sentiment(
        self, 
        full_text: str, 
        aspect: str, 
        mentions: List[str], 
        language: str
    ) -> AspectSentiment:
        """Análisis ML de sentiment por aspecto"""
        try:
            # Analizar cada mención del aspecto
            mention_scores = []
            
            for mention in mentions[:3]:  # Máximo 3 menciones para evitar overhead
                # Analizar contexto de la mención
                result = self.sentiment_pipeline(mention)
                
                # Convertir resultado a score -1 to 1
                if isinstance(result, list) and len(result) > 0:
                    scores = result[0] if isinstance(result[0], list) else result
                    
                    # Buscar scores de sentimientos (modelo nlptown usa star ratings)
                    positive_score = 0.0
                    negative_score = 0.0
                    neutral_score = 0.0
                    
                    for score_dict in scores:
                        label = score_dict.get("label", "")
                        score = score_dict.get("score", 0.0)
                        
                        # Modelo nlptown/bert-base-multilingual-uncased-sentiment usa star ratings
                        if "5 star" in label or "4 star" in label:  # positive ratings
                            positive_score += score
                        elif "1 star" in label or "2 star" in label:  # negative ratings
                            negative_score += score
                        elif "3 star" in label:  # neutral rating
                            neutral_score += score
                        # Legacy support para otros modelos
                        elif label == "LABEL_2":  # positive
                            positive_score = score
                        elif label == "LABEL_0":  # negative
                            negative_score = score
                        elif label == "LABEL_1":  # neutral
                            neutral_score = score
                        elif "POSITIVE" in label.upper():
                            positive_score = score
                        elif "NEGATIVE" in label.upper():
                            negative_score = score
                    
                    # Convertir a -1/+1 scale
                    sentiment_score = positive_score - negative_score
                    mention_scores.append(sentiment_score)
            
            # Promediar scores de menciones
            if mention_scores:
                avg_sentiment = np.mean(mention_scores)
                confidence = min(1.0, np.std(mention_scores) + 0.5)
            else:
                avg_sentiment = 0.0
                confidence = 0.3
                
            return AspectSentiment(
                aspect=aspect,
                sentiment=float(avg_sentiment),
                confidence=float(confidence),
                mentions=mentions
            )
            
        except Exception as e:
            logger.error(f"❌ Error ML sentiment para {aspect}: {e}")
            return self._keyword_aspect_sentiment(full_text, aspect, mentions, language)
    
    def _keyword_aspect_sentiment(
        self, 
        full_text: str, 
        aspect: str, 
        mentions: List[str], 
        language: str
    ) -> AspectSentiment:
        """Análisis basado en keywords de sentiment (fallback)"""
        
        # Keywords de sentiment por idioma
        positive_keywords = {
            "es": ["excelente", "increíble", "genial", "fantástico", "perfecto", "bueno", 
                   "rico", "sabroso", "delicioso", "recomendable", "maravilloso"],
            "en": ["excellent", "amazing", "great", "fantastic", "perfect", "good", 
                   "delicious", "wonderful", "awesome", "outstanding"],
            "fr": ["excellent", "incroyable", "génial", "fantastique", "parfait", 
                   "bon", "délicieux", "merveilleux"]
        }
        
        negative_keywords = {
            "es": ["horrible", "malo", "pésimo", "terrible", "asqueroso", "feo",
                   "caro", "lento", "sucio", "ruidoso", "maleducado"],
            "en": ["horrible", "bad", "terrible", "awful", "disgusting", "ugly",
                   "expensive", "slow", "dirty", "noisy", "rude"],
            "fr": ["horrible", "mauvais", "terrible", "affreux", "sale", "cher"]
        }
        
        # Analizar cada mención
        sentiment_scores = []
        
        for mention in mentions:
            mention_lower = mention.lower()
            positive_count = 0
            negative_count = 0
            
            # Contar keywords positivas/negativas
            for keyword in positive_keywords.get(language, positive_keywords["es"]):
                if keyword in mention_lower:
                    positive_count += 1
            
            for keyword in negative_keywords.get(language, negative_keywords["es"]):
                if keyword in mention_lower:
                    negative_count += 1
            
            # Score de la mención
            if positive_count > 0 or negative_count > 0:
                mention_score = (positive_count - negative_count) / max(1, positive_count + negative_count)
                sentiment_scores.append(mention_score)
        
        # Calcular sentiment final
        if sentiment_scores:
            final_sentiment = np.mean(sentiment_scores)
            confidence = 0.7
        else:
            final_sentiment = 0.0
            confidence = 0.3
        
        return AspectSentiment(
            aspect=aspect,
            sentiment=float(final_sentiment),
            confidence=float(confidence), 
            mentions=mentions
        )
    
    def _get_overall_sentiment(
        self, 
        review_text: str, 
        aspects_sentiment: Dict[str, AspectSentiment]
    ) -> float:
        """Calcular sentiment general basado en aspectos o texto completo"""
        
        if aspects_sentiment:
            # Promediar sentiment de aspectos (ponderado)
            weighted_scores = []
            total_weight = 0
            
            for aspect_name, aspect_sentiment in aspects_sentiment.items():
                weight = self.TOURISM_ASPECTS[aspect_name]["weight"]
                weighted_scores.append(aspect_sentiment.sentiment * weight)
                total_weight += weight
            
            if total_weight > 0:
                return sum(weighted_scores) / total_weight
        
        # Fallback: análisis general del texto
        if self.sentiment_pipeline:
            try:
                result = self.sentiment_pipeline(review_text[:512])  # Truncar para performance
                if result and isinstance(result, list):
                    scores = result[0] if isinstance(result[0], list) else result
                    
                    positive_score = 0.0
                    negative_score = 0.0
                    
                    for score_dict in scores:
                        label = score_dict.get("label", "")
                        score = score_dict.get("score", 0.0)
                        
                        # Modelo nlptown usa star ratings
                        if "5 star" in label or "4 star" in label:  # positive ratings
                            positive_score += score
                        elif "1 star" in label or "2 star" in label:  # negative ratings
                            negative_score += score
                        # Legacy support para otros modelos
                        elif label == "LABEL_2":  # positive
                            positive_score = score
                        elif label == "LABEL_0":  # negative
                            negative_score = score
                        elif "POSITIVE" in label.upper():
                            positive_score = score
                        elif "NEGATIVE" in label.upper():
                            negative_score = score
                    
                    return positive_score - negative_score
            except:
                pass
        
        return 0.0  # Neutral por defecto
    
    def _calculate_confidence(
        self, 
        aspects_sentiment: Dict[str, AspectSentiment], 
        review_text: str
    ) -> float:
        """Calcular confianza general del análisis"""
        
        if not aspects_sentiment:
            return 0.3  # Baja confianza si no hay aspectos
        
        # Promediar confianza de aspectos
        confidences = [aspect.confidence for aspect in aspects_sentiment.values()]
        
        base_confidence = np.mean(confidences)
        
        # Bonus por longitud del texto (más texto = más confianza)
        length_bonus = min(0.3, len(review_text) / 1000)
        
        # Bonus por número de aspectos detectados
        aspect_bonus = min(0.2, len(aspects_sentiment) * 0.05)
        
        final_confidence = min(1.0, base_confidence + length_bonus + aspect_bonus)
        
        return float(final_confidence)
    
    def batch_analyze_reviews(self, reviews: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analizar múltiples reviews en batch (optimizado)
        
        Args:
            reviews: Lista de reviews con estructura {originalText, lang, rating}
            
        Returns:
            Lista de reviews con análisis ABSA añadido
        """
        processed_reviews = []
        
        for i, review in enumerate(reviews):
            try:
                review_text = review.get("originalText", "")
                language = review.get("lang", "es")
                
                if not review_text.strip():
                    # Skip empty reviews
                    processed_reviews.append(review)
                    continue
                
                # Analizar con ABSA
                absa_result = self.analyze_review(review_text, language)
                
                # Añadir resultados al review
                review_processed = review.copy()
                review_processed.update({
                    "processed": True,
                    "sentiment": {
                        "overall": absa_result.overall_sentiment,
                        "confidence": absa_result.confidence,
                        "processing_time": absa_result.processing_time
                    },
                    "aspects": {
                        aspect_name: {
                            "sentiment": aspect_sentiment.sentiment,
                            "confidence": aspect_sentiment.confidence,
                            "mentions_count": len(aspect_sentiment.mentions)
                        }
                        for aspect_name, aspect_sentiment in absa_result.aspects.items()
                    }
                })
                
                processed_reviews.append(review_processed)
                
                if (i + 1) % 50 == 0:
                    logger.info(f"📝 Procesadas {i + 1}/{len(reviews)} reviews")
                    
            except Exception as e:
                logger.error(f"❌ Error procesando review {i}: {e}")
                processed_reviews.append(review)  # Keep original
        
        logger.info(f"✅ ABSA batch completado: {len(processed_reviews)} reviews")
        return processed_reviews


# Función de conveniencia standalone
def analyze_review_text(review_text: str, language: str = "es") -> Dict[str, Any]:
    """
    Función simple para analizar una review individual
    
    Usage:
        result = analyze_review_text("La comida estaba increíble pero el servicio lento", "es")
    """
    analyzer = ABSAAnalyzer()
    analyzer.initialize()
    
    absa_result = analyzer.analyze_review(review_text, language)
    
    return {
        "overall_sentiment": absa_result.overall_sentiment,
        "aspects": {
            name: {
                "sentiment": aspect.sentiment,
                "confidence": aspect.confidence,
                "mentions": aspect.mentions
            }
            for name, aspect in absa_result.aspects.items()
        },
        "confidence": absa_result.confidence,
        "processing_time": absa_result.processing_time
    }


# Script de prueba
if __name__ == "__main__":
    # Ejemplos de testing
    test_reviews = [
        {
            "originalText": "La paella estaba increíble y el servicio muy atento, pero el precio un poco caro",
            "lang": "es",
            "rating": 4
        },
        {
            "originalText": "Amazing food and great location, but service was really slow",
            "lang": "en", 
            "rating": 3
        },
        {
            "originalText": "L'ambiance était parfaite et la nourriture délicieuse",
            "lang": "fr",
            "rating": 5
        }
    ]
    
    print("🧪 Testing ABSA Analyzer...")
    
    analyzer = ABSAAnalyzer()
    analyzer.initialize()
    
    for review in test_reviews:
        print(f"\n📝 Review: {review['originalText']}")
        result = analyzer.analyze_review(review["originalText"], review["lang"])
        
        print(f"  Overall sentiment: {result.overall_sentiment:.2f}")
        print(f"  Confidence: {result.confidence:.2f}")
        print(f"  Aspects detected: {len(result.aspects)}")
        
        for aspect_name, aspect in result.aspects.items():
            print(f"    {aspect_name}: {aspect.sentiment:.2f} (conf: {aspect.confidence:.2f})")