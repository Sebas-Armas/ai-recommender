#!/usr/bin/env python3
"""
TUI Agent v5.0 - Hybrid ABSA Analyzer
Migrated from ai-recommender with fallback strategies

Features:
- DeBERTa-v3-ABSA model (primary)
- CPU/GPU automatic detection  
- Fallback to rule-based sentiment
- Batch processing optimization
- Spanish tourism aspect analysis
"""

import os
import logging
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

# Set TensorFlow logging to suppress warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

logger = logging.getLogger(__name__)

class HybridABSAAnalyzer:
    """
    Hybrid ABSA analyzer with multiple fallback strategies
    """
    
    def __init__(self, confidence_threshold: float = 0.85):
        """
        Initialize hybrid ABSA system
        
        Args:
            confidence_threshold: Minimum confidence for aspect predictions
        """
        self.confidence_threshold = confidence_threshold
        self.model_loaded = False
        self.classifier = None
        self.framework = None
        
        # Spanish tourism aspects (fallback)
        self.tourism_aspects = {
            'comida': ['comida', 'restaurante', 'desayuno', 'cena', 'gastronomía'],
            'servicio': ['servicio', 'personal', 'atención', 'staff', 'recepción'],  
            'ubicación': ['ubicación', 'localización', 'centro', 'playa', 'montaña'],
            'limpieza': ['limpieza', 'limpio', 'sucio', 'higiene', 'aseo'],
            'precio': ['precio', 'caro', 'barato', 'económico', 'valor'],
            'habitación': ['habitación', 'cuarto', 'cama', 'baño', 'ducha'],
            'instalaciones': ['piscina', 'gimnasio', 'spa', 'wifi', 'parking'],
            'ambiente': ['ambiente', 'tranquilo', 'ruidoso', 'acogedor', 'moderno']
        }
        
        self._initialize_model()
    
    def _initialize_model(self):
        """
        Initialize the ABSA model with fallback strategies
        """
        try:
            # Strategy 1: Try PyTorch + Transformers
            self._try_pytorch_model()
            
        except Exception as e:
            logger.warning(f"PyTorch failed: {e}")
            try:
                # Strategy 2: Try TensorFlow + Transformers  
                self._try_tensorflow_model()
                
            except Exception as e2:
                logger.warning(f"TensorFlow failed: {e2}")
                # Strategy 3: Fallback mode (rule-based)
                self._initialize_fallback()
    
    def _try_pytorch_model(self):
        """Try to load DeBERTa-v3-ABSA with PyTorch"""
        import torch
        from transformers import pipeline
        
        device = 0 if torch.cuda.is_available() else -1
        device_name = "GPU" if device == 0 else "CPU"
        
        logger.info(f"Loading DeBERTa-v3-ABSA on {device_name}...")
        
        self.classifier = pipeline(
            "text-classification",
            model="yangheng/deberta-v3-base-absa-v1.1", 
            device=device
        )
        
        self.model_loaded = True
        self.framework = "pytorch"
        logger.info(f"✅ DeBERTa-v3-ABSA loaded successfully on {device_name}")
        
    def _try_tensorflow_model(self):
        """Try to load DeBERTa-v3-ABSA with TensorFlow"""
        from transformers import pipeline
        
        logger.info("Loading DeBERTa-v3-ABSA with TensorFlow...")
        
        self.classifier = pipeline(
            "text-classification",
            model="yangheng/deberta-v3-base-absa-v1.1",
            framework="tf"
        )
        
        self.model_loaded = True 
        self.framework = "tensorflow"
        logger.info("✅ DeBERTa-v3-ABSA loaded successfully with TensorFlow")
    
    def _initialize_fallback(self):
        """Initialize rule-based fallback system"""
        logger.info("Initializing rule-based ABSA fallback...")
        self.model_loaded = False
        self.framework = "fallback"
        logger.info("✅ Rule-based ABSA fallback initialized")
    
    def analyze_aspects(self, text: str, aspects: List[str]) -> Dict[str, str]:
        """
        Analyze sentiment for specific aspects in text
        
        Args:
            text: Review text to analyze
            aspects: List of aspects to check
            
        Returns:
            Dict mapping aspects to sentiment labels (positive/negative/neutral)
        """
        if self.model_loaded and self.classifier:
            return self._model_analysis(text, aspects)
        else:
            return self._fallback_analysis(text, aspects)
    
    def _model_analysis(self, text: str, aspects: List[str]) -> Dict[str, str]:
        """
        Use DeBERTa-v3-ABSA model for aspect analysis
        """
        try:
            # Prepare batch input for all aspects
            batch_input = [{"text": text, "text_pair": aspect} for aspect in aspects]
            
            # Run batch inference
            batch_results = self.classifier(batch_input)
            
            # Process results
            aspect_results = {}
            for aspect, result in zip(aspects, batch_results):
                if result['score'] >= self.confidence_threshold:
                    aspect_results[aspect] = result['label'].lower()
            
            return aspect_results
            
        except Exception as e:
            logger.error(f"Model analysis failed: {e}")
            # Fall back to rule-based analysis
            return self._fallback_analysis(text, aspects)
    
    def _fallback_analysis(self, text: str, aspects: List[str]) -> Dict[str, str]:
        """
        Enhanced rule-based sentiment analysis fallback with context awareness
        """
        text_lower = text.lower()
        
        # Enhanced sentiment lexicons
        positive_words = [
            'excelente', 'bueno', 'genial', 'perfecto', 'increíble', 'fantástico',
            'recomendable', 'magnífico', 'estupendo', 'maravilloso', 'extraordinario',
            'bien', 'mejor', 'limpio', 'cómodo', 'acogedor', 'amplio', 'moderno'
        ]
        
        negative_words = [
            'malo', 'terrible', 'horrible', 'pésimo', 'asqueroso', 'sucio',  
            'caro', 'ruidoso', 'desagradable', 'inaceptable', 'deficiente',
            'lento', 'pequeño', 'viejo', 'roto', 'frio', 'caliente', 'incómodo'
        ]
        
        # Context modifiers
        intensifiers = ['muy', 'bastante', 'demasiado', 'súper', 'extremadamente']
        negations = ['no', 'sin', 'nunca', 'jamás']
        
        results = {}
        
        for aspect in aspects:
            # Check if aspect appears in text with enhanced matching
            aspect_mentioned = False
            aspect_position = -1
            
            for aspect_synonym in self.tourism_aspects.get(aspect, [aspect]):
                pos = text_lower.find(aspect_synonym.lower())
                if pos != -1:
                    aspect_mentioned = True
                    aspect_position = pos
                    break
            
            if not aspect_mentioned:
                continue  # Skip aspects not mentioned
            
            # Context-aware sentiment analysis  
            # Look for sentiment words near the aspect (balanced window around aspect)
            aspect_end = aspect_position + len(aspect)
            window_start = max(0, aspect_position - 25)
            window_end = min(len(text_lower), aspect_end + 25)
            context = text_lower[window_start:window_end]
            
            # Check for negations in context
            has_negation = any(neg in context for neg in negations)
            
            # Count sentiment words in context
            positive_count = sum(1 for word in positive_words if word in context)
            negative_count = sum(1 for word in negative_words if word in context)
            
            # Check for intensifiers
            has_intensifier = any(intensifier in context for intensifier in intensifiers)
            
            # Calculate sentiment with context
            if positive_count > negative_count:
                sentiment = 'negative' if has_negation else 'positive'
            elif negative_count > positive_count:
                sentiment = 'positive' if has_negation else 'negative'
            else:
                # For neutral/ambiguous cases, default to neutral
                sentiment = 'neutral'
            
            # Apply intensifier boost (increase confidence)
            if has_intensifier and sentiment in results:
                pass  # Could be used for confidence scoring in the future
                
            results[aspect] = sentiment
        
        return results
    
    def get_tourism_aspects(self, category: str = "hotel") -> List[str]:
        """
        Get relevant aspects for tourism category
        
        Args:
            category: Tourism category (hotel, restaurant, attraction, etc.)
            
        Returns:
            List of relevant aspects
        """
        if category.lower() in ['hotel', 'alojamiento', 'hostel']:
            return ['servicio', 'limpieza', 'ubicación', 'precio', 'habitación', 'instalaciones']
        elif category.lower() in ['restaurante', 'bar', 'cafetería']:
            return ['comida', 'servicio', 'precio', 'ambiente', 'ubicación']
        elif category.lower() in ['museo', 'atracción', 'monumento']:
            return ['servicio', 'precio', 'ubicación', 'ambiente']
        else:
            # Default: all aspects
            return list(self.tourism_aspects.keys())
    
    def batch_analyze_reviews(self, reviews: List[Dict[str, Any]], 
                            category: str = "hotel") -> List[Dict[str, Any]]:
        """
        Analyze multiple reviews in batch
        
        Args:
            reviews: List of review dictionaries with 'text' field
            category: Tourism category for aspect selection
            
        Returns:
            Reviews with added 'aspects' field containing sentiment analysis
        """
        aspects = self.get_tourism_aspects(category)
        processed_reviews = []
        
        for review in reviews:
            if 'text' not in review:
                processed_reviews.append(review)
                continue
            
            # Analyze aspects
            aspect_sentiments = self.analyze_aspects(review['text'], aspects)
            
            # Add to review
            processed_review = review.copy()
            processed_review['aspects'] = aspect_sentiments
            processed_review['absa_processed'] = True
            processed_review['absa_framework'] = self.framework
            
            processed_reviews.append(processed_review)
        
        return processed_reviews
    
    def get_system_info(self) -> Dict[str, Any]:
        """
        Get information about the current ABSA system
        """
        return {
            'model_loaded': self.model_loaded,
            'framework': self.framework,
            'confidence_threshold': self.confidence_threshold,
            'available_aspects': list(self.tourism_aspects.keys()),
            'status': 'Model-based ABSA' if self.model_loaded else 'Rule-based fallback'
        }

# Test function
def test_hybrid_absa():
    """Test the hybrid ABSA analyzer"""
    print("Testing Hybrid ABSA Analyzer...")
    print("=" * 50)
    
    analyzer = HybridABSAAnalyzer()
    
    # System info
    info = analyzer.get_system_info()
    print(f"System: {info['status']}")
    print(f"Framework: {info['framework']}")
    print(f"Model loaded: {info['model_loaded']}")
    print()
    
    # Test Spanish hotel review
    test_review = "El hotel está muy bien ubicado en el centro, la habitación era limpia pero el servicio fue lento y el precio bastante caro."
    aspects = ['ubicación', 'habitación', 'limpieza', 'servicio', 'precio']
    
    print(f"Test review: {test_review}")
    print(f"Aspects: {aspects}")
    print()
    
    results = analyzer.analyze_aspects(test_review, aspects)
    
    print("ABSA Results:")
    for aspect, sentiment in results.items():
        print(f"  {aspect}: {sentiment}")
    
    print("\n" + "=" * 50)
    print("Hybrid ABSA test completed!")
    
    return results

if __name__ == "__main__":
    test_hybrid_absa()