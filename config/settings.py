"""
Configuraciones principales de Maily
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Configuraciones de la aplicación"""
    
    # Rutas del proyecto
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    DATA_DIR: Path = PROJECT_ROOT / "data"
    DOCUMENTS_DIR: Path = DATA_DIR / "documents"
    TEMPLATES_DIR: Path = DATA_DIR / "templates"
    VECTOR_DB_DIR: Path = DATA_DIR / "vector_db"
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    # Pinecone (para producción)
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: Optional[str] = None
    PINECONE_INDEX_NAME: str = "maily-documents"
    
    # Base de datos
    DATABASE_URL: str = "sqlite:///./maily.db"  # SQLite por defecto para desarrollo
    
    # Configuración de la aplicación
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = True
    
    # Streamlit
    STREAMLIT_SERVER_PORT: int = 8501
    STREAMLIT_SERVER_ADDRESS: str = "localhost"
    
    # Procesamiento de documentos
    MAX_FILE_SIZE_MB: int = 50
    SUPPORTED_FORMATS: List[str] = ["pdf", "docx", "txt", "csv"]
    
    # Configuración RAG
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    MAX_RESULTS: int = 10
    SIMILARITY_THRESHOLD: float = 0.7
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # Seguridad
    SECRET_KEY: str = "maily-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

    def __post_init__(self):
        """Crear directorios necesarios"""
        self.DATA_DIR.mkdir(exist_ok=True)
        self.DOCUMENTS_DIR.mkdir(exist_ok=True)
        self.TEMPLATES_DIR.mkdir(exist_ok=True)
        self.VECTOR_DB_DIR.mkdir(exist_ok=True)

# Instancia global de configuraciones
settings = Settings()

# Validar configuraciones críticas
def validate_settings():
    """Validar que las configuraciones críticas estén presentes"""
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY es requerida. Por favor configúrala en .env")
    
    if settings.ENVIRONMENT == "production" and not settings.PINECONE_API_KEY:
        print("⚠️  Warning: Ejecutando en producción sin Pinecone configurado")
    
    return True
