"""
Configuracin centralizada del proyecto TFM - TUI Challenge
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path
from typing import Optional
import os

class Settings(BaseSettings):
    """Configuracin principal del proyecto"""
    
    # Proyecto
    PROJECT_NAME: str = "TFM - Agente Inteligente TUI"
    VERSION: str = "1.0.0"
    DEBUG: bool = Field(False, env="DEBUG")
    
    # Rutas del proyecto  
    BASE_DIR: Path = Path(__file__).parent.parent.parent  # Ir a directorio raíz
    DATA_RAW_DIR: Path = BASE_DIR / "data" / "raw"
    DATA_PROCESSED_DIR: Path = BASE_DIR / "data" / "processed"
    MODELS_DIR: Path = BASE_DIR / "data" / "models"  # Corregir ruta de modelos
    LOGS_DIR: Path = BASE_DIR / "logs"
    
    # Database PostgreSQL
    DATABASE_URL: str = Field(..., env="DATABASE_URL")
    DB_HOST: str = Field("localhost", env="DB_HOST")
    DB_PORT: int = Field(5432, env="DB_PORT")
    DB_NAME: str = Field("tfm_tui", env="DB_NAME")
    DB_USER: str = Field("postgres", env="DB_USER")
    DB_PASSWORD: str = Field(..., env="DB_PASSWORD")
    
    # Redis Cache
    REDIS_URL: str = Field("redis://localhost:6379", env="REDIS_URL")
    REDIS_HOST: str = Field("localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT")
    CACHE_TTL: int = Field(3600, env="CACHE_TTL")  # 1 hora por defecto
    
    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = Field(..., env="TELEGRAM_BOT_TOKEN")
    TELEGRAM_WEBHOOK_URL: Optional[str] = Field(None, env="TELEGRAM_WEBHOOK_URL")
    
    # APIs Externas
    OPENAI_API_KEY: Optional[str] = Field(None, env="OPENAI_API_KEY")
    OPENWEATHER_API_KEY: Optional[str] = Field(None, env="OPENWEATHER_API_KEY")
    GOOGLE_PLACES_API_KEY: Optional[str] = Field(None, env="GOOGLE_PLACES_API_KEY")
    
    # FastAPI
    API_HOST: str = Field("0.0.0.0", env="API_HOST")
    API_PORT: int = Field(8000, env="API_PORT")
    API_WORKERS: int = Field(1, env="API_WORKERS")
    
    # ML Models
    MODEL_FORECASTING_PATH: Path = MODELS_DIR / "forecasting_model.pkl"
    MODEL_SENTIMENT_PATH: str = "dccuchile/bert-base-spanish-wwm-uncased"
    MODEL_CACHE_DIR: Path = MODELS_DIR / "cache"
    
    # Procesamiento
    BATCH_SIZE: int = Field(1000, env="BATCH_SIZE")
    MAX_WORKERS: int = Field(4, env="MAX_WORKERS")
    
    # Logging
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env

# Instancia global de configuracin
settings = Settings()

# Crear directorios necesarios
def create_project_dirs():
    """Crea los directorios necesarios del proyecto"""
    dirs_to_create = [
        settings.DATA_PROCESSED_DIR,
        settings.MODELS_DIR,
        settings.LOGS_DIR,
        settings.MODEL_CACHE_DIR,
    ]
    
    for dir_path in dirs_to_create:
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f" Directorio creado/verificado: {dir_path}")

if __name__ == "__main__":
    create_project_dirs()