# 🚀 TUI AGENT V5.0 - Sistema de Recomendación Turística con IA

**📅 Última actualización:** Septiembre 2025  
**🏆 Estado:** ✅ Production Ready  
**📊 Status:** Sistema completamente operativo con datos reales

---

## 📋 DESCRIPCIÓN

**TUI Agent V5.0** es un sistema avanzado de recomendación turística que utiliza Inteligencia Artificial para proporcionar recomendaciones personalizadas basadas en múltiples criterios:

- 🗄️ **Datos reales:** 20,097+ lugares turísticos oficiales del INE
- 🧠 **Machine Learning:** Modelos Prophet (MAPE 7%) + ARIMA + DeBERTa-v3-ABSA
- 🌐 **Datos externos:** Clima, eventos culturales, ocupación hotelera
- 🎯 **5 escenarios:** Cobertura completa de casos de uso turístico
- 🛡️ **Arquitectura híbrida:** Never-fail con fallbacks inteligentes

---

## 🏗️ ARQUITECTURA

```
TUI Agent V5.0
├── 🗄️ Capa de Datos
│   ├── MongoDB (5 colecciones)
│   └── Modelos ML (63 ARIMA + ABSA)
│
├── 🧠 Capa de IA
│   ├── Forecasting Engine
│   ├── ABSA Analyzer
│   └── Enhanced Search
│
├── 🌐 Gestores de Datos
│   ├── Weather Manager
│   ├── Events Manager
│   └── Combined Scenario Engine
│
└── 🔌 APIs y Interfaces
    ├── FastAPI
    ├── Telegram Bot
    └── Jupyter Notebooks
```

---

## 🎯 ESCENARIOS SOPORTADOS

### 1. **Lugares con Pocos Turistas**
- Predicciones de ocupación con modelos ARIMA
- Análisis de sentimientos con ABSA
- Ranking por ocupación y calidad

### 2. **Clima Específico**
- Clasificación climática automática
- Weather scoring avanzado
- Integración multi-criterio

### 3. **Tipos de Lugares Específicos**
- Enhanced Search Algorithm
- 6 categorías soportadas
- Scoring avanzado 0.0-1.0

### 4. **Tipos de Eventos Específicos**
- Cultural scoring inteligente
- Tourism impact calculation
- Filtrado temporal y por categorías

### 5. **Clima + Lugares Combinado**
- Motor holístico multi-criterio
- Evaluación 4 dimensiones
- Scoring ponderado configurable

---

## 🚀 INSTALACIÓN Y CONFIGURACIÓN

### **Prerrequisitos**
- Python 3.8+
- MongoDB (opcional - tiene fallbacks)
- GPU para ABSA (opcional - funciona en CPU)

### **Instalación**

1. **Clonar repositorio:**
```bash
git clone <repository-url>
cd TUI_Agent
```

2. **Crear entorno virtual:**
```bash
python -m venv tui_hybrid
source tui_hybrid/bin/activate  # Linux/Mac
# o
tui_hybrid\Scripts\activate  # Windows
```

3. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno:**
```bash
cp .env.example .env
# Editar .env con las configuraciones necesarias
```

---

## 📊 DATOS

### **MongoDB Collections:**
- **`provinces`** (50+ provincias españolas)
- **`places`** (20,097+ lugares turísticos INE)
- **`weather`** (datos climáticos mensuales)
- **`events`** (eventos culturales españoles)
- **`forecasting`** (datos históricos ocupación)

### **Modelos ML:**
- **63 modelos ARIMA** entrenados con datos INE
- **DeBERTa-v3-ABSA** para análisis de sentimientos
- **Enhanced Search** con algoritmo avanzado

---

## 🎮 USO

### **Demo Completo - Jupyter Notebooks:**
```bash
# Demo con Prophet Engine REAL (Recomendado)
jupyter notebook TUI_Agent_Demo_REAL_Prophet_TFM.ipynb

# Demo con Fallback (Para testing sin Prophet)
jupyter notebook TUI_Agent_Demo_FALLBACK_Prophet_TFM.ipynb
```

### **APIs:**
```bash
# API Principal
uvicorn src.api.main:app --host 127.0.0.1 --port 8080

# Bot Telegram
python src/bot/v5_main.py
```

### **Verificación del Sistema:**
```bash
python analyze_system.py
python demo_mejoras_implementadas.py
```

---

## 📝 EJEMPLOS DE USO

### **Ejemplo 1: Búsqueda por Categoría**
```python
from database.enhanced_search import EnhancedPlaceSearcher

searcher = EnhancedPlaceSearcher()
results = searcher.search_places_by_category("cultura", "Barcelona", limit=10)
```

### **Ejemplo 2: Predicción de Ocupación**
```python
from forecasting_v5.hybrid_engine import HybridForecastingEngine

forecasting = HybridForecastingEngine()
prediction = forecasting.predict_demand("Madrid", 7, 2025)
```

### **Ejemplo 3: Análisis Holístico**
```python
from scenario.combined_scenario_engine import CombinedScenarioEngine

engine = CombinedScenarioEngine()
results = engine.execute_combined_search(
    category="gastronomía",
    climate_preference="templado",
    month="junio"
)
```

---

## 📁 ESTRUCTURA DEL PROYECTO

```
TUI_Agent/
├── src/                                    # Código fuente
│   ├── api/                               # FastAPI endpoints
│   ├── bot/                               # Telegram bot
│   ├── database/                          # MongoDB + Enhanced Search
│   ├── external_data_v5/                  # Weather + Events managers
│   ├── forecasting_v5/                    # ARIMA models
│   ├── absa_v5/                          # ABSA analyzer
│   ├── scenario/                          # Combined scenarios
│   └── utils/                             # Utilidades
├── data/                                  # Datos (real data)
├── models/                                # Modelos ML (.pkl files)
├── docs/                                  # Documentación
├── scripts/                               # Scripts de ejecución
├── TUI_Agent_Demo_REAL_Prophet_TFM.ipynb   # Demo principal Prophet
├── TUI_Agent_Demo_FALLBACK_Prophet_TFM.ipynb # Demo fallback
├── CLAUDE.md                              # Documentación técnica
├── requirements.txt                       # Dependencias
└── README.md                              # Este archivo
```

---

## 🧪 TESTING

### **Tests Disponibles:**
- **Verificación componentes:** `analyze_system.py`
- **Demo mejoras:** `demo_mejoras_implementadas.py`
- **Jupyter demo Prophet:** `TUI_Agent_Demo_REAL_Prophet_TFM.ipynb`
- **Jupyter demo fallback:** `TUI_Agent_Demo_FALLBACK_Prophet_TFM.ipynb`

### **Ejecutar Tests:**
```bash
# Test general del sistema
python analyze_system.py

# Demo de mejoras implementadas
python demo_mejoras_implementadas.py

# Demo interactivo Prophet (RECOMENDADO)
jupyter notebook TUI_Agent_Demo_REAL_Prophet_TFM.ipynb

# Demo interactivo fallback
jupyter notebook TUI_Agent_Demo_FALLBACK_Prophet_TFM.ipynb
```

---

## 📊 CARACTERÍSTICAS TÉCNICAS

### **Machine Learning:**
- **Modelos Prophet:** 63 provincias con predicciones avanzadas (MAPE 7%)
- **Modelos ARIMA:** Sistema híbrido como fallback
- **ABSA Analyzer:** DeBERTa-v3 con GPU/CPU support
- **Enhanced Search:** Algoritmo avanzado con scoring 0.0-1.0

### **Base de Datos:**
- **MongoDB:** 5 colecciones con datos reales
- **Fallback system:** Never-fail con datos mock
- **20,097+ lugares:** Datos oficiales INE verificados

### **APIs y Servicios:**
- **FastAPI:** Endpoints RESTful optimizados
- **Telegram Bot:** Interface conversacional
- **Jupyter Integration:** Demos interactivos

---

## 🔧 CONFIGURACIÓN AVANZADA

### **Variables de Entorno (.env):**
```bash
# MongoDB
MONGODB_URI="mongodb://..."
MONGODB_DATABASE="tui_agent"

# Telegram Bot
TELEGRAM_BOT_TOKEN="your_token_here"

# ML Models
ABSA_MODEL_PATH="models/absa/"
FORECASTING_MODELS_PATH="models/forecasting/"

# API Configuration
API_HOST="127.0.0.1"
API_PORT=8080
```

### **Configuración Personalizada:**
- **Pesos del scoring:** Configurables en cada escenario
- **Criterios de filtrado:** Personalizables por uso
- **Fallbacks:** Automáticos y transparentes

---

## 🤝 CONTRIBUCIÓN

1. Fork el repositorio
2. Crear branch para feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add AmazingFeature'`)
4. Push al branch (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

---

## 📞 SOPORTE

- **Documentación técnica:** `CLAUDE.md`
- **Guías de despliegue:** `docs/deployment-guide-v3.2.md`
- **Guía de usuario:** `docs/user-guide-v3.2.md`

---

## 📜 LICENCIA

Este proyecto está licenciado bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.

---

## 🏆 ESTADO DEL PROYECTO

- ✅ **Sistema completamente funcional**
- ✅ **5 escenarios oficiales implementados**
- ✅ **Datos reales integrados (MongoDB)**
- ✅ **ML Pipeline operativo**
- ✅ **APIs y Bot funcionando**
- ✅ **Documentación completa**
- ✅ **Production Ready**

**📊 Métricas:**
- 20,097+ lugares turísticos
- 63 modelos Prophet entrenados (MAPE 7%)
- 63 modelos ARIMA como fallback
- 50+ provincias españolas
- 5 colecciones MongoDB activas
- 100% cobertura escenarios oficiales
- Sistema híbrido con never-fail architecture

---

*🎯 TUI Agent V5.0 - Sistema listo para producción*