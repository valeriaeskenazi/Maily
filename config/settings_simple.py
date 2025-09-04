"""
Configuraciones ultra-simplificadas para Maily MVP
Sin dependencias problemáticas
"""
import os
from pathlib import Path
from typing import List, Optional

class Settings:
    """Configuraciones simplificadas"""
    
    def __init__(self):
        # Rutas del proyecto
        self.PROJECT_ROOT = Path(__file__).parent.parent
        self.DATA_DIR = self.PROJECT_ROOT / "data"
        self.DOCUMENTS_DIR = self.DATA_DIR / "documents"
        self.TEMPLATES_DIR = self.DATA_DIR / "templates"
        self.VECTOR_DB_DIR = self.DATA_DIR / "vector_db"
        
        # OpenAI (lo más importante)
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
        self.OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")
        
        # Configuración de la aplicación
        self.ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.DEBUG = os.getenv("DEBUG", "True").lower() == "true"
        
        # Procesamiento de documentos
        self.MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
        self.SUPPORTED_FORMATS = ["pdf", "docx", "txt", "csv"]
        
        # RAG básico
        self.CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
        self.CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
        self.MAX_RESULTS = int(os.getenv("MAX_RESULTS", "10"))
        self.SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
        
        # Crear directorios si no existen
        self._create_directories()
    
    def _create_directories(self):
        """Crear directorios necesarios"""
        for directory in [self.DATA_DIR, self.DOCUMENTS_DIR, self.TEMPLATES_DIR, self.VECTOR_DB_DIR]:
            directory.mkdir(exist_ok=True, parents=True)

# Instancia global
settings = Settings()

def validate_settings():
    """Validar configuraciones básicas"""
    if not settings.OPENAI_API_KEY:
        print("⚠️  WARNING: OPENAI_API_KEY no configurada")
        return False
    return True
