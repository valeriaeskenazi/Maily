"""
Procesador de documentos para Maily
Maneja la carga, procesamiento y extracción de texto de diferentes formatos
"""
import os
import mimetypes
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import hashlib
from datetime import datetime

# Document processing
# import pypdf2  # Comentado por problemas de instalación
try:
    import pypdf2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("⚠️ PyPDF2 no disponible - PDFs no se procesarán")
from docx import Document as DocxDocument
import pandas as pd

# Utilities
from loguru import logger

@dataclass
class DocumentMetadata:
    """Metadatos de un documento"""
    filename: str
    file_path: str
    file_type: str
    size_bytes: int
    hash: str
    upload_date: datetime
    processed_date: Optional[datetime] = None
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    
class DocumentProcessor:
    """Procesador principal de documentos"""
    
    def __init__(self, max_file_size_mb: int = 50):
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.supported_formats = {'.pdf', '.docx', '.txt', '.csv'}
        
    def process_file(self, file_path: str) -> Tuple[str, DocumentMetadata]:
        """
        Procesa un archivo y extrae su contenido textual
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            Tuple[str, DocumentMetadata]: Contenido del texto y metadatos
        """
        path = Path(file_path)
        
        # Validaciones básicas
        if not path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {file_path}")
            
        if not path.suffix.lower() in self.supported_formats:
            raise ValueError(f"Formato no soportado: {path.suffix}")
            
        file_size = path.stat().st_size
        if file_size > self.max_file_size_bytes:
            raise ValueError(f"Archivo demasiado grande: {file_size / 1024 / 1024:.1f}MB")
        
        # Generar hash del archivo
        file_hash = self._generate_file_hash(file_path)
        
        # Crear metadatos básicos
        metadata = DocumentMetadata(
            filename=path.name,
            file_path=str(path.absolute()),
            file_type=path.suffix.lower(),
            size_bytes=file_size,
            hash=file_hash,
            upload_date=datetime.now()
        )
        
        # Extraer contenido según el tipo
        try:
            if path.suffix.lower() == '.pdf':
                content, extra_metadata = self._process_pdf(file_path)
            elif path.suffix.lower() == '.docx':
                content, extra_metadata = self._process_docx(file_path)
            elif path.suffix.lower() == '.txt':
                content, extra_metadata = self._process_txt(file_path)
            elif path.suffix.lower() == '.csv':
                content, extra_metadata = self._process_csv(file_path)
            else:
                raise ValueError(f"Procesador no implementado para: {path.suffix}")
                
            # Actualizar metadatos
            metadata.processed_date = datetime.now()
            metadata.word_count = len(content.split())
            
            if extra_metadata:
                if 'page_count' in extra_metadata:
                    metadata.page_count = extra_metadata['page_count']
                    
            logger.info(f"Documento procesado: {path.name} ({metadata.word_count} palabras)")
            
            return content, metadata
            
        except Exception as e:
            logger.error(f"Error procesando {file_path}: {str(e)}")
            raise
    
    def _process_pdf(self, file_path: str) -> Tuple[str, Dict]:
        """Procesar archivo PDF"""
        if not PDF_AVAILABLE:
            return "[PDF no disponible - instalar PyPDF2]", {"error": "PyPDF2 no disponible"}
        
        try:
            with open(file_path, 'rb') as file:
                reader = pypdf2.PdfReader(file)
                text_content = []
                
                for page_num, page in enumerate(reader.pages):
                    try:
                        text = page.extract_text()
                        if text.strip():
                            text_content.append(f"[Página {page_num + 1}]\n{text}\n")
                    except Exception as e:
                        logger.warning(f"Error extrayendo página {page_num + 1}: {str(e)}")
                        continue
                
                content = "\n".join(text_content)
                metadata = {"page_count": len(reader.pages)}
                
                return content, metadata
                
        except Exception as e:
            logger.error(f"Error procesando PDF {file_path}: {str(e)}")
            raise
    
    def _process_docx(self, file_path: str) -> Tuple[str, Dict]:
        """Procesar archivo DOCX"""
        try:
            doc = DocxDocument(file_path)
            paragraphs = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)
            
            # Procesar tablas también
            for table in doc.tables:
                table_text = []
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells]
                    table_text.append(" | ".join(row_text))
                if table_text:
                    paragraphs.append("[TABLA]\n" + "\n".join(table_text) + "\n[/TABLA]")
            
            content = "\n\n".join(paragraphs)
            metadata = {"paragraph_count": len(doc.paragraphs), "table_count": len(doc.tables)}
            
            return content, metadata
            
        except Exception as e:
            logger.error(f"Error procesando DOCX {file_path}: {str(e)}")
            raise
    
    def _process_txt(self, file_path: str) -> Tuple[str, Dict]:
        """Procesar archivo TXT"""
        try:
            # Intentar diferentes encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                        metadata = {"encoding": encoding, "line_count": content.count('\n') + 1}
                        return content, metadata
                except UnicodeDecodeError:
                    continue
                    
            raise ValueError("No se pudo decodificar el archivo TXT con ningún encoding soportado")
            
        except Exception as e:
            logger.error(f"Error procesando TXT {file_path}: {str(e)}")
            raise
    
    def _process_csv(self, file_path: str) -> Tuple[str, Dict]:
        """Procesar archivo CSV"""
        try:
            # Leer CSV
            df = pd.read_csv(file_path, encoding='utf-8')
            
            # Convertir a texto estructurado
            content_parts = []
            content_parts.append(f"[DATOS CSV - {len(df)} filas, {len(df.columns)} columnas]")
            content_parts.append(f"Columnas: {', '.join(df.columns)}")
            content_parts.append("")
            
            # Incluir muestra de datos
            sample_size = min(10, len(df))
            content_parts.append(f"Muestra de datos (primeras {sample_size} filas):")
            content_parts.append(df.head(sample_size).to_string())
            
            # Estadísticas básicas para columnas numéricas
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                content_parts.append("\nEstadísticas numéricas:")
                content_parts.append(df[numeric_cols].describe().to_string())
            
            content = "\n".join(content_parts)
            metadata = {
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": df.columns.tolist()
            }
            
            return content, metadata
            
        except Exception as e:
            logger.error(f"Error procesando CSV {file_path}: {str(e)}")
            raise
    
    def _generate_file_hash(self, file_path: str) -> str:
        """Generar hash SHA-256 del archivo"""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def get_file_info(self, file_path: str) -> Dict:
        """Obtener información básica del archivo sin procesarlo"""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {file_path}")
        
        stat = path.stat()
        
        return {
            "filename": path.name,
            "size_bytes": stat.st_size,
            "size_mb": stat.st_size / (1024 * 1024),
            "extension": path.suffix.lower(),
            "is_supported": path.suffix.lower() in self.supported_formats,
            "created": datetime.fromtimestamp(stat.st_ctime),
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "mime_type": mimetypes.guess_type(file_path)[0]
        }
    
    def batch_process(self, file_paths: List[str]) -> List[Tuple[str, DocumentMetadata, Optional[Exception]]]:
        """
        Procesar múltiples archivos en lote
        
        Args:
            file_paths: Lista de rutas de archivos
            
        Returns:
            Lista de tuplas (contenido, metadatos, error)
        """
        results = []
        
        for file_path in file_paths:
            try:
                content, metadata = self.process_file(file_path)
                results.append((content, metadata, None))
            except Exception as e:
                logger.error(f"Error procesando {file_path}: {str(e)}")
                results.append(("", None, e))
        
        return results

class DocumentChunker:
    """Dividir documentos en chunks para RAG"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def chunk_text(self, text: str, metadata: DocumentMetadata) -> List[Dict]:
        """
        Dividir texto en chunks con metadatos
        
        Args:
            text: Texto a dividir
            metadata: Metadatos del documento
            
        Returns:
            Lista de chunks con metadatos
        """
        # Dividir por párrafos primero
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""
        chunk_number = 1
        
        for paragraph in paragraphs:
            # Si el párrafo actual cabe en el chunk
            if len(current_chunk) + len(paragraph) <= self.chunk_size:
                current_chunk += paragraph + "\n\n"
            else:
                # Guardar chunk actual si no está vacío
                if current_chunk.strip():
                    chunks.append(self._create_chunk(current_chunk, metadata, chunk_number))
                    chunk_number += 1
                
                # Comenzar nuevo chunk
                if len(paragraph) <= self.chunk_size:
                    current_chunk = paragraph + "\n\n"
                else:
                    # Párrafo demasiado largo, dividir por oraciones
                    sentences = paragraph.split('. ')
                    for sentence in sentences:
                        if len(current_chunk) + len(sentence) <= self.chunk_size:
                            current_chunk += sentence + ". "
                        else:
                            if current_chunk.strip():
                                chunks.append(self._create_chunk(current_chunk, metadata, chunk_number))
                                chunk_number += 1
                            current_chunk = sentence + ". "
        
        # Agregar último chunk si no está vacío
        if current_chunk.strip():
            chunks.append(self._create_chunk(current_chunk, metadata, chunk_number))
        
        return chunks
    
    def _create_chunk(self, text: str, metadata: DocumentMetadata, chunk_number: int) -> Dict:
        """Crear un chunk con metadatos"""
        return {
            "text": text.strip(),
            "chunk_number": chunk_number,
            "source_file": metadata.filename,
            "file_path": metadata.file_path,
            "file_type": metadata.file_type,
            "upload_date": metadata.upload_date.isoformat(),
            "file_hash": metadata.hash,
            "word_count": len(text.split())
        }
