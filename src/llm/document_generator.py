"""
Generador de documentos para Maily
Crea documentos regulatorios usando IA y plantillas
"""
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import json

# LangChain
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain.prompts import ChatPromptTemplate

# Document generation
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.shared import OxmlElement, qn

# Local imports
from src.rag.retriever import DocumentRetriever
from config.prompts import (
    DOCUMENT_GENERATION_SYSTEM_PROMPT, 
    POLICY_TEMPLATE_PROMPT, 
    PROCEDURE_TEMPLATE_PROMPT,
    AUDIT_REPORT_TEMPLATE,
    DOCUMENT_TYPES
)
from config.settings import settings

# Utilities
from loguru import logger

@dataclass
class DocumentSpec:
    """Especificación de documento a generar"""
    doc_type: str
    title: str
    purpose: str
    scope: str
    details: Dict = field(default_factory=dict)
    references: List[str] = field(default_factory=list)
    responsible_parties: List[str] = field(default_factory=list)
    
@dataclass
class GeneratedDocument:
    """Documento generado"""
    content: str
    title: str
    doc_type: str
    metadata: Dict
    file_path: Optional[str] = None

class DocumentGenerator:
    """Generador de documentos regulatorios"""
    
    def __init__(self, use_pinecone: bool = False):
        # Configurar LLM para generación
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name="gpt-4-turbo-preview",  # Modelo más potente para generación
            temperature=0.2,  # Baja temperatura para consistencia
            max_tokens=3000
        )
        
        # Configurar retriever para buscar referencias
        self.retriever = DocumentRetriever(use_pinecone=use_pinecone)
        
        # Plantillas disponibles
        self.available_types = DOCUMENT_TYPES
        
        logger.info("📝 Generador de documentos iniciado")
    
    def generate_document(self, spec: DocumentSpec, use_references: bool = True) -> GeneratedDocument:
        """
        Generar documento basado en especificación
        
        Args:
            spec: Especificación del documento
            use_references: Si usar documentos existentes como referencia
            
        Returns:
            GeneratedDocument con el contenido generado
        """
        try:
            logger.info(f"📄 Generando documento: {spec.title} ({spec.doc_type})")
            
            # 1. Buscar documentos de referencia si se requiere
            context = ""
            if use_references:
                context = self._gather_reference_context(spec)
            
            # 2. Seleccionar plantilla apropiada
            template_prompt = self._select_template(spec.doc_type)
            
            # 3. Preparar prompt específico
            generation_prompt = self._build_generation_prompt(spec, template_prompt, context)
            
            # 4. Generar contenido
            content = self._generate_content(generation_prompt)
            
            # 5. Post-procesar y mejorar
            improved_content = self._improve_content(content, spec)
            
            # 6. Crear documento final
            document = GeneratedDocument(
                content=improved_content,
                title=spec.title,
                doc_type=spec.doc_type,
                metadata={
                    'generated_at': datetime.now().isoformat(),
                    'purpose': spec.purpose,
                    'scope': spec.scope,
                    'references_used': len(spec.references),
                    'word_count': len(improved_content.split())
                }
            )
            
            logger.info(f"✅ Documento generado: {len(improved_content.split())} palabras")
            
            return document
            
        except Exception as e:
            logger.error(f"Error generando documento: {str(e)}")
            raise
    
    def _gather_reference_context(self, spec: DocumentSpec) -> str:
        """Recopilar contexto de documentos de referencia"""
        context_parts = []
        
        # Buscar documentos relacionados al tipo y tema
        search_terms = [
            spec.doc_type,
            spec.title,
            spec.purpose,
            *spec.references
        ]
        
        for term in search_terms:
            if not term:
                continue
                
            docs = self.retriever.search_documents(term, max_results=3)
            for doc in docs:
                if doc['similarity'] > 0.7:  # Solo alta similitud
                    context_parts.append(f"[Referencia: {doc['metadata'].get('source_file')}]")
                    context_parts.append(doc['text'][:500])  # Limitar tamaño
        
        return "\n---\n".join(context_parts[:5])  # Máximo 5 referencias
    
    def _select_template(self, doc_type: str) -> str:
        """Seleccionar plantilla apropiada según tipo de documento"""
        if doc_type in self.available_types:
            return self.available_types[doc_type]['template']
        else:
            # Plantilla genérica
            return DOCUMENT_GENERATION_SYSTEM_PROMPT
    
    def _build_generation_prompt(self, spec: DocumentSpec, template: str, context: str) -> str:
        """Construir prompt completo para generación"""
        prompt_parts = [
            template.format(
                doc_type=spec.doc_type,
                context=context,
                details=json.dumps(spec.details, ensure_ascii=False, indent=2)
            ),
            "",
            f"TÍTULO: {spec.title}",
            f"PROPÓSITO: {spec.purpose}",
            f"ALCANCE: {spec.scope}",
        ]
        
        if spec.responsible_parties:
            prompt_parts.append(f"RESPONSABLES: {', '.join(spec.responsible_parties)}")
        
        if spec.references:
            prompt_parts.append(f"REFERENCIAS: {', '.join(spec.references)}")
        
        prompt_parts.append("")
        prompt_parts.append("Genera el documento completo siguiendo la estructura especificada:")
        
        return "\n".join(prompt_parts)
    
    def _generate_content(self, prompt: str) -> str:
        """Generar contenido usando LLM"""
        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            return response.content.strip()
        except Exception as e:
            logger.error(f"Error en generación LLM: {str(e)}")
            raise
    
    def _improve_content(self, content: str, spec: DocumentSpec) -> str:
        """Mejorar y refinar el contenido generado"""
        improvement_prompt = f"""
        Revisa y mejora el siguiente documento regulatorio:
        
        DOCUMENTO:
        {content}
        
        MEJORAS REQUERIDAS:
        1. Verificar que la estructura sea consistente y profesional
        2. Asegurar que la terminología regulatoria sea precisa
        3. Confirmar que todos los elementos requeridos estén presentes
        4. Mejorar la claridad y concisión del texto
        5. Agregar números de sección si faltan
        
        DOCUMENTO MEJORADO:
        """
        
        try:
            response = self.llm.invoke([HumanMessage(content=improvement_prompt)])
            return response.content.strip()
        except Exception as e:
            logger.warning(f"Error mejorando contenido: {str(e)}")
            return content  # Devolver contenido original si falla la mejora
    
    def export_to_word(self, document: GeneratedDocument, output_path: str = None) -> str:
        """
        Exportar documento a formato Word (.docx)
        
        Args:
            document: Documento generado
            output_path: Ruta de salida (opcional)
            
        Returns:
            str: Ruta del archivo generado
        """
        try:
            # Crear documento Word
            doc = Document()
            
            # Configurar estilos
            self._configure_document_styles(doc)
            
            # Procesar contenido
            lines = document.content.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Detectar tipo de contenido y aplicar formato
                if self._is_header(line):
                    self._add_header(doc, line)
                elif self._is_list_item(line):
                    self._add_list_item(doc, line)
                elif self._is_table_marker(line):
                    continue  # Procesar tablas por separado
                else:
                    self._add_paragraph(doc, line)
            
            # Agregar metadatos del documento
            self._add_document_metadata(doc, document)
            
            # Generar ruta de salida
            if not output_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{document.doc_type}_{timestamp}.docx"
                output_path = str(settings.DATA_DIR / "documents" / filename)
            
            # Guardar documento
            doc.save(output_path)
            logger.info(f"💾 Documento exportado a: {output_path}")
            
            return output_path
            
        except Exception as e:
            logger.error(f"Error exportando a Word: {str(e)}")
            raise
    
    def _configure_document_styles(self, doc):
        """Configurar estilos del documento"""
        # Configurar estilos básicos
        styles = doc.styles
        
        # Estilo para encabezados
        if 'CustomHeader1' not in [s.name for s in styles]:
            header_style = styles.add_style('CustomHeader1', 1)
            header_font = header_style.font
            header_font.name = 'Arial'
            header_font.size = Pt(14)
            header_font.bold = True
    
    def _is_header(self, line: str) -> bool:
        """Detectar si una línea es un encabezado"""
        # Patrones de encabezado
        header_patterns = [
            line.isupper() and len(line) > 5,  # TEXTO EN MAYÚSCULAS
            line.startswith('#'),  # Markdown style
            line.endswith(':') and len(line.split()) <= 4,  # "TÍTULO:"
            any(line.startswith(f"{i}.") for i in range(1, 10))  # "1. TÍTULO"
        ]
        return any(header_patterns)
    
    def _is_list_item(self, line: str) -> bool:
        """Detectar si una línea es un elemento de lista"""
        return (line.startswith('•') or 
                line.startswith('-') or 
                line.startswith('*') or
                any(line.startswith(f"{i})") for i in range(1, 20)))
    
    def _is_table_marker(self, line: str) -> bool:
        """Detectar marcadores de tabla"""
        return '[TABLA]' in line or '[/TABLA]' in line
    
    def _add_header(self, doc, text: str):
        """Agregar encabezado al documento"""
        # Limpiar texto del encabezado
        clean_text = text.replace('#', '').strip()
        if clean_text.endswith(':'):
            clean_text = clean_text[:-1]
        
        heading = doc.add_heading(clean_text, level=1)
        heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    
    def _add_list_item(self, doc, text: str):
        """Agregar elemento de lista"""
        # Limpiar texto del elemento
        clean_text = text.lstrip('•-*').strip()
        # Remover numeración si existe
        if clean_text.startswith(tuple(f"{i})" for i in range(1, 20))):
            clean_text = clean_text[2:].strip()
        
        paragraph = doc.add_paragraph(clean_text, style='List Bullet')
    
    def _add_paragraph(self, doc, text: str):
        """Agregar párrafo normal"""
        doc.add_paragraph(text)
    
    def _add_document_metadata(self, doc, document: GeneratedDocument):
        """Agregar metadatos al final del documento"""
        # Agregar salto de página
        doc.add_page_break()
        
        # Sección de control de versiones
        doc.add_heading('CONTROL DE VERSIONES', level=1)
        
        table = doc.add_table(rows=1, cols=4)
        table.style = 'Table Grid'
        
        # Encabezados de tabla
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Versión'
        hdr_cells[1].text = 'Fecha'
        hdr_cells[2].text = 'Descripción'
        hdr_cells[3].text = 'Autor'
        
        # Agregar primera versión
        row_cells = table.add_row().cells
        row_cells[0].text = '1.0'
        row_cells[1].text = datetime.now().strftime('%Y-%m-%d')
        row_cells[2].text = 'Versión inicial generada por Maily'
        row_cells[3].text = 'Maily AI Assistant'

class InteractiveDocumentGenerator:
    """Generador interactivo de documentos con flujo conversacional"""
    
    def __init__(self, use_pinecone: bool = False):
        self.generator = DocumentGenerator(use_pinecone=use_pinecone)
        self.current_spec = None
        self.generation_steps = [
            'doc_type',
            'title', 
            'purpose',
            'scope',
            'details',
            'references',
            'responsible_parties',
            'confirm'
        ]
        self.current_step = 0
        
        logger.info("🤖 Generador interactivo iniciado")
    
    def start_generation(self) -> Dict:
        """Iniciar proceso de generación interactiva"""
        self.current_spec = DocumentSpec(
            doc_type="",
            title="",
            purpose="", 
            scope="",
            details={},
            references=[],
            responsible_parties=[]
        )
        self.current_step = 0
        
        return self._get_next_question()
    
    def process_user_input(self, user_input: str) -> Dict:
        """
        Procesar entrada del usuario en el flujo interactivo
        
        Args:
            user_input: Respuesta del usuario
            
        Returns:
            Dict con siguiente pregunta o resultado final
        """
        if not self.current_spec:
            return self.start_generation()
        
        # Procesar respuesta actual
        self._process_current_step(user_input)
        
        # Avanzar al siguiente paso
        self.current_step += 1
        
        # Verificar si hemos terminado
        if self.current_step >= len(self.generation_steps):
            return self._generate_final_document()
        
        return self._get_next_question()
    
    def _get_next_question(self) -> Dict:
        """Obtener siguiente pregunta del flujo"""
        step_name = self.generation_steps[self.current_step]
        
        questions = {
            'doc_type': {
                'question': "¿Qué tipo de documento deseas generar?\n\nOpciones disponibles:\n• politica - Política corporativa\n• procedimiento - Procedimiento operativo\n• reporte_auditoria - Reporte de auditoría\n• manual - Manual de procesos\n• otro - Otro tipo",
                'type': 'selection',
                'options': ['politica', 'procedimiento', 'reporte_auditoria', 'manual', 'otro']
            },
            'title': {
                'question': "¿Cuál será el título del documento?",
                'type': 'text'
            },
            'purpose': {
                'question': "¿Cuál es el propósito u objetivo de este documento?",
                'type': 'text'
            },
            'scope': {
                'question': "¿Cuál es el alcance del documento? (qué áreas, procesos o personas cubre)",
                'type': 'text'
            },
            'details': {
                'question': "¿Hay detalles específicos que deba incluir? (requisitos, normativas aplicables, casos especiales, etc.)",
                'type': 'text'
            },
            'references': {
                'question': "¿Hay documentos o normativas específicas que deba usar como referencia? (separados por comas o 'ninguno')",
                'type': 'list'
            },
            'responsible_parties': {
                'question': "¿Quiénes serán los responsables o involucrados en este documento? (separados por comas o 'por definir')",
                'type': 'list'
            },
            'confirm': {
                'question': f"Perfecto. Voy a generar un documento con estos parámetros:\n\n{self._format_spec_summary()}\n\n¿Es correcto? (si/no)",
                'type': 'confirmation'
            }
        }
        
        return {
            'question': questions[step_name]['question'],
            'step': self.current_step + 1,
            'total_steps': len(self.generation_steps),
            'step_name': step_name,
            'type': questions[step_name]['type']
        }
    
    def _process_current_step(self, user_input: str):
        """Procesar la respuesta del usuario para el paso actual"""
        step_name = self.generation_steps[self.current_step]
        cleaned_input = user_input.strip()
        
        if step_name == 'doc_type':
            self.current_spec.doc_type = cleaned_input.lower()
        elif step_name == 'title':
            self.current_spec.title = cleaned_input
        elif step_name == 'purpose':
            self.current_spec.purpose = cleaned_input
        elif step_name == 'scope':
            self.current_spec.scope = cleaned_input
        elif step_name == 'details':
            # Estructurar detalles como diccionario
            self.current_spec.details = {'requirements': cleaned_input}
        elif step_name == 'references':
            if cleaned_input.lower() not in ['ninguno', 'ninguna', '']:
                self.current_spec.references = [ref.strip() for ref in cleaned_input.split(',')]
        elif step_name == 'responsible_parties':
            if cleaned_input.lower() not in ['por definir', '']:
                self.current_spec.responsible_parties = [party.strip() for party in cleaned_input.split(',')]
    
    def _format_spec_summary(self) -> str:
        """Formatear resumen de especificación"""
        summary_parts = [
            f"• Tipo: {self.current_spec.doc_type}",
            f"• Título: {self.current_spec.title}",
            f"• Propósito: {self.current_spec.purpose}",
            f"• Alcance: {self.current_spec.scope}"
        ]
        
        if self.current_spec.references:
            summary_parts.append(f"• Referencias: {', '.join(self.current_spec.references)}")
        
        if self.current_spec.responsible_parties:
            summary_parts.append(f"• Responsables: {', '.join(self.current_spec.responsible_parties)}")
        
        return '\n'.join(summary_parts)
    
    def _generate_final_document(self) -> Dict:
        """Generar documento final"""
        try:
            document = self.generator.generate_document(self.current_spec)
            
            # Exportar a Word
            word_path = self.generator.export_to_word(document)
            document.file_path = word_path
            
            # Reset para próxima generación
            self.current_spec = None
            self.current_step = 0
            
            return {
                'type': 'document_generated',
                'document': document,
                'message': f"✅ ¡Documento generado exitosamente!\n\n📄 **{document.title}**\n📝 {document.metadata['word_count']} palabras\n💾 Guardado en: {word_path}",
                'file_path': word_path
            }
            
        except Exception as e:
            logger.error(f"Error en generación final: {str(e)}")
            return {
                'type': 'generation_error',
                'message': f"❌ Error generando documento: {str(e)}",
                'error': str(e)
            }
    
    def restart_generation(self) -> Dict:
        """Reiniciar proceso de generación"""
        self.current_spec = None
        self.current_step = 0
        return self.start_generation()
    
    def get_available_document_types(self) -> List[Dict]:
        """Obtener tipos de documentos disponibles con descripciones"""
        return [
            {
                'type': 'politica',
                'name': 'Política Corporativa',
                'description': 'Documento que establece directrices y principios organizacionales',
                'sections': ['Propósito', 'Alcance', 'Política', 'Responsabilidades']
            },
            {
                'type': 'procedimiento', 
                'name': 'Procedimiento Operativo',
                'description': 'Documento que describe paso a paso cómo realizar un proceso',
                'sections': ['Objetivo', 'Alcance', 'Procedimiento', 'Registros']
            },
            {
                'type': 'reporte_auditoria',
                'name': 'Reporte de Auditoría', 
                'description': 'Informe de resultados de una auditoría o revisión',
                'sections': ['Resumen', 'Objetivo', 'Hallazgos', 'Recomendaciones']
            }
        ]
