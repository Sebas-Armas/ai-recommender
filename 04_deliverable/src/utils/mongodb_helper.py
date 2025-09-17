#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MongoDB Connection Helper
Construye URIs automáticamente con encoding correcto para caracteres especiales
"""
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

def build_mongodb_uri():
    """
    Construye URI de MongoDB automáticamente con encoding de caracteres especiales
    
    Utiliza variables de entorno naturales:
    - MONGO_HOST
    - MONGO_PORT
    - MONGO_USER  
    - MONGO_PASSWORD (con caracteres especiales naturales)
    - MONGO_DATABASE
    
    Returns:
        str: URI de MongoDB correctamente encodificada
    """
    load_dotenv()
    
    host = os.getenv('MONGO_HOST', 'localhost')
    port = os.getenv('MONGO_PORT', '27017')
    user = os.getenv('MONGO_USER', '')
    password = os.getenv('MONGO_PASSWORD', '')
    database = os.getenv('MONGO_DATABASE', 'admin')
    
    if user and password:
        # Encoding automático de credenciales con caracteres especiales
        user_encoded = quote_plus(user)
        password_encoded = quote_plus(password)
        
        uri = f"mongodb://{user_encoded}:{password_encoded}@{host}:{port}/{database}"
    else:
        uri = f"mongodb://{host}:{port}/{database}"
    
    return uri

def get_mongodb_uri():
    """
    Obtiene URI de MongoDB con fallback a MONGODB_URI legacy
    
    Returns:
        str: URI de MongoDB
    """
    # Primero intentar construcción automática
    try:
        uri = build_mongodb_uri()
        if 'localhost' not in uri:  # Si tiene configuración real
            return uri
    except Exception:
        pass
    
    # Fallback a MONGODB_URI legacy
    load_dotenv()
    return os.getenv('MONGODB_URI', 'mongodb://localhost:27017/tui_agent')

if __name__ == "__main__":
    # Test de la función
    uri = get_mongodb_uri()
    print(f"MongoDB URI: {uri}")
    
    # Mostrar componentes
    load_dotenv()
    print(f"Host: {os.getenv('MONGO_HOST')}")
    print(f"User: {os.getenv('MONGO_USER')}")
    print(f"Password: {'*' * len(os.getenv('MONGO_PASSWORD', ''))}")