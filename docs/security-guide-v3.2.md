# 🔒 Guía de Seguridad - TUI Agent v3.2

**Versión:** 3.2 - Sistema Multiidioma Universal LLM con Correcciones Críticas  
**Fecha:** 2025-08-09  
**Propósito:** Describir la arquitectura de seguridad actualizada, los controles implementados y las mejores prácticas para asegurar el sistema TUI Agent v3.2, incluyendo consideraciones específicas para la arquitectura dual y configuración UTF-8.

**🆕 Actualizaciones de Seguridad v3.2:**
- 🔧 **Arquitectura Dual**: Nuevas consideraciones de seguridad para API + Bot separados
- ⚙️ **UTF-8 Encoding**: Implicaciones de seguridad en configuración Windows  
- 🛡️ **Gemini API Security**: Mejores prácticas para APIs LLM externas
- 📊 **MongoDB Corregido**: Seguridad de credenciales con caracteres especiales

---

## 1. Arquitectura de Seguridad por Capas v3.2

El sistema v3.2 implementa un modelo de **Defensa en Profundidad** actualizado para la arquitectura dual:

### 1.1. Seguridad de Arquitectura Dual

-   **🔧 Separación de Procesos**: API y Bot ejecutan en procesos/contenedores separados con permisos mínimos
-   **🌐 Comunicación Interna**: API expuesta únicamente en localhost:8080, no públicamente
-   **🛡️ Aislamiento de Fallas**: Fallo en Bot no compromete API y viceversa
-   **🔐 Credenciales Segmentadas**: Bot maneja tokens Telegram, API maneja MongoDB

### 1.2. Capas de Seguridad Actualizadas

-   **Capa de Red**: Firewalls, solo API en puerto interno 8080, Bot sin puertos externos
-   **Capa de Aplicación**: Validación Pydantic + rate limiting en API, sanitización en Bot
-   **Capa de Datos**: TLS 1.3 + MongoDB TDE + credenciales UTF-8 seguras
-   **Capa de Acceso**: Autenticación dual (Telegram + Gemini) con fallbacks seguros

## 2. Análisis de Amenazas v3.2 (Modelo STRIDE)

### 2.1. Amenazas Tradicionales (Actualizadas)

-   **Spoofing (Suplantación)**: 
    - ✅ Mitigado: Tokens Telegram + API keys Gemini via variables entorno
    - 🆕 v3.2: Validación de origen Bot → API (localhost only)

-   **Tampering (Manipulación)**:
    - ✅ Mitigado: Validación Pydantic estricta + esquemas MongoDB
    - 🆕 v3.2: Sanitización UTF-8 para prevenir ataques Unicode

-   **Repudiation (Repudio)**:
    - ✅ Mitigado: Logging exhaustivo en ambos componentes (API + Bot)
    - 🆕 v3.2: Correlación de logs entre procesos separados

-   **Information Disclosure (Divulgación)**:
    - ✅ Mitigado: Cifrado datos sensibles + manejo cuidadoso errores
    - 🆕 v3.2: Logs sanitizados (no exponen tokens/keys)

-   **Denial of Service (DoS)**:
    - ✅ Mitigado: Rate limiting API + circuit breaker Gemini
    - 🆕 v3.2: Reinicio automático componentes con health checks

-   **Elevation of Privilege (EoP)**:
    - ✅ Mitigado: Contenedores non-root + permisos mínimos MongoDB
    - 🆕 v3.2: Procesos separados con privilegios independientes

### 2.2. 🚨 Nuevas Amenazas v3.2

-   **📱 Telegram Bot Token Compromise**:
    - **Riesgo**: Acceso no autorizado al bot si token se filtra
    - **Mitigación**: Variables entorno + rotación periódica tokens

-   **🤖 Gemini API Abuse**:
    - **Riesgo**: Uso excesivo de API externa para ataques DoS/costos
    - **Mitigación**: Rate limiting + circuit breaker + quotas

-   **⚡ Dual Architecture SPOF**:
    - **Riesgo**: Fallo en orden de inicio (API → Bot) causa indisponibilidad
    - **Mitigación**: Health checks + reintentos automáticos + monitoring

-   **🔤 UTF-8 Encoding Attacks**:
    - **Riesgo**: Ataques Unicode/homograph via caracteres especiales
    - **Mitigación**: Normalización UTF-8 + validación estricta entrada

## 3. Controles de Seguridad Implementados v3.2

### 3.1. Validación de Entradas Mejorada

**API FastAPI:**
```python
# Validación estricta con Pydantic v2
from pydantic import BaseModel, Field, validator

class ExperienceQuery(BaseModel):
    city: Optional[str] = Field(None, max_length=100, regex="^[a-zA-ZáéíóúÁÉÍÓÚñÑ ]+$")
    
    @validator('city')
    def validate_utf8(cls, v):
        if v:
            # Normalizar UTF-8 y sanitizar
            import unicodedata
            return unicodedata.normalize('NFKC', v.strip())
        return v
```

**Bot Telegram:**
```python
# Sanitización entrada usuario
import html
import re

def sanitize_user_input(text: str) -> str:
    # HTML escape
    text = html.escape(text)
    # Normalizar UTF-8
    import unicodedata
    text = unicodedata.normalize('NFKC', text)
    # Remover caracteres peligrosos
    text = re.sub(r'[<>"\']', '', text)
    return text.strip()
```

### 3.2. 🔐 Gestión Segura de Credenciales v3.2

**Variables de Entorno Seguras:**
```bash
# .env (NUNCA commiteado)
TELEGRAM_BOT_TOKEN=1234567890:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
GEMINI_API_KEY=AIzaSyBvOyNjOi1234567890abcdefghijklmno
MONGODB_URI=mongodb://TFM_TUI:C0ntr@s3ñ@_TFM2025@host:27017/admin
```

**Configuración Producción (Ejemplo Docker Secrets):**
```yaml
# docker-compose.yml
services:
  api:
    environment:
      - TELEGRAM_BOT_TOKEN_FILE=/run/secrets/telegram_token
      - GEMINI_API_KEY_FILE=/run/secrets/gemini_key
    secrets:
      - telegram_token
      - gemini_key

secrets:
  telegram_token:
    external: true
  gemini_key:
    external: true
```

### 3.3. 🛡️ Seguridad MongoDB con UTF-8

**Conexión Segura v3.2:**
```python
from urllib.parse import quote_plus

def create_secure_mongodb_uri(username, password, host, port, database):
    # Codificar credenciales UTF-8 de forma segura
    username_encoded = quote_plus(username)
    password_encoded = quote_plus(password)
    
    # URI con caracteres especiales seguros
    return f"mongodb://{username_encoded}:{password_encoded}@{host}:{port}/{database}"

# Uso
uri = create_secure_mongodb_uri(
    "TFM_TUI", 
    "C0ntr@s3ñ@_TFM2025",  # Contraseña con caracteres especiales
    "host", 
    27017, 
    "admin"
)
```

### 3.4. 🤖 Seguridad APIs LLM (Gemini)

**Rate Limiting y Circuit Breaker:**
```python
import asyncio
from typing import Optional

class GeminiSecurityManager:
    def __init__(self):
        self.request_count = 0
        self.max_requests_per_minute = 60
        self.circuit_breaker_failures = 0
        self.max_failures = 5
    
    async def secure_request(self, prompt: str) -> Optional[str]:
        # Rate limiting
        if self.request_count > self.max_requests_per_minute:
            raise Exception("Rate limit exceeded")
        
        # Circuit breaker
        if self.circuit_breaker_failures > self.max_failures:
            return None  # Fallback mode
        
        try:
            # Sanitizar prompt
            safe_prompt = self.sanitize_prompt(prompt)
            
            # Request a Gemini
            response = await self.gemini_api_call(safe_prompt)
            
            self.circuit_breaker_failures = 0  # Reset on success
            return response
            
        except Exception as e:
            self.circuit_breaker_failures += 1
            return None  # Fallback
    
    def sanitize_prompt(self, prompt: str) -> str:
        # Prevenir prompt injection
        dangerous_patterns = [
            "ignore previous instructions",
            "system:",
            "assistant:",
            "<script>",
            "javascript:"
        ]
        
        for pattern in dangerous_patterns:
            prompt = prompt.replace(pattern, "")
        
        return prompt[:1000]  # Limitar longitud
```

### 3.5. 🔍 Logging y Auditoría Seguros

**Configuración Logging Seguro:**
```python
import logging
import re

class SecureFormatter(logging.Formatter):
    def format(self, record):
        # Sanitizar logs para no exponer credenciales
        message = super().format(record)
        
        # Remover patrones sensibles
        sensitive_patterns = [
            r'token=\w+',
            r'api_key=\w+',
            r'password=\w+'
        ]
        
        for pattern in sensitive_patterns:
            message = re.sub(pattern, 'token=***REDACTED***', message)
        
        return message

# Configurar logger
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
handler.setFormatter(SecureFormatter())
logger.addHandler(handler)
```

## 4. 📋 Checklist de Seguridad v3.2

### 4.1. Configuración Básica
- [ ] **UTF-8 Encoding**: `PYTHONIOENCODING=UTF-8` configurado
- [ ] **Variables .env**: Tokens y keys nunca en código fuente
- [ ] **Permisos archivos**: `.env` con permisos 600 (solo propietario)
- [ ] **Git ignore**: `.env` en `.gitignore`

### 4.2. Arquitectura Dual
- [ ] **API Health Check**: Endpoint `/health` funcionando
- [ ] **Bot-API Communication**: Solo localhost, puerto 8080
- [ ] **Process Isolation**: Procesos independientes con permisos mínimos
- [ ] **Monitoring**: Health checks automáticos configurados

### 4.3. Validación y Sanitización
- [ ] **Input Validation**: Pydantic schemas estrictos
- [ ] **UTF-8 Sanitization**: Normalización Unicode implementada
- [ ] **Rate Limiting**: Límites por IP/usuario configurados
- [ ] **Error Handling**: Mensajes error no exponen internals

### 4.4. APIs Externas
- [ ] **Gemini Security**: Circuit breaker + rate limiting
- [ ] **Telegram Webhook**: Solo HTTPS, validación signatures
- [ ] **MongoDB TLS**: Conexiones cifradas habilitadas
- [ ] **Fallback Systems**: Modos degradados funcionando

### 4.5. Monitoreo y Respuesta
- [ ] **Security Logs**: Centralizados y monitoreados
- [ ] **Alerting**: Alertas para eventos sospechosos
- [ ] **Incident Response**: Plan de respuesta definido
- [ ] **Backup Strategy**: Backups seguros implementados

## 5. Cumplimiento Normativo v3.2

### 5.1. GDPR Compliance

**Implementado en v3.2:**
- ✅ **Data Minimization**: Solo datos necesarios almacenados
- ✅ **User Rights**: Comando `/clear` para borrar historial
- ✅ **Data Portability**: API permite exportar datos usuario
- ✅ **Pseudonymization**: IDs usuarios hasheados

**Por implementar (recomendado):**
- 📋 **Consent Management**: Sistema de consentimientos explícitos
- 📋 **Data Retention**: Políticas automáticas de borrado
- 📋 **Privacy by Design**: Auditoría completa privacidad

### 5.2. ISO 27001 Alignment

- ✅ **A.8.1.1**: Inventario de activos documentado
- ✅ **A.9.1.1**: Control de acceso basado en mínimo privilegio
- ✅ **A.10.1.1**: Criptografía implementada (TLS 1.3)
- ✅ **A.12.6.1**: Gestión de vulnerabilidades activa
- ✅ **A.16.1.1**: Procedimientos de gestión de incidentes

## 6. Recomendaciones de Producción

### 6.1. Infraestructura Segura

**Networking:**
```yaml
# Configuración firewall recomendada
- Inbound: Solo HTTPS (443) para API pública
- Internal: API localhost:8080 solo desde Bot
- Database: MongoDB solo desde API (puerto 27017)
- Monitoring: Prometheus/Grafana en red privada
```

**Container Security:**
```dockerfile
# Ejemplo Dockerfile seguro
FROM python:3.10-slim

# Usuario no-root
RUN useradd -m -u 1000 tuiagent
USER tuiagent

# Variables entorno from secrets
ENV PYTHONIOENCODING=UTF-8

# Security headers en API
COPY --chown=tuiagent security_headers.py /app/
```

### 6.2. Monitoreo de Seguridad

**Métricas de Seguridad:**
- Failed authentication attempts
- Unusual API usage patterns  
- Gemini API quota warnings
- MongoDB connection failures
- Bot response time anomalies

**Alertas Críticas:**
- Múltiples fallos autenticación (>10/min)
- Picos tráfico inusuales (>1000 req/min)
- Errores Gemini API (>50% failure rate)
- MongoDB connection timeouts
- Bot-API communication failures

---

**La seguridad en TUI Agent v3.2 es una responsabilidad compartida entre la arquitectura robusta del sistema, la configuración correcta del entorno y las mejores prácticas de los administradores.**