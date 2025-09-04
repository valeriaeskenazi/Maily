"""
Retriever para Maily - Maneja las consultas RAG
"""
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import time

# LangChain
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage

# Local imports
from src.rag.vector_store import VectorStoreManager
from config.prompts import RAG_SYSTEM_PROMPT, RAG_QUERY_PROMPT
from config.settings import settings

# Utilities
from loguru import logger

@dataclass
class RetrievalResult:
    """Resultado de una consulta RAG"""
    query: str
    answer: str
    sources: List[Dict]
    confidence: float
    processing_time: float

class DocumentRetriever:
    """Motor de recuperación y generación para consultas RAG"""
    
    def __init__(self, use_pinecone: bool = False):
        # Configurar vector store
        self.vector_store = VectorStoreManager(use_pinecone=use_pinecone)
        
        # Configurar LLM
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name=settings.OPENAI_MODEL,
            temperature=0.1,  # Baja temperatura para respuestas más determinísticas
            max_tokens=1000
        )
        
        logger.info(f"🤖 Retriever configurado con {self.vector_store.get_backend_info()}")
    
    def query(self, 
              question: str, 
              max_results: int = None, 
              threshold: float = None,
              include_sources: bool = True) -> RetrievalResult:
        """
        Realizar consulta RAG completa
        
        Args:
            question: Pregunta del usuario
            max_results: Número máximo de documentos a recuperar
            threshold: Umbral mínimo de similitud
            include_sources: Si incluir las fuentes en la respuesta
            
        Returns:
            RetrievalResult con respuesta y metadatos
        """
        start_time = time.time()
        
        try:
            # Usar valores por defecto si no se proporcionan
            max_results = max_results or settings.MAX_RESULTS
            threshold = threshold or settings.SIMILARITY_THRESHOLD
            
            logger.info(f"🔍 Consulta RAG: '{question[:100]}...'")
            
            # 1. Recuperar documentos relevantes
            relevant_docs = self.vector_store.search(
                query=question,
                k=max_results,
                threshold=threshold
            )
            
            if not relevant_docs:
                return RetrievalResult(
                    query=question,
                    answer="Lo siento, no encontré información relevante en los documentos cargados para responder tu consulta. ¿Podrías reformular la pregunta o verificar si los documentos necesarios han sido cargados?",
                    sources=[],
                    confidence=0.0,
                    processing_time=time.time() - start_time
                )
            
            # 2. Preparar contexto para el LLM
            context = self._prepare_context(relevant_docs)
            
            # 3. Generar respuesta
            answer = self._generate_answer(question, context)
            
            # 4. Calcular confianza basada en similitud promedio
            confidence = sum(doc['similarity'] for doc in relevant_docs) / len(relevant_docs)
            
            # 5. Preparar fuentes para respuesta
            sources = self._prepare_sources(relevant_docs) if include_sources else []
            
            processing_time = time.time() - start_time
            
            logger.info(f"✅ Consulta completada en {processing_time:.2f}s (confianza: {confidence:.2f})")
            
            return RetrievalResult(
                query=question,
                answer=answer,
                sources=sources,
                confidence=confidence,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error en consulta RAG: {str(e)}")
            return RetrievalResult(
                query=question,
                answer=f"Ocurrió un error procesando tu consulta: {str(e)}",
                sources=[],
                confidence=0.0,
                processing_time=time.time() - start_time
            )
    
    def _prepare_context(self, relevant_docs: List[Dict]) -> str:
        """Preparar contexto combinado de documentos relevantes"""
        context_parts = []
        
        for i, doc in enumerate(relevant_docs):
            # Agregar información del documento
            source_info = f"[Documento {i+1}: {doc['metadata'].get('source_file', 'Desconocido')}]"
            content = doc['text']
            similarity = doc['similarity']
            
            context_parts.append(f"{source_info} (Relevancia: {similarity:.2f})\n{content}\n")
        
        return "\n---\n".join(context_parts)
    
    def _generate_answer(self, question: str, context: str) -> str:
        """Generar respuesta usando el LLM"""
        try:
            # Crear prompt
            messages = [
                SystemMessage(content=RAG_SYSTEM_PROMPT),
                HumanMessage(content=f"Contexto: {context}\n\nPregunta: {question}")
            ]
            
            # Generar respuesta
            response = self.llm.invoke(messages)
            return response.content.strip()
            
        except Exception as e:
            logger.error(f"Error generando respuesta: {str(e)}")
            return f"Error generando respuesta: {str(e)}"
    
    def _prepare_sources(self, relevant_docs: List[Dict]) -> List[Dict]:
        """Preparar lista de fuentes para mostrar al usuario"""
        sources = []
        
        for doc in relevant_docs:
            metadata = doc['metadata']
            sources.append({
                'filename': metadata.get('source_file', 'Desconocido'),
                'chunk': metadata.get('chunk_number', 'N/A'),
                'similarity': round(doc['similarity'], 3),
                'file_type': metadata.get('file_type', ''),
                'upload_date': metadata.get('upload_date', ''),
                'preview': doc['text'][:200] + '...' if len(doc['text']) > 200 else doc['text']
            })
        
        return sources
    
    def search_documents(self, query: str, max_results: int = 20) -> List[Dict]:
        """
        Buscar documentos sin generar respuesta (solo recuperación)
        
        Args:
            query: Consulta de búsqueda
            max_results: Número máximo de resultados
            
        Returns:
            Lista de documentos encontrados
        """
        try:
            results = self.vector_store.search(
                query=query,
                k=max_results,
                threshold=0.5  # Umbral más bajo para búsqueda exploratoria
            )
            
            logger.info(f"🔍 Búsqueda de documentos: {len(results)} resultados para '{query[:50]}...'")
            return results
            
        except Exception as e:
            logger.error(f"Error en búsqueda de documentos: {str(e)}")
            return []
    
    def get_document_stats(self) -> Dict:
        """Obtener estadísticas de documentos cargados"""
        return self.vector_store.get_stats()
    
    def suggest_questions(self, context: str = None) -> List[str]:
        """
        Sugerir preguntas posibles basadas en los documentos cargados
        
        Args:
            context: Contexto específico (opcional)
            
        Returns:
            Lista de preguntas sugeridas
        """
        # Preguntas genéricas para documentos regulatorios
        suggestions = [
            "¿Cuáles son los procedimientos de auditoría más recientes?",
            "¿Qué normativas han sido actualizadas recientemente?",
            "¿Dónde puedo encontrar la política de compliance?",
            "¿Cuáles son los requisitos regulatorios para nuevos productos?",
            "¿Qué documentos necesito para una auditoría externa?",
            "¿Cuál es el proceso de revisión de políticas?",
            "¿Qué certificaciones están próximas a vencer?",
            "¿Cuáles son las responsabilidades del equipo regulatorio?"
        ]
        
        return suggestions

class AdvancedRetriever(DocumentRetriever):
    """Retriever avanzado con funcionalidades adicionales"""
    
    def __init__(self, use_pinecone: bool = False):
        super().__init__(use_pinecone)
        
        # Configurar LLM con mayor capacidad para análisis complejos
        self.analysis_llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name="gpt-4-turbo-preview",  # Modelo más potente para análisis
            temperature=0.2,
            max_tokens=2000
        )
    
    def multi_query_search(self, queries: List[str], combine_results: bool = True) -> Dict:
        """
        Realizar múltiples consultas y combinar resultados
        
        Args:
            queries: Lista de consultas
            combine_results: Si combinar en una sola respuesta
            
        Returns:
            Dict con resultados individuales o combinados
        """
        results = {}
        all_sources = []
        
        for query in queries:
            result = self.query(query, include_sources=True)
            results[query] = result
            all_sources.extend(result.sources)
        
        if combine_results and len(queries) > 1:
            # Combinar respuestas en un análisis integral
            combined_context = "\n\n".join([
                f"Pregunta: {query}\nRespuesta: {result.answer}" 
                for query, result in results.items()
            ])
            
            synthesis_prompt = f"""
            Basándote en las siguientes consultas y respuestas relacionadas, proporciona una síntesis integral:
            
            {combined_context}
            
            Síntesis integral:
            """
            
            try:
                synthesis = self.analysis_llm.invoke([HumanMessage(content=synthesis_prompt)])
                results['synthesis'] = synthesis.content.strip()
            except Exception as e:
                logger.error(f"Error en síntesis: {str(e)}")
                results['synthesis'] = "Error generando síntesis"
        
        results['combined_sources'] = self._deduplicate_sources(all_sources)
        
        return results
    
    def analyze_document_gaps(self, required_docs: List[str]) -> Dict:
        """
        Analizar qué documentos faltan en la base de conocimientos
        
        Args:
            required_docs: Lista de documentos requeridos
            
        Returns:
            Análisis de gaps de documentación
        """
        stats = self.get_document_stats()
        available_docs = []
        
        # Obtener lista de documentos disponibles
        sample_search = self.search_documents("", max_results=100)
        for doc in sample_search:
            filename = doc['metadata'].get('source_file', '')
            if filename and filename not in available_docs:
                available_docs.append(filename)
        
        # Analizar gaps
        missing_docs = []
        available_required = []
        
        for required in required_docs:
            found = any(required.lower() in available.lower() for available in available_docs)
            if found:
                available_required.append(required)
            else:
                missing_docs.append(required)
        
        return {
            'required_documents': required_docs,
            'available_documents': available_docs,
            'missing_documents': missing_docs,
            'available_required': available_required,
            'coverage_percentage': len(available_required) / len(required_docs) * 100 if required_docs else 100,
            'total_docs_in_system': len(available_docs)
        }
    
    def _deduplicate_sources(self, sources: List[Dict]) -> List[Dict]:
        """Eliminar fuentes duplicadas"""
        seen = set()
        deduplicated = []
        
        for source in sources:
            key = (source['filename'], source['chunk'])
            if key not in seen:
                seen.add(key)
                deduplicated.append(source)
        
        return deduplicated
    
    def regulatory_compliance_check(self, content: str, regulation_type: str) -> Dict:
        """
        Verificar cumplimiento regulatorio de contenido
        
        Args:
            content: Contenido a verificar
            regulation_type: Tipo de regulación (ej: "ISO 9001", "SOX", etc.)
            
        Returns:
            Análisis de cumplimiento
        """
        # Buscar documentos relevantes sobre la regulación
        regulation_docs = self.search_documents(f"{regulation_type} requisitos compliance", max_results=5)
        
        if not regulation_docs:
            return {
                'compliance_status': 'UNKNOWN',
                'message': f'No se encontraron documentos sobre {regulation_type} en la base de conocimientos',
                'recommendations': ['Cargar documentos sobre ' + regulation_type]
            }
        
        # Preparar contexto regulatorio
        regulatory_context = "\n".join([doc['text'] for doc in regulation_docs[:3]])
        
        # Prompt para análisis de cumplimiento
        compliance_prompt = f"""
        Como experto en cumplimiento regulatorio, analiza si el siguiente contenido cumple con los requisitos de {regulation_type}.
        
        Requisitos regulatorios de referencia:
        {regulatory_context}
        
        Contenido a verificar:
        {content[:1500]}
        
        Proporciona:
        1. Estado: CUMPLE / NO CUMPLE / CUMPLE PARCIALMENTE
        2. Puntos que cumplen
        3. Puntos que no cumplen o faltan
        4. Recomendaciones específicas
        5. Riesgo asociado (ALTO/MEDIO/BAJO)
        """
        
        try:
            response = self.analysis_llm.invoke([HumanMessage(content=compliance_prompt)])
            
            return {
                'regulation_type': regulation_type,
                'analysis': response.content.strip(),
                'sources_used': len(regulation_docs),
                'regulatory_docs_found': [doc['metadata']['source_file'] for doc in regulation_docs]
            }
            
        except Exception as e:
            logger.error(f"Error en análisis de cumplimiento: {str(e)}")
            return {
                'compliance_status': 'ERROR',
                'message': f'Error realizando análisis: {str(e)}'
            }
