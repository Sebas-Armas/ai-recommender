# 🔧 SCRIPTS DE GESTIÓN DEL PROYECTO TUI AGENT

## 📁 Archivos Incluidos

| Script | Propósito | Tiempo Estimado |
|--------|-----------|-----------------|
| `CloseAll.bat` | Cierra todos los procesos del proyecto | 10-15 segundos |
| `OpenAll.bat` | Levanta todas las APIs + Bot + Tests | 2-3 minutos |
| `TestCycle.bat` | Demuestra ciclo completo Close → Open | 3-4 minutos |
| `test_batch_scripts.py` | Verificación programática del estado | 5-10 segundos |

---

## 🚀 GUÍA DE USO

### **CloseAll.bat - Cerrar Todo**
```bash
# Ejecutar desde D:\TUI_Agent\
CloseAll.bat
```

**¿Qué hace?**
1. ✅ Cierra APIs por puerto específico (8001, 8002, 8003)
2. ✅ Termina procesos por nombre de archivo
3. ✅ Verifica puertos liberados
4. ✅ Muestra procesos Python restantes (si los hay)
5. ✅ Opción para forzar cierre de todos los Python

**Salida esperada:**
```
[1/6] Cerrando Forecasting API (Puerto 8001)...
[2/6] Cerrando Sentiment API (Puerto 8002)...
[3/6] Cerrando Recommender API (Puerto 8003)...
[OK] Todos los puertos del proyecto liberados
```

---

### **OpenAll.bat - Abrir Todo**
```bash
# Ejecutar desde D:\TUI_Agent\
OpenAll.bat
```

**¿Qué hace?**
1. ✅ Verifica entorno E_TFM y archivos necesarios
2. ✅ Ejecuta CloseAll.bat automáticamente (limpieza)
3. ✅ Abre 4 ventanas separadas:
   - `TUI Forecasting API` (Puerto 8001)
   - `TUI Sentiment API` (Puerto 8002) 
   - `TUI Recommender API` (Puerto 8003)
   - `TUI Telegram Bot`
4. ✅ Espera tiempos escalonados para inicialización
5. ✅ Ejecuta health checks automáticos
6. ✅ Realiza pruebas funcionales
7. ✅ Muestra URLs de documentación

**Salida esperada:**
```
[1/4] Iniciando Forecasting API (Puerto 8001)...
[2/4] Iniciando Sentiment API (Puerto 8002)...
[3/4] Iniciando Recommender API (Puerto 8003)...
[4/4] Iniciando Telegram Bot...

[HEALTH CHECK] Verificando estado de las APIs...
[OK] Forecasting API respondiendo
[OK] Sentiment API respondiendo  
[OK] Recommender API respondiendo

[TEST 1] Probando prediccion de demanda Madrid... [OK]
[TEST 2] Probando analisis de sentimiento... [OK]
[TEST 3] Probando recomendaciones Madrid cultura... [OK]

[SERVICES RUNNING]:
- Forecasting API: http://localhost:8001/docs
- Sentiment API:   http://localhost:8002/docs  
- Recommender API: http://localhost:8003/docs
- Telegram Bot:    https://t.me/tui_travel_agent_bot
```

---

### **TestCycle.bat - Demostración Completa**
```bash
# Ejecutar desde D:\TUI_Agent\
TestCycle.bat
```

**¿Qué hace?**
1. ✅ Ejecuta CloseAll.bat
2. ✅ Espera 10 segundos
3. ✅ Verifica puertos liberados
4. ✅ Ejecuta OpenAll.bat
5. ✅ Demuestra el ciclo completo de gestión

---

### **test_batch_scripts.py - Verificación Programática**
```bash
# Ejecutar desde D:\TUI_Agent\
E_TFM\Scripts\python.exe test_batch_scripts.py
```

**¿Qué hace?**
1. ✅ Verifica estado actual de las APIs
2. ✅ Realiza health checks
3. ✅ Ejecuta pruebas funcionales
4. ✅ Reporta estado general del sistema

---

## 🔍 SOLUCIÓN DE PROBLEMAS

### **Error: "No se encuentra el entorno E_TFM"**
- **Causa:** Ejecutando desde directorio incorrecto
- **Solución:** Navegar a `D:\TUI_Agent\` antes de ejecutar

### **Error: APIs no responden después de OpenAll.bat**
- **Causa:** Tiempo insuficiente de inicialización
- **Solución:** Esperar 1-2 minutos adicionales y probar health checks manualmente

### **Error: Puerto ya en uso**
- **Causa:** Procesos anteriores no terminaron correctamente
- **Solución:** Ejecutar CloseAll.bat y esperar antes de reiniciar

### **Error: Procesos Python restantes**
- **Causa:** Algunos procesos no se cerraron automáticamente
- **Solución:** En CloseAll.bat, descomentar `taskkill /f /im python.exe /t`

---

## 📊 MONITOREO Y LOGS

### **Ventanas Abiertas por OpenAll.bat:**
Cada servicio se ejecuta en su propia ventana de comandos:

1. **TUI Forecasting API** - Logs de predicciones y Prophet
2. **TUI Sentiment API** - Logs de BERT y análisis de texto  
3. **TUI Recommender API** - Logs de recomendaciones y ML
4. **TUI Telegram Bot** - Logs de conversaciones y webhooks

### **URLs de Monitoreo:**
- Forecasting: http://localhost:8001/docs
- Sentiment: http://localhost:8002/docs
- Recommender: http://localhost:8003/docs
- Health Checks: `{URL}/health`

---

## ⚡ COMANDOS RÁPIDOS

```bash
# Ciclo básico de desarrollo
CloseAll.bat         # Cerrar todo
OpenAll.bat          # Abrir todo + tests

# Verificación rápida
E_TFM\Scripts\python.exe test_batch_scripts.py

# Demo completa
TestCycle.bat

# Health checks manuales
curl http://localhost:8001/health
curl http://localhost:8002/health  
curl http://localhost:8003/health
```

---

## 🎯 CARACTERÍSTICAS AVANZADAS

### **Gestión Inteligente de Procesos**
- Detección por puerto específico
- Identificación por línea de comandos
- Limpieza escalonada y verificación

### **Inicialización Escalonada**
- APIs con tiempos de espera optimizados
- Carga de modelos ML sin conflictos
- Verificación automática de salud

### **Testing Integrado**
- Health checks automáticos
- Pruebas funcionales end-to-end
- Validación de respuestas JSON

### **Documentación Automática**
- URLs de Swagger generadas automáticamente
- Logs detallados en ventanas separadas
- Información de estado en tiempo real

---

**🏆 Los scripts están listos para uso en producción y desarrollo**