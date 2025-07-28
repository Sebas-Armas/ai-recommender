# 🛠️ TUI Travel Agent - Guía de Desarrollo

## 🚀 Configuración del Entorno de Desarrollo

### Prerequisitos
- Python 3.10+ (recomendado 3.10.11)
- Git
- 4GB+ RAM
- 5GB+ espacio en disco

### Setup Inicial

```bash
# Clonar repositorio
git clone <repository-url>
cd TUI_Agent

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias de desarrollo
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Si existe

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu configuración
```

### Estructura de Desarrollo

```
TUI_Agent/
├── src/                     # Código fuente principal
│   ├── __init__.py
│   ├── forecasting/         # Módulo de predicción
│   │   ├── __init__.py
│   │   ├── api.py          # FastAPI endpoints
│   │   ├── prophet_model.py # Modelo Prophet
│   │   └── train_model.py   # Entrenamiento
│   ├── sentiment_analysis/  # Módulo de sentimientos
│   │   ├── __init__.py
│   │   ├── api.py          # FastAPI endpoints
│   │   ├── bert_sentiment.py # Modelo BERT
│   │   └── train_sentiment.py # Entrenamiento
│   ├── recommender/         # Sistema de recomendaciones
│   │   ├── __init__.py
│   │   ├── api.py          # FastAPI endpoints
│   │   └── recommendation_engine.py
│   ├── telegram_bot/        # Bot de Telegram
│   │   ├── __init__.py
│   │   ├── main.py         # Bot principal
│   │   ├── handlers.py     # Manejadores de mensajes
│   │   ├── keyboards.py    # Teclados inline
│   │   ├── messages.py     # Templates de mensajes
│   │   └── services.py     # Lógica de negocio
│   └── data_management/     # Procesamiento de datos
│       ├── __init__.py
│       └── data_processor.py
├── scripts/                 # Scripts de utilidad
│   ├── train_forecasting.py
│   ├── train_sentiment.py
│   └── train_recommender.py
├── tests/                   # Tests automatizados
│   ├── __init__.py
│   ├── test_forecasting.py
│   ├── test_sentiment.py
│   ├── test_recommender.py
│   └── test_bot.py
└── config/                  # Configuración
    ├── __init__.py
    └── settings.py
```

## 🧪 Testing y Calidad de Código

### Ejecutar Tests

```bash
# Tests unitarios
python -m pytest tests/ -v

# Tests específicos
python -m pytest tests/test_forecasting.py -v
python -m pytest tests/test_sentiment.py -v
python -m pytest tests/test_bot.py -v

# Tests con cobertura
python -m pytest tests/ --cov=src --cov-report=html
```

### Linting y Formato

```bash
# Formato de código con Black
black src/ tests/ scripts/

# Linting con flake8
flake8 src/ tests/ scripts/

# Type checking con mypy
mypy src/
```

### Pre-commit Hooks

```bash
# Instalar pre-commit
pip install pre-commit

# Configurar hooks
pre-commit install

# Ejecutar manualmente
pre-commit run --all-files
```

## 🔧 Desarrollo de Componentes

### Añadir Nueva API

1. **Crear módulo en `src/`:**
```python
# src/nuevo_servicio/__init__.py
# src/nuevo_servicio/api.py
# src/nuevo_servicio/model.py
```

2. **Implementar FastAPI endpoints:**
```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/nuevo", tags=["nuevo"])

class RequestModel(BaseModel):
    data: str

@router.post("/endpoint")
async def nuevo_endpoint(request: RequestModel):
    return {"result": "success"}
```

3. **Crear script de ejecución:**
```python
# run_nuevo_api.py
import uvicorn
from src.nuevo_servicio.api import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
```

### Extender Bot de Telegram

1. **Añadir handler en `src/telegram_bot/handlers.py`:**
```python
async def nuevo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Lógica del handler
    pass

# Registrar handler
application.add_handler(CommandHandler("nuevo", nuevo_handler))
```

2. **Añadir teclado en `src/telegram_bot/keyboards.py`:**
```python
def nuevo_keyboard():
    keyboard = [
        [InlineKeyboardButton("Opción 1", callback_data="opt1")],
        [InlineKeyboardButton("Opción 2", callback_data="opt2")]
    ]
    return InlineKeyboardMarkup(keyboard)
```

### Añadir Nuevo Modelo ML

1. **Crear módulo de modelo:**
```python
# src/nuevo_modelo/model.py
import joblib
from sklearn.base import BaseEstimator

class NuevoModelo(BaseEstimator):
    def __init__(self):
        pass
    
    def fit(self, X, y):
        # Implementar entrenamiento
        return self
    
    def predict(self, X):
        # Implementar predicción
        return predictions
```

2. **Script de entrenamiento:**
```python
# scripts/train_nuevo_modelo.py
from src.nuevo_modelo.model import NuevoModelo

def train_model():
    model = NuevoModelo()
    # Cargar datos
    # Entrenar modelo
    # Guardar modelo
    joblib.dump(model, "data/models/nuevo_modelo.pkl")

if __name__ == "__main__":
    train_model()
```

## 🔍 Debugging y Logging

### Configuración de Logging

```python
import logging
from config.settings import LOG_LEVEL

# Configurar logger
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

### Debug Mode

```bash
# Activar modo debug
export DEBUG_MODE=true

# Ejecutar con logs detallados
python run_bot.py --log-level DEBUG
```

### Profiling

```python
import cProfile
import pstats

# Perfilar función
profiler = cProfile.Profile()
profiler.enable()

# Tu código aquí

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative').print_stats(10)
```

## 🐳 Desarrollo con Docker

### Build Local

```bash
# Build imagen de desarrollo
docker build --target development -t tui-agent:dev .

# Ejecutar container de desarrollo
docker run -it --rm \
  -v $(pwd):/app \
  -p 8001-8003:8001-8003 \
  tui-agent:dev bash
```

### Docker Compose para Desarrollo

```yaml
# docker-compose.dev.yml
version: '3.8'
services:
  app:
    build:
      context: .
      target: development
    volumes:
      - .:/app
      - /app/venv
    ports:
      - "8001-8003:8001-8003"
    environment:
      - DEBUG_MODE=true
```

## 📊 Métricas y Monitoreo

### Añadir Métricas Personalizadas

```python
from prometheus_client import Counter, Histogram, generate_latest

# Definir métricas
REQUEST_COUNT = Counter('requests_total', 'Total requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('request_duration_seconds', 'Request duration')

# Usar en endpoints
@REQUEST_DURATION.time()
async def endpoint():
    REQUEST_COUNT.labels(method='POST', endpoint='/predict').inc()
    # Lógica del endpoint
```

### Health Checks Personalizados

```python
@router.get("/health")
async def health_check():
    checks = {
        "database": await check_database(),
        "model": await check_model_loaded(),
        "external_api": await check_external_api()
    }
    
    if all(checks.values()):
        return {"status": "healthy", "checks": checks}
    else:
        raise HTTPException(status_code=503, detail="Service unhealthy")
```

## 🚀 CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/ci.yml
name: CI/CD Pipeline

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run tests
      run: pytest tests/ --cov=src --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3

  build:
    needs: test
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: docker build -t tui-agent:${{ github.sha }} .
    
    - name: Push to registry
      run: |
        docker tag tui-agent:${{ github.sha }} registry/tui-agent:latest
        docker push registry/tui-agent:latest
```

## 📚 Recursos Adicionales

### Documentación de APIs
- FastAPI: https://fastapi.tiangolo.com/
- Python-telegram-bot: https://python-telegram-bot.readthedocs.io/

### Machine Learning
- Prophet: https://facebook.github.io/prophet/
- Transformers: https://huggingface.co/docs/transformers/
- Scikit-learn: https://scikit-learn.org/

### Mejores Prácticas
- PEP 8: https://pep8.org/
- Python Type Hints: https://docs.python.org/3/library/typing.html
- Async Programming: https://docs.python.org/3/library/asyncio.html

## 🤝 Contribución

1. **Fork** el repositorio
2. **Crear branch** para feature (`git checkout -b feature/nueva-funcionalidad`)
3. **Escribir tests** para nueva funcionalidad
4. **Asegurar** que todos los tests pasan
5. **Seguir** estilo de código (Black + flake8)
6. **Commit** cambios (`git commit -m 'Añadir nueva funcionalidad'`)
7. **Push** al branch (`git push origin feature/nueva-funcionalidad`)
8. **Crear** Pull Request

## 🐛 Troubleshooting

### Problemas Comunes

1. **Error de memoria con modelos:**
   - Reducir batch size
   - Usar modelo más pequeño
   - Aumentar memoria del sistema

2. **Timeout en APIs:**
   - Verificar conectividad de red
   - Aumentar timeout en configuración
   - Optimizar queries de base de datos

3. **Bot no responde:**
   - Verificar token de Telegram
   - Comprobar conectividad a APIs
   - Revisar logs de errores

### Logs Útiles

```bash
# Ver logs en tiempo real
tail -f logs/app.log

# Filtrar errores
grep "ERROR" logs/app.log

# Logs de container
docker logs -f tui-telegram-bot
```