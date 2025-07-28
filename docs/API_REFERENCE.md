# 📡 TUI Travel Agent - API Reference

## 🌐 Visión General de APIs

El sistema TUI Travel Agent expone 3 APIs REST principales:

- **🔮 Forecasting API** (Puerto 8001) - Predicción de demanda turística
- **😊 Sentiment API** (Puerto 8002) - Análisis de sentimientos  
- **🎯 Recommender API** (Puerto 8003) - Sistema de recomendaciones

Todas las APIs incluyen documentación interactiva Swagger en `/docs`.

## 🔮 Forecasting API (Puerto 8001)

### Base URL
```
http://localhost:8001
```

### Endpoints

#### **POST /predict**
Predice la demanda turística para un destino específico.

**Request Body:**
```json
{
  "destination": "Madrid",
  "days": 7,
  "start_date": "2025-01-15"
}
```

**Response:**
```json
{
  "destination": "Madrid",
  "prediction": {
    "average_demand": 27.3,
    "daily_predictions": [
      {"date": "2025-01-15", "demand": 25.1, "lower": 18.5, "upper": 31.7},
      {"date": "2025-01-16", "demand": 28.2, "lower": 21.1, "upper": 35.3}
    ],
    "confidence_interval": 0.8,
    "model_used": "Madrid_specific"
  },
  "metadata": {
    "model_accuracy": 0.219,
    "training_data_points": 180000,
    "last_updated": "2025-07-22T10:00:00Z"
  }
}
```

#### **GET /models**
Lista todos los modelos disponibles.

**Response:**
```json
{
  "models": [
    {
      "name": "general",
      "destinations": ["all"],
      "accuracy": 0.219,
      "trained_on": 1500000
    },
    {
      "name": "Madrid",
      "destinations": ["Madrid"],
      "accuracy": 0.201,
      "trained_on": 180000
    }
  ]
}
```

#### **GET /health**
Verifica el estado del servicio.

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "models_count": 9,
  "uptime": "2h 30m",
  "version": "2.0.0"
}
```

### Error Responses

**400 Bad Request:**
```json
{
  "detail": "Invalid destination. Available: Madrid, Barcelona, Sevilla..."
}
```

**500 Internal Server Error:**
```json
{
  "detail": "Model prediction failed. Please try again."
}
```

## 😊 Sentiment Analysis API (Puerto 8002)

### Base URL
```
http://localhost:8002
```

### Endpoints

#### **POST /analyze**
Analiza el sentimiento de un texto individual.

**Request Body:**
```json
{
  "text": "¡Estoy muy emocionado por viajar a Madrid!",
  "language": "auto"
}
```

**Response:**
```json
{
  "text": "¡Estoy muy emocionado por viajar a Madrid!",
  "sentiment": {
    "label": "POSITIVE",
    "score": 0.9234,
    "confidence": "high"
  },
  "emotions": {
    "joy": 0.85,
    "excitement": 0.78,
    "anticipation": 0.72
  },
  "language_detected": "es",
  "processing_time_ms": 245
}
```

#### **POST /analyze/batch**
Analiza múltiples textos en lote.

**Request Body:**
```json
{
  "texts": [
    "Me encanta viajar",
    "El hotel fue terrible",
    "La comida estaba bien"
  ],
  "language": "auto"
}
```

**Response:**
```json
{
  "results": [
    {
      "text": "Me encanta viajar",
      "sentiment": {"label": "POSITIVE", "score": 0.91}
    },
    {
      "text": "El hotel fue terrible", 
      "sentiment": {"label": "NEGATIVE", "score": 0.88}
    },
    {
      "text": "La comida estaba bien",
      "sentiment": {"label": "NEUTRAL", "score": 0.65}
    }
  ],
  "summary": {
    "total_texts": 3,
    "positive": 1,
    "negative": 1, 
    "neutral": 1,
    "average_score": 0.81
  }
}
```

#### **GET /models/info**
Información del modelo BERT utilizado.

**Response:**
```json
{
  "model_name": "cardiffnlp/twitter-roberta-base-sentiment-latest",
  "model_type": "BERT RoBERTa",
  "languages_supported": ["es", "en", "fr", "de"],
  "training_data": "400K reviews",
  "accuracy": 0.87,
  "max_sequence_length": 512
}
```

#### **GET /health**
Estado del servicio de sentimientos.

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "model_name": "twitter-roberta-base-sentiment-latest",
  "cache_size": "1.2GB",
  "processed_today": 1547
}
```

## 🎯 Recommender API (Puerto 8003)

### Base URL
```
http://localhost:8003
```

### Endpoints

#### **POST /recommend**
Obtiene recomendaciones personalizadas.

**Request Body:**
```json
{
  "query": "cultura en Madrid",
  "user_profile": {
    "type": "cultural_traveler",
    "budget": "medium",
    "group_size": 2
  },
  "filters": {
    "category": "cultura",
    "destination": "Madrid",
    "price_range": [20, 60]
  },
  "max_results": 5
}
```

**Response:**
```json
{
  "recommendations": [
    {
      "id": "exp_001",
      "title": "Tour Cultural por Madrid",
      "description": "Visita guiada por los principales monumentos",
      "category": "cultura",
      "destination": "Madrid",
      "price": {
        "min": 25,
        "max": 45,
        "currency": "EUR"
      },
      "rating": 4.7,
      "duration": "3 horas",
      "highlights": ["Palacio Real", "Plaza Mayor", "Catedral"],
      "similarity_score": 0.94,
      "personalization_factors": [
        "cultural_interest",
        "budget_match",
        "high_rating"
      ]
    }
  ],
  "query_analysis": {
    "detected_intent": "cultural_sightseeing",
    "extracted_entities": {
      "destination": "Madrid",
      "category": "cultura"
    },
    "confidence": 0.89
  },
  "total_results": 47,
  "returned_results": 5
}
```

#### **GET /experiences**
Lista todas las experiencias disponibles.

**Query Parameters:**
- `category` (opcional): Filtrar por categoría
- `destination` (opcional): Filtrar por destino
- `limit` (opcional): Número máximo de resultados
- `offset` (opcional): Paginación

**Response:**
```json
{
  "experiences": [
    {
      "id": "exp_001",
      "title": "Tour Cultural por Madrid",
      "category": "cultura",
      "destination": "Madrid",
      "price": {"min": 25, "max": 45},
      "rating": 4.7
    }
  ],
  "pagination": {
    "total": 6000,
    "limit": 20,
    "offset": 0,
    "has_next": true
  }
}
```

#### **GET /categories**
Lista todas las categorías disponibles.

**Response:**
```json
{
  "categories": [
    {
      "id": "cultura",
      "name": "Cultura",
      "description": "Museos, monumentos, tours históricos",
      "experience_count": 1250
    },
    {
      "id": "naturaleza", 
      "name": "Naturaleza",
      "description": "Parques, senderismo, naturaleza",
      "experience_count": 980
    }
  ]
}
```

#### **GET /destinations**
Lista todos los destinos disponibles.

**Response:**
```json
{
  "destinations": [
    {
      "id": "madrid",
      "name": "Madrid",
      "country": "España",
      "experience_count": 847,
      "categories": ["cultura", "gastronomia", "ocio"]
    }
  ]
}
```

#### **GET /health**
Estado del servicio de recomendaciones.

**Response:**
```json
{
  "status": "healthy",
  "models_loaded": true,
  "experiences_indexed": 6000,
  "categories": 8,
  "destinations": 52,
  "algorithm": "content_based_hybrid"
}
```

## 🔧 Configuración de Cliente

### Headers Recomendados

```http
Content-Type: application/json
Accept: application/json
User-Agent: TUI-Agent-Client/1.0
```

### Autenticación (Opcional)

Si está habilitada la autenticación por API key:

```http
X-API-Key: your-api-key-here
```

### Rate Limiting

- **Forecasting API:** 100 requests/minuto
- **Sentiment API:** 500 requests/minuto  
- **Recommender API:** 1000 requests/minuto

### Timeouts Recomendados

- **Forecasting:** 30 segundos
- **Sentiment:** 10 segundos
- **Recommender:** 5 segundos

## 🐍 Ejemplos de Cliente Python

### Cliente Básico

```python
import httpx
import asyncio

class TUIAgentClient:
    def __init__(self, base_url="http://localhost"):
        self.forecasting_url = f"{base_url}:8001"
        self.sentiment_url = f"{base_url}:8002"
        self.recommender_url = f"{base_url}:8003"
    
    async def predict_demand(self, destination: str, days: int = 7):
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.forecasting_url}/predict",
                json={"destination": destination, "days": days}
            )
            return response.json()
    
    async def analyze_sentiment(self, text: str):
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.sentiment_url}/analyze",
                json={"text": text}
            )
            return response.json()
    
    async def get_recommendations(self, query: str, max_results: int = 5):
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.recommender_url}/recommend",
                json={"query": query, "max_results": max_results}
            )
            return response.json()

# Uso
async def main():
    client = TUIAgentClient()
    
    # Predicción de demanda
    demand = await client.predict_demand("Madrid", 7)
    print(f"Demanda promedio: {demand['prediction']['average_demand']}")
    
    # Análisis de sentimiento
    sentiment = await client.analyze_sentiment("¡Me encanta Madrid!")
    print(f"Sentimiento: {sentiment['sentiment']['label']}")
    
    # Recomendaciones
    recs = await client.get_recommendations("cultura en Madrid")
    print(f"Recomendaciones: {len(recs['recommendations'])}")

asyncio.run(main())
```

### Cliente con Manejo de Errores

```python
import httpx
from typing import Optional, Dict, Any

class TUIAgentClientRobust:
    def __init__(self, base_url="http://localhost", timeout=30):
        self.timeout = timeout
        self.urls = {
            "forecasting": f"{base_url}:8001",
            "sentiment": f"{base_url}:8002", 
            "recommender": f"{base_url}:8003"
        }
    
    async def _make_request(self, service: str, endpoint: str, 
                          method: str = "GET", **kwargs) -> Optional[Dict[Any, Any]]:
        url = f"{self.urls[service]}{endpoint}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                if method == "POST":
                    response = await client.post(url, **kwargs)
                else:
                    response = await client.get(url, **kwargs)
                
                response.raise_for_status()
                return response.json()
                
        except httpx.TimeoutException:
            print(f"Timeout error for {service} API")
            return None
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code} for {service} API")
            return None
        except Exception as e:
            print(f"Unexpected error for {service} API: {e}")
            return None
    
    async def health_check_all(self) -> Dict[str, bool]:
        results = {}
        for service in self.urls.keys():
            health = await self._make_request(service, "/health")
            results[service] = health is not None and health.get("status") == "healthy"
        return results
```

## 🚀 Cliente JavaScript/Node.js

```javascript
const axios = require('axios');

class TUIAgentClient {
    constructor(baseUrl = 'http://localhost') {
        this.endpoints = {
            forecasting: `${baseUrl}:8001`,
            sentiment: `${baseUrl}:8002`,
            recommender: `${baseUrl}:8003`
        };
    }

    async predictDemand(destination, days = 7) {
        try {
            const response = await axios.post(
                `${this.endpoints.forecasting}/predict`,
                { destination, days }
            );
            return response.data;
        } catch (error) {
            console.error('Forecasting API error:', error.message);
            throw error;
        }
    }

    async analyzeSentiment(text) {
        try {
            const response = await axios.post(
                `${this.endpoints.sentiment}/analyze`,
                { text }
            );
            return response.data;
        } catch (error) {
            console.error('Sentiment API error:', error.message);
            throw error;
        }
    }

    async getRecommendations(query, maxResults = 5) {
        try {
            const response = await axios.post(
                `${this.endpoints.recommender}/recommend`,
                { query, max_results: maxResults }
            );
            return response.data;
        } catch (error) {
            console.error('Recommender API error:', error.message);
            throw error;
        }
    }
}

// Uso
const client = new TUIAgentClient();

async function example() {
    const demand = await client.predictDemand('Madrid');
    console.log('Demand prediction:', demand.prediction.average_demand);
    
    const sentiment = await client.analyzeSentiment('¡Me encanta viajar!');
    console.log('Sentiment:', sentiment.sentiment.label);
    
    const recommendations = await client.getRecommendations('cultura Madrid');
    console.log('Recommendations:', recommendations.recommendations.length);
}
```

## 📊 Códigos de Estado HTTP

| Código | Significado | Descripción |
|--------|-------------|-------------|
| 200 | OK | Petición exitosa |
| 400 | Bad Request | Parámetros inválidos |
| 401 | Unauthorized | API key inválida |
| 403 | Forbidden | Sin permisos |
| 404 | Not Found | Endpoint no encontrado |
| 429 | Too Many Requests | Rate limit excedido |
| 500 | Internal Server Error | Error del servidor |
| 503 | Service Unavailable | Servicio no disponible |

## 🔍 Troubleshooting

### Problemas Comunes

1. **Timeout en requests:**
   - Aumentar timeout del cliente
   - Verificar conectividad de red
   - Comprobar estado de las APIs

2. **Respuestas lentas:**
   - Usar endpoints de batch cuando sea posible
   - Implementar caché en el cliente
   - Reducir tamaño de requests

3. **Errores 503:**
   - Verificar que los modelos estén cargados
   - Comprobar logs de los servicios
   - Reiniciar servicios si es necesario

### Monitoreo

```bash
# Verificar estado de todas las APIs
curl http://localhost:8001/health
curl http://localhost:8002/health  
curl http://localhost:8003/health

# Verificar conectividad básica
ping localhost
telnet localhost 8001
```