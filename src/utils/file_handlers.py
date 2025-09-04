"""
Manejadores de archivos para Maily
Utilidades para trabajar con diferentes tipos de archivos
"""
import os
import mimetypes
from pathlib import Path
from typing import List, Dict, Optional, Union, BinaryIO
import tempfile
import shutil
from datetime import datetime

# File handling
import zipfile
import tarfile

# Utilities
from loguru import logger
from config.settings import settings

class FileManager:
    """Gestor de archivos para Maily"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path) if base_path else settings.DOCUMENTS_DIR
        self.base_path.mkdir(exist_ok=True, parents=True)
        
        # Configurar límites y tipos permitidos
        self.max_file_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        self.allowed_extensions = set(f'.{ext}' for ext in settings.SUPPORTED_FORMATS)
        
        logger.info(f"📁 FileManager inicializado en: {self.base_path}")
    
    def save_uploaded_file(self, file_data: Union[BinaryIO, bytes], filename: str, subfolder: str = None) -> str:
        """
        Guardar archivo subido por el usuario
        
        Args:
            file_data: Datos del archivo (bytes o file-like object)
            filename: Nombre del archivo
            subfolder: Subcarpeta opcional
            
        Returns:
            str: Ruta completa del archivo guardado
        """
        try:
            # Validar extensión
            file_path = Path(filename)
            if file_path.suffix.lower() not in self.allowed_extensions:
                raise ValueError(f"Tipo de archivo no permitido: {file_path.suffix}")
            
            # Crear ruta de destino
            if subfolder:
                dest_dir = self.base_path / subfolder
                dest_dir.mkdir(exist_ok=True, parents=True)
            else:
                dest_dir = self.base_path
            
            # Generar nombre único si el archivo existe
            dest_path = self._get_unique_filename(dest_dir / filename)
            
            # Guardar archivo
            if hasattr(file_data, 'read'):
                # Es un file-like object
                with open(dest_path, 'wb') as f:
                    shutil.copyfileobj(file_data, f)
            else:
                # Son bytes directos
                with open(dest_path, 'wb') as f:
                    f.write(file_data)
            
            # Verificar tamaño
            file_size = dest_path.stat().st_size
            if file_size > self.max_file_size:
                dest_path.unlink()  # Eliminar archivo
                raise ValueError(f"Archivo demasiado grande: {file_size / 1024 / 1024:.1f}MB")
            
            logger.info(f"✅ Archivo guardado: {dest_path.name} ({file_size / 1024:.1f}KB)")
            return str(dest_path)
            
        except Exception as e:
            logger.error(f"Error guardando archivo {filename}: {str(e)}")
            raise
    
    def _get_unique_filename(self, filepath: Path) -> Path:
        """Generar nombre único para evitar conflictos"""
        if not filepath.exists():
            return filepath
        
        counter = 1
        stem = filepath.stem
        suffix = filepath.suffix
        parent = filepath.parent
        
        while True:
            new_name = f"{stem}_{counter}{suffix}"
            new_path = parent / new_name
            if not new_path.exists():
                return new_path
            counter += 1
    
    def list_files(self, subfolder: str = None, pattern: str = None) -> List[Dict]:
        """
        Listar archivos en el directorio
        
        Args:
            subfolder: Subcarpeta específica (opcional)
            pattern: Patrón de búsqueda (opcional)
            
        Returns:
            Lista de información de archivos
        """
        try:
            search_dir = self.base_path / subfolder if subfolder else self.base_path
            
            if not search_dir.exists():
                return []
            
            files = []
            for file_path in search_dir.rglob('*'):
                if file_path.is_file():
                    # Filtrar por patrón si se especifica
                    if pattern and pattern.lower() not in file_path.name.lower():
                        continue
                    
                    # Obtener información del archivo
                    stat = file_path.stat()
                    files.append({
                        'name': file_path.name,
                        'path': str(file_path),
                        'relative_path': str(file_path.relative_to(self.base_path)),
                        'size_bytes': stat.st_size,
                        'size_mb': stat.st_size / (1024 * 1024),
                        'extension': file_path.suffix.lower(),
                        'modified': stat.st_mtime,
                        'mime_type': mimetypes.guess_type(str(file_path))[0]
                    })
            
            # Ordenar por fecha de modificación (más recientes primero)
            files.sort(key=lambda x: x['modified'], reverse=True)
            
            return files
            
        except Exception as e:
            logger.error(f"Error listando archivos: {str(e)}")
            return []
    
    def delete_file(self, filepath: str) -> bool:
        """
        Eliminar archivo
        
        Args:
            filepath: Ruta del archivo a eliminar
            
        Returns:
            bool: True si se eliminó correctamente
        """
        try:
            path = Path(filepath)
            
            # Verificar que esté dentro del directorio permitido
            if not str(path.resolve()).startswith(str(self.base_path.resolve())):
                raise ValueError("Archivo fuera del directorio permitido")
            
            if path.exists() and path.is_file():
                path.unlink()
                logger.info(f"🗑️ Archivo eliminado: {path.name}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error eliminando archivo {filepath}: {str(e)}")
            return False
    
    def get_file_info(self, filepath: str) -> Optional[Dict]:
        """
        Obtener información detallada de un archivo
        
        Args:
            filepath: Ruta del archivo
            
        Returns:
            Dict con información del archivo o None si no existe
        """
        try:
            path = Path(filepath)
            
            if not path.exists():
                return None
            
            stat = path.stat()
            
            return {
                'name': path.name,
                'path': str(path),
                'size_bytes': stat.st_size,
                'size_mb': stat.st_size / (1024 * 1024),
                'extension': path.suffix.lower(),
                'mime_type': mimetypes.guess_type(str(path))[0],
                'created': stat.st_ctime,
                'modified': stat.st_mtime,
                'is_supported': path.suffix.lower() in self.allowed_extensions
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo info de {filepath}: {str(e)}")
            return None
    
    def create_backup(self, files: List[str], backup_name: str = None) -> str:
        """
        Crear backup comprimido de archivos
        
        Args:
            files: Lista de rutas de archivos
            backup_name: Nombre del backup (opcional)
            
        Returns:
            str: Ruta del archivo de backup
        """
        try:
            if not backup_name:
                backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            
            backup_path = self.base_path / "backups"
            backup_path.mkdir(exist_ok=True)
            
            zip_path = backup_path / backup_name
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in files:
                    path = Path(file_path)
                    if path.exists() and path.is_file():
                        # Agregar archivo con ruta relativa
                        arcname = path.relative_to(self.base_path)
                        zipf.write(path, arcname)
            
            logger.info(f"💾 Backup creado: {zip_path}")
            return str(zip_path)
            
        except Exception as e:
            logger.error(f"Error creando backup: {str(e)}")
            raise

class ArchiveExtractor:
    """Extractor de archivos comprimidos"""
    
    def __init__(self, temp_dir: str = None):
        self.temp_dir = Path(temp_dir) if temp_dir else Path(tempfile.gettempdir()) / "maily_extracts"
        self.temp_dir.mkdir(exist_ok=True)
        
        self.supported_formats = {'.zip', '.tar', '.tar.gz', '.tgz', '.tar.bz2'}
    
    def extract_archive(self, archive_path: str, extract_to: str = None) -> List[str]:
        """
        Extraer archivo comprimido
        
        Args:
            archive_path: Ruta del archivo comprimido
            extract_to: Directorio de extracción (opcional)
            
        Returns:
            Lista de archivos extraídos
        """
        try:
            archive = Path(archive_path)
            
            if not archive.exists():
                raise FileNotFoundError(f"Archivo no encontrado: {archive_path}")
            
            # Determinar formato
            if archive.suffix.lower() not in self.supported_formats:
                raise ValueError(f"Formato no soportado: {archive.suffix}")
            
            # Directorio de extracción
            if extract_to:
                extract_dir = Path(extract_to)
            else:
                extract_dir = self.temp_dir / f"extract_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            extract_dir.mkdir(exist_ok=True, parents=True)
            
            extracted_files = []
            
            # Extraer según formato
            if archive.suffix.lower() == '.zip':
                extracted_files = self._extract_zip(archive, extract_dir)
            elif archive.suffix.lower() in {'.tar', '.tar.gz', '.tgz', '.tar.bz2'}:
                extracted_files = self._extract_tar(archive, extract_dir)
            
            logger.info(f"📂 Extraídos {len(extracted_files)} archivos de {archive.name}")
            return extracted_files
            
        except Exception as e:
            logger.error(f"Error extrayendo archivo {archive_path}: {str(e)}")
            raise
    
    def _extract_zip(self, zip_path: Path, extract_to: Path) -> List[str]:
        """Extraer archivo ZIP"""
        extracted = []
        
        with zipfile.ZipFile(zip_path, 'r') as zipf:
            for member in zipf.infolist():
                if not member.is_dir():
                    # Sanitizar nombre del archivo
                    safe_path = self._sanitize_path(member.filename)
                    target_path = extract_to / safe_path
                    
                    # Crear directorios padre si no existen
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # Extraer archivo
                    with zipf.open(member) as source, open(target_path, 'wb') as target:
                        shutil.copyfileobj(source, target)
                    
                    extracted.append(str(target_path))
        
        return extracted
    
    def _extract_tar(self, tar_path: Path, extract_to: Path) -> List[str]:
        """Extraer archivo TAR"""
        extracted = []
        
        with tarfile.open(tar_path, 'r:*') as tarf:
            for member in tarf.getmembers():
                if member.isfile():
                    # Sanitizar nombre del archivo
                    safe_path = self._sanitize_path(member.name)
                    target_path = extract_to / safe_path
                    
                    # Crear directorios padre si no existen
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # Extraer archivo
                    with tarf.extractfile(member) as source, open(target_path, 'wb') as target:
                        if source:
                            shutil.copyfileobj(source, target)
                    
                    extracted.append(str(target_path))
        
        return extracted
    
    def _sanitize_path(self, path: str) -> Path:
        """Sanitizar ruta para prevenir directory traversal"""
        # Remover componentes peligrosos
        clean_path = os.path.normpath(path)
        clean_path = clean_path.lstrip('/')
        clean_path = clean_path.replace('..', '')
        
        return Path(clean_path)

class FileValidator:
    """Validador de archivos"""
    
    def __init__(self):
        self.max_file_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        self.allowed_extensions = set(f'.{ext}' for ext in settings.SUPPORTED_FORMATS)
    
    def validate_file(self, filepath: str) -> Dict[str, Union[bool, str, List[str]]]:
        """
        Validar archivo completo
        
        Args:
            filepath: Ruta del archivo a validar
            
        Returns:
            Dict con resultado de validación
        """
        path = Path(filepath)
        errors = []
        warnings = []
        
        # Verificar existencia
        if not path.exists():
            errors.append("El archivo no existe")
            return self._validation_result(False, errors, warnings)
        
        # Verificar tamaño
        file_size = path.stat().st_size
        if file_size > self.max_file_size:
            errors.append(f"Archivo demasiado grande: {file_size / 1024 / 1024:.1f}MB (máximo: {settings.MAX_FILE_SIZE_MB}MB)")
        
        if file_size == 0:
            errors.append("El archivo está vacío")
        
        # Verificar extensión
        if path.suffix.lower() not in self.allowed_extensions:
            errors.append(f"Tipo de archivo no soportado: {path.suffix}")
        
        # Verificar legibilidad
        try:
            with open(path, 'rb') as f:
                f.read(1)  # Intentar leer un byte
        except PermissionError:
            errors.append("No se puede leer el archivo (permisos insuficientes)")
        except Exception as e:
            errors.append(f"Error accediendo al archivo: {str(e)}")
        
        # Advertencias adicionales
        if file_size > (settings.MAX_FILE_SIZE_MB * 0.8 * 1024 * 1024):
            warnings.append("El archivo es muy grande, podría tardar en procesarse")
        
        is_valid = len(errors) == 0
        
        return self._validation_result(is_valid, errors, warnings, {
            'file_size': file_size,
            'extension': path.suffix.lower(),
            'mime_type': mimetypes.guess_type(str(path))[0]
        })
    
    def _validation_result(self, is_valid: bool, errors: List[str], warnings: List[str], metadata: Dict = None) -> Dict:
        """Crear resultado de validación"""
        return {
            'is_valid': is_valid,
            'errors': errors,
            'warnings': warnings,
            'metadata': metadata or {}
        }
    
    def validate_multiple(self, filepaths: List[str]) -> Dict[str, Dict]:
        """Validar múltiples archivos"""
        results = {}
        
        for filepath in filepaths:
            results[filepath] = self.validate_file(filepath)
        
        return results

class TempFileManager:
    """Gestor de archivos temporales"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "maily_temp"
        self.temp_dir.mkdir(exist_ok=True)
        self.temp_files = set()
    
    def create_temp_file(self, content: Union[str, bytes], suffix: str = ".tmp") -> str:
        """
        Crear archivo temporal con contenido
        
        Args:
            content: Contenido del archivo
            suffix: Extensión del archivo
            
        Returns:
            str: Ruta del archivo temporal
        """
        temp_file = tempfile.NamedTemporaryFile(
            mode='wb' if isinstance(content, bytes) else 'w',
            suffix=suffix,
            dir=self.temp_dir,
            delete=False
        )
        
        with temp_file as f:
            f.write(content)
        
        self.temp_files.add(temp_file.name)
        return temp_file.name
    
    def cleanup(self):
        """Limpiar archivos temporales"""
        for temp_file in self.temp_files.copy():
            try:
                Path(temp_file).unlink(missing_ok=True)
                self.temp_files.remove(temp_file)
            except Exception as e:
                logger.warning(f"No se pudo eliminar archivo temporal {temp_file}: {str(e)}")
    
    def __del__(self):
        """Limpiar al destruir el objeto"""
        self.cleanup()
