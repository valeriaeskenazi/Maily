"""
Tests básicos para Maily
"""
import pytest
import sys
from pathlib import Path

# Agregar src al path
sys.path.append(str(Path(__file__).parent.parent))

def test_import_config():
    """Test que las configuraciones se importen correctamente"""
    from config.settings import settings
    assert settings is not None
    assert hasattr(settings, 'OPENAI_API_KEY')

def test_import_chat_engine():
    """Test que el chat engine se importe correctamente"""
    from src.llm.chat_engine import MailyChatEngine
    assert MailyChatEngine is not None

def test_import_document_processor():
    """Test que el procesador de documentos se importe correctamente"""
    from src.rag.document_processor import DocumentProcessor
    assert DocumentProcessor is not None

def test_import_validators():
    """Test que los validadores se importen correctamente"""
    from src.utils.validators import InputValidator
    assert InputValidator is not None

if __name__ == "__main__":
    pytest.main([__file__])
