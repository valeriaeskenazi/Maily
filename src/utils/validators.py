"""
Validadores para Maily
Funciones de validación para datos, archivos y configuraciones
"""
import re
import os
from typing import Any, Dict, List, Optional, Union, Tuple
from pathlib import Path
import mimetypes
from datetime import datetime

# Utilities
from loguru import logger
from config.settings import settings

class InputValidator:
    """Validador de entradas de usuario"""
    
    @staticmethod
    def validate_query(query: str) -> Tuple[bool, str]:
        """
        Validar consulta de usuario
        
        Args:
            query: Consulta del usuario
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not query or not query.strip():
            return False, "La consulta no puede estar vacía"
        
        if len(query.strip()) < 3:
            return False, "La consulta debe tener al menos 3 caracteres"
        
        if len(query) > 2000:
            return False, "La consulta es demasiado larga (máximo 2000 caracteres)"
        
        # Verificar caracteres potencialmente problemáticos
        dangerous_patterns = [
            r'<script.*?</script>',  # Scripts
            r'javascript:',          # JavaScript URLs
            r'on\w+\s*=',           # Event handlers
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return False, "La consulta contiene contenido no permitido"
        
        return True, ""
    
    @staticmethod
    def validate_document_title(title: str) -> Tuple[bool, str]:
        """
        Validar título de documento
        
        Args:
            title: Título del documento
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not title or not title.strip():
            return False, "El título no puede estar vacío"
        
        if len(title.strip()) < 5:
            return False, "El título debe tener al menos 5 caracteres"
        
        if len(title) > 200:
            return False, "El título es demasiado largo (máximo 200 caracteres)"
        
        # Verificar caracteres no permitidos en nombres de archivo
        invalid_chars = r'[<>:"/\\|?*]'
        if re.search(invalid_chars, title):
            return False, "El título contiene caracteres no permitidos: < > : \" / \\ | ? *"
        
        return True, ""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """
        Validar dirección de email
        
        Args:
            email: Dirección de email
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not email or not email.strip():
            return False, "El email no puede estar vacío"
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(email_pattern, email):
            return False, "Formato de email inválido"
        
        if len(email) > 254:
            return False, "Email demasiado largo"
        
        return True, ""
    
    @staticmethod
    def sanitize_text(text: str, max_length: int = None) -> str:
        """
        Sanitizar texto de entrada
        
        Args:
            text: Texto a sanitizar
            max_length: Longitud máxima (opcional)
            
        Returns:
            str: Texto sanitizado
        """
        if not text:
            return ""
        
        # Limpiar espacios en blanco extra
        cleaned = re.sub(r'\s+', ' ', text.strip())
        
        # Remover caracteres de control peligrosos
        cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', cleaned)
        
        # Truncar si es necesario
        if max_length and len(cleaned) > max_length:
            cleaned = cleaned[:max_length].rstrip()
        
        return cleaned

class ConfigValidator:
    """Validador de configuraciones"""
    
    @staticmethod
    def validate_api_key(api_key: str, service: str = "OpenAI") -> Tuple[bool, str]:
        """
        Validar API key
        
        Args:
            api_key: Clave API
            service: Nombre del servicio
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not api_key or not api_key.strip():
            return False, f"API key de {service} no puede estar vacía"
        
        # Validaciones específicas por servicio
        if service.lower() == "openai":
            if not api_key.startswith('sk-'):
                return False, "API key de OpenAI debe comenzar con 'sk-'"
            
            if len(api_key) < 20:
                return False, "API key de OpenAI parece ser demasiado corta"
        
        elif service.lower() == "pinecone":
            if len(api_key) < 10:
                return False, "API key de Pinecone parece ser demasiado corta"
        
        return True, ""
    
    @staticmethod
    def validate_database_url(db_url: str) -> Tuple[bool, str]:
        """
        Validar URL de base de datos
        
        Args:
            db_url: URL de la base de datos
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not db_url or not db_url.strip():
            return False, "URL de base de datos no puede estar vacía"
        
        # Patrones válidos para URLs de BD
        valid_patterns = [
            r'^sqlite:///.*\.db$',                    # SQLite
            r'^postgresql://.*',                      # PostgreSQL
            r'^mysql://.*',                          # MySQL
            r'^mongodb://.*',                        # MongoDB
        ]
        
        if not any(re.match(pattern, db_url) for pattern in valid_patterns):
            return False, "Formato de URL de base de datos no reconocido"
        
        return True, ""
    
    @staticmethod
    def validate_settings() -> Dict[str, Any]:
        """
        Validar configuraciones completas de la aplicación
        
        Returns:
            Dict con resultados de validación
        """
        results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'checks': {}
        }
        
        # Validar OpenAI API Key
        openai_valid, openai_msg = ConfigValidator.validate_api_key(
            settings.OPENAI_API_KEY, "OpenAI"
        )
        results['checks']['openai_api'] = {'valid': openai_valid, 'message': openai_msg}
        if not openai_valid:
            results['errors'].append(f"OpenAI: {openai_msg}")
            results['is_valid'] = False
        
        # Validar Pinecone (opcional)
        if settings.PINECONE_API_KEY:
            pinecone_valid, pinecone_msg = ConfigValidator.validate_api_key(
                settings.PINECONE_API_KEY, "Pinecone"
            )
            results['checks']['pinecone_api'] = {'valid': pinecone_valid, 'message': pinecone_msg}
            if not pinecone_valid:
                results['warnings'].append(f"Pinecone: {pinecone_msg}")
        
        # Validar directorios
        directories_to_check = [
            ('DATA_DIR', settings.DATA_DIR),
            ('DOCUMENTS_DIR', settings.DOCUMENTS_DIR),
            ('TEMPLATES_DIR', settings.TEMPLATES_DIR),
            ('VECTOR_DB_DIR', settings.VECTOR_DB_DIR)
        ]
        
        for dir_name, dir_path in directories_to_check:
            dir_valid, dir_msg = PathValidator.validate_directory(str(dir_path))
            results['checks'][dir_name.lower()] = {'valid': dir_valid, 'message': dir_msg}
            if not dir_valid:
                results['errors'].append(f"{dir_name}: {dir_msg}")
                results['is_valid'] = False
        
        # Validar configuraciones numéricas
        numeric_checks = [
            ('MAX_FILE_SIZE_MB', settings.MAX_FILE_SIZE_MB, 1, 1000),
            ('CHUNK_SIZE', settings.CHUNK_SIZE, 100, 5000),
            ('CHUNK_OVERLAP', settings.CHUNK_OVERLAP, 0, settings.CHUNK_SIZE),
            ('MAX_RESULTS', settings.MAX_RESULTS, 1, 100)
        ]
        
        for param_name, value, min_val, max_val in numeric_checks:
            if not (min_val <= value <= max_val):
                results['errors'].append(f"{param_name} debe estar entre {min_val} y {max_val}")
                results['is_valid'] = False
            else:
                results['checks'][param_name.lower()] = {'valid': True, 'message': 'OK'}
        
        return results

class PathValidator:
    """Validador de rutas de archivos y directorios"""
    
    @staticmethod
    def validate_file_path(filepath: str) -> Tuple[bool, str]:
        """
        Validar ruta de archivo
        
        Args:
            filepath: Ruta del archivo
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not filepath:
            return False, "Ruta de archivo no puede estar vacía"
        
        try:
            path = Path(filepath)
            
            # Verificar que no sea un directorio
            if path.exists() and path.is_dir():
                return False, "La ruta especificada es un directorio, no un archivo"
            
            # Verificar ruta absoluta vs relativa
            if path.is_absolute():
                # Verificar que esté dentro de directorios permitidos
                allowed_roots = [settings.DATA_DIR, settings.DOCUMENTS_DIR]
                if not any(str(path).startswith(str(root)) for root in allowed_roots):
                    return False, "Archivo fuera de directorios permitidos"
            
            # Verificar caracteres válidos en el nombre
            if any(char in str(path) for char in '<>:"|?*'):
                return False, "Ruta contiene caracteres no válidos"
            
            return True, ""
            
        except Exception as e:
            return False, f"Error validando ruta: {str(e)}"
    
    @staticmethod
    def validate_directory(dirpath: str, create_if_missing: bool = True) -> Tuple[bool, str]:
        """
        Validar directorio
        
        Args:
            dirpath: Ruta del directorio
            create_if_missing: Crear directorio si no existe
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not dirpath:
            return False, "Ruta de directorio no puede estar vacía"
        
        try:
            path = Path(dirpath)
            
            if not path.exists():
                if create_if_missing:
                    try:
                        path.mkdir(parents=True, exist_ok=True)
                        return True, f"Directorio creado: {path}"
                    except Exception as e:
                        return False, f"No se pudo crear directorio: {str(e)}"
                else:
                    return False, "Directorio no existe"
            
            if not path.is_dir():
                return False, "La ruta especificada no es un directorio"
            
            # Verificar permisos
            if not os.access(path, os.R_OK):
                return False, "Sin permisos de lectura en el directorio"
            
            if not os.access(path, os.W_OK):
                return False, "Sin permisos de escritura en el directorio"
            
            return True, ""
            
        except Exception as e:
            return False, f"Error validando directorio: {str(e)}"

class ContentValidator:
    """Validador de contenido de documentos"""
    
    @staticmethod
    def validate_document_content(content: str, doc_type: str = None) -> Dict[str, Any]:
        """
        Validar contenido de documento generado
        
        Args:
            content: Contenido del documento
            doc_type: Tipo de documento (opcional)
            
        Returns:
            Dict con resultados de validación
        """
        results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'stats': {},
            'suggestions': []
        }
        
        if not content or not content.strip():
            results['errors'].append("El contenido del documento está vacío")
            results['is_valid'] = False
            return results
        
        # Estadísticas básicas
        lines = content.split('\n')
        words = content.split()
        paragraphs = [p for p in content.split('\n\n') if p.strip()]
        
        results['stats'] = {
            'word_count': len(words),
            'line_count': len(lines),
            'paragraph_count': len(paragraphs),
            'char_count': len(content)
        }
        
        # Validaciones básicas
        if len(words) < 50:
            results['warnings'].append("El documento es muy corto (menos de 50 palabras)")
        
        if len(words) > 10000:
            results['warnings'].append("El documento es muy largo (más de 10,000 palabras)")
        
        # Verificar estructura según tipo de documento
        if doc_type:
            structure_validation = ContentValidator._validate_document_structure(content, doc_type)
            results['errors'].extend(structure_validation['errors'])
            results['warnings'].extend(structure_validation['warnings'])
            results['suggestions'].extend(structure_validation['suggestions'])
            
            if structure_validation['errors']:
                results['is_valid'] = False
        
        # Verificar calidad del contenido
        quality_check = ContentValidator._check_content_quality(content)
        results['warnings'].extend(quality_check['warnings'])
        results['suggestions'].extend(quality_check['suggestions'])
        
        return results
    
    @staticmethod
    def _validate_document_structure(content: str, doc_type: str) -> Dict[str, List[str]]:
        """Validar estructura específica por tipo de documento"""
        validation = {'errors': [], 'warnings': [], 'suggestions': []}
        
        content_upper = content.upper()
        
        if doc_type == 'politica':
            required_sections = ['PROPÓSITO', 'ALCANCE', 'POLÍTICA', 'RESPONSABILIDADES']
            for section in required_sections:
                if section not in content_upper:
                    validation['errors'].append(f"Sección requerida faltante: {section}")
        
        elif doc_type == 'procedimiento':
            required_sections = ['OBJETIVO', 'ALCANCE', 'PROCEDIMIENTO', 'REGISTROS']
            for section in required_sections:
                if section not in content_upper:
                    validation['errors'].append(f"Sección requerida faltante: {section}")
            
            # Verificar que haya pasos numerados
            if not re.search(r'\d+\.\s+', content):
                validation['warnings'].append("No se detectaron pasos numerados en el procedimiento")
        
        elif doc_type == 'reporte_auditoria':
            required_sections = ['RESUMEN', 'OBJETIVO', 'METODOLOGÍA', 'HALLAZGOS']
            for section in required_sections:
                if section not in content_upper:
                    validation['errors'].append(f"Sección requerida faltante: {section}")
        
        # Verificar control de versiones
        if 'CONTROL DE VERSION' not in content_upper and 'VERSIÓN' not in content_upper:
            validation['suggestions'].append("Considerar agregar sección de control de versiones")
        
        return validation
    
    @staticmethod
    def _check_content_quality(content: str) -> Dict[str, List[str]]:
        """Verificar calidad general del contenido"""
        quality = {'warnings': [], 'suggestions': []}
        
        # Verificar párrafos muy largos
        paragraphs = [p for p in content.split('\n\n') if p.strip()]
        long_paragraphs = [p for p in paragraphs if len(p.split()) > 100]
        
        if long_paragraphs:
            quality['suggestions'].append(f"Considerar dividir {len(long_paragraphs)} párrafos largos")
        
        # Verificar uso de mayúsculas excesivo
        uppercase_ratio = sum(1 for c in content if c.isupper()) / len(content)
        if uppercase_ratio > 0.1:
            quality['warnings'].append("Uso excesivo de mayúsculas detectado")
        
        # Verificar repetición de palabras
        words = content.lower().split()
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Solo palabras de más de 3 caracteres
                word_freq[word] = word_freq.get(word, 0) + 1
        
        repeated_words = [(word, count) for word, count in word_freq.items() if count > 20]
        if repeated_words:
            quality['suggestions'].append(f"Palabras muy repetidas: {', '.join([f'{w}({c})' for w, c in repeated_words[:3]])}")
        
        return quality

class SecurityValidator:
    """Validador de seguridad"""
    
    @staticmethod
    def validate_file_safety(filepath: str) -> Tuple[bool, str]:
        """
        Validar seguridad del archivo
        
        Args:
            filepath: Ruta del archivo
            
        Returns:
            Tuple[bool, str]: (es_seguro, mensaje_error)
        """
        try:
            path = Path(filepath)
            
            # Verificar extensión
            dangerous_extensions = {'.exe', '.bat', '.cmd', '.com', '.scr', '.pif', '.vbs', '.js'}
            if path.suffix.lower() in dangerous_extensions:
                return False, f"Tipo de archivo peligroso: {path.suffix}"
            
            # Verificar tamaño
            if path.exists():
                size = path.stat().st_size
                if size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
                    return False, f"Archivo demasiado grande para ser seguro: {size / 1024 / 1024:.1f}MB"
            
            # Verificar path traversal
            resolved_path = path.resolve()
            allowed_base = settings.DATA_DIR.resolve()
            
            try:
                resolved_path.relative_to(allowed_base)
            except ValueError:
                return False, "Archivo fuera del directorio permitido (posible path traversal)"
            
            return True, ""
            
        except Exception as e:
            return False, f"Error validando seguridad: {str(e)}"
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitizar nombre de archivo
        
        Args:
            filename: Nombre de archivo original
            
        Returns:
            str: Nombre de archivo sanitizado
        """
        # Remover caracteres peligrosos
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        
        # Limitar longitud
        if len(sanitized) > 255:
            name, ext = os.path.splitext(sanitized)
            sanitized = name[:255 - len(ext)] + ext
        
        # Asegurar que no esté vacío
        if not sanitized.strip():
            sanitized = f"file_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return sanitized.strip()
    
    @staticmethod
    def validate_user_input(user_input: str, input_type: str = "general") -> Dict[str, Any]:
        """
        Validar entrada del usuario por seguridad
        
        Args:
            user_input: Entrada del usuario
            input_type: Tipo de entrada ("query", "filename", "email", etc.)
            
        Returns:
            Dict con resultados de validación
        """
        results = {
            'is_safe': True,
            'sanitized_input': user_input,
            'warnings': [],
            'blocked_patterns': []
        }
        
        if not user_input:
            return results
        
        # Patrones potencialmente peligrosos
        dangerous_patterns = {
            'sql_injection': [r'(union|select|insert|delete|drop|update)\s+', r';\s*(drop|delete)'],
            'xss': [r'<script[^>]*>', r'javascript:', r'on\w+\s*='],
            'path_traversal': [r'\.\./', r'\.\.\\', r'%2e%2e'],
            'command_injection': [r'[;&|`$]', r'exec\(', r'system\(']
        }
        
        for category, patterns in dangerous_patterns.items():
            for pattern in patterns:
                if re.search(pattern, user_input, re.IGNORECASE):
                    results['blocked_patterns'].append(category)
                    results['warnings'].append(f"Patrón peligroso detectado: {category}")
        
        # Si se detectaron patrones peligrosos
        if results['blocked_patterns']:
            results['is_safe'] = False
            # Sanitizar entrada removiendo patrones peligrosos
            sanitized = user_input
            for category, patterns in dangerous_patterns.items():
                for pattern in patterns:
                    sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
            results['sanitized_input'] = sanitized.strip()
        
        return results
