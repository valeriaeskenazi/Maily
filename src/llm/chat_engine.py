"""
Motor de chat para Maily
Maneja las conversaciones y coordina las respuestas RAG
"""
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import json

# LangChain
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from langchain.memory import ConversationBufferWindowMemory

# Local imports
from src.rag.retriever import DocumentRetriever, RetrievalResult
from config.prompts import HELP_PROMPT
from config.settings import settings

# Utilities
from loguru import logger

@dataclass
class ChatMessage:
    """Mensaje de chat"""
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict = field(default_factory=dict)

@dataclass
class ChatSession:
    """Sesión de chat"""
    session_id: str
    messages: List[ChatMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

class MailyChatEngine:
    """Motor principal de chat para Maily"""
    
    def __init__(self, use_pinecone: bool = False, session_id: str = "default"):
        # Configurar retriever RAG
        self.retriever = DocumentRetriever(use_pinecone=use_pinecone)
        
        # Configurar LLM para chat
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model_name=settings.OPENAI_MODEL,
            temperature=0.3,  # Más creatividad para conversaciones
            max_tokens=1000
        )
        
        # Configurar memoria de conversación
        self.memory = ConversationBufferWindowMemory(
            k=10,  # Recordar últimos 10 intercambios
            return_messages=True
        )
        
        # Sesión actual
        self.current_session = ChatSession(session_id=session_id)
        
        # Comandos especiales
        self.special_commands = {
            '/help': self._handle_help,
            '/stats': self._handle_stats,
            '/buscar': self._handle_search,
            '/clear': self._handle_clear,
            '/documentos': self._handle_list_docs
        }
        
        logger.info(f"💬 Chat Engine iniciado (sesión: {session_id})")
    
    def chat(self, user_message: str) -> Dict:
        """
        Procesar mensaje del usuario y generar respuesta
        
        Args:
            user_message: Mensaje del usuario
            
        Returns:
            Dict con respuesta y metadatos
        """
        try:
            # Registrar mensaje del usuario
            user_msg = ChatMessage(
                role="user",
                content=user_message,
                metadata={"session_id": self.current_session.session_id}
            )
            self.current_session.messages.append(user_msg)
            self.current_session.last_activity = datetime.now()
            
            # Verificar comandos especiales
            if user_message.startswith('/'):
                response_data = self._handle_special_command(user_message)
            else:
                # Determinar tipo de consulta y procesar
                response_data = self._process_user_query(user_message)
            
            # Registrar respuesta del asistente
            assistant_msg = ChatMessage(
                role="assistant",
                content=response_data['response'],
                metadata=response_data.get('metadata', {})
            )
            self.current_session.messages.append(assistant_msg)
            
            # Actualizar memoria para contexto
            self.memory.chat_memory.add_user_message(user_message)
            self.memory.chat_memory.add_ai_message(response_data['response'])
            
            return response_data
            
        except Exception as e:
            logger.error(f"Error en chat: {str(e)}")
            return {
                'response': f"Disculpa, ocurrió un error procesando tu mensaje: {str(e)}",
                'type': 'error',
                'sources': [],
                'metadata': {'error': str(e)}
            }
    
    def _process_user_query(self, user_message: str) -> Dict:
        """Procesar consulta del usuario usando RAG"""
        
        # Clasificar tipo de consulta
        query_type = self._classify_query(user_message)
        
        if query_type == 'rag_query':
            # Consulta RAG estándar
            result = self.retriever.query(
                question=user_message,
                include_sources=True
            )
            
            return {
                'response': result.answer,
                'type': 'rag_response',
                'sources': result.sources,
                'metadata': {
                    'confidence': result.confidence,
                    'processing_time': result.processing_time,
                    'query_type': query_type
                }
            }
            
        elif query_type == 'general_chat':
            # Chat general sin RAG
            return self._handle_general_chat(user_message)
            
        elif query_type == 'document_search':
            # Búsqueda específica de documentos
            return self._handle_document_search(user_message)
            
        else:
            # Fallback a RAG
            result = self.retriever.query(user_message)
            return {
                'response': result.answer,
                'type': 'rag_response',
                'sources': result.sources,
                'metadata': {'confidence': result.confidence}
            }
    
    def _classify_query(self, message: str) -> str:
        """
        Clasificar el tipo de consulta del usuario
        
        Returns:
            str: Tipo de consulta ('rag_query', 'general_chat', 'document_search')
        """
        message_lower = message.lower()
        
        # Palabras clave para búsqueda de documentos
        search_keywords = ['buscar', 'encontrar', 'dónde está', 'ubicar', 'localizar']
        if any(keyword in message_lower for keyword in search_keywords):
            return 'document_search'
        
        # Palabras clave para consultas regulatorias
        regulatory_keywords = [
            'procedimiento', 'política', 'normativa', 'regulación', 'compliance',
            'auditoría', 'certificación', 'requisito', 'versión', 'actualización'
        ]
        if any(keyword in message_lower for keyword in regulatory_keywords):
            return 'rag_query'
        
        # Saludos y chat general
        general_keywords = ['hola', 'hello', 'buenas', 'gracias', 'adiós', 'cómo estás']
        if any(keyword in message_lower for keyword in general_keywords):
            return 'general_chat'
        
        # Por defecto, asumir consulta RAG
        return 'rag_query'
    
    def _handle_general_chat(self, message: str) -> Dict:
        """Manejar chat general sin RAG"""
        
        # Crear contexto de conversación
        conversation_history = self.memory.chat_memory.messages
        
        system_prompt = """
        Eres Maily, una asistente especializada en asuntos regulatorios. 
        Responde de manera amigable y profesional. Si el usuario hace preguntas 
        fuera del ámbito regulatorio, redirige amablemente hacia cómo puedes ayudar 
        con documentos regulatorios, políticas o compliance.
        """
        
        try:
            messages = [SystemMessage(content=system_prompt)]
            messages.extend(conversation_history[-6:])  # Últimos 6 mensajes para contexto
            messages.append(HumanMessage(content=message))
            
            response = self.llm.invoke(messages)
            
            return {
                'response': response.content.strip(),
                'type': 'general_chat',
                'sources': [],
                'metadata': {'context_used': len(messages)}
            }
            
        except Exception as e:
            logger.error(f"Error en chat general: {str(e)}")
            return {
                'response': "¡Hola! Soy Maily, tu asistente regulatoria. ¿En qué puedo ayudarte con tus documentos y normativas?",
                'type': 'general_chat',
                'sources': []
            }
    
    def _handle_document_search(self, message: str) -> Dict:
        """Manejar búsquedas específicas de documentos"""
        
        # Extraer términos de búsqueda del mensaje
        search_terms = self._extract_search_terms(message)
        
        if not search_terms:
            return {
                'response': "No pude identificar términos específicos de búsqueda. ¿Podrías ser más específico sobre qué documento necesitas?",
                'type': 'search_help',
                'sources': []
            }
        
        # Realizar búsqueda
        search_query = ' '.join(search_terms)
        documents = self.retriever.search_documents(search_query, max_results=10)
        
        if not documents:
            return {
                'response': f"No encontré documentos relacionados con: {search_query}. ¿Los documentos han sido cargados en el sistema?",
                'type': 'no_results',
                'sources': []
            }
        
        # Preparar respuesta con lista de documentos
        response_parts = [f"Encontré {len(documents)} documentos relacionados con '{search_query}':\n"]
        
        for i, doc in enumerate(documents[:5], 1):  # Mostrar solo los primeros 5
            filename = doc['metadata'].get('source_file', 'Desconocido')
            similarity = doc['similarity']
            preview = doc['text'][:150] + '...' if len(doc['text']) > 150 else doc['text']
            
            response_parts.append(f"{i}. **{filename}** (relevancia: {similarity:.2f})")
            response_parts.append(f"   Contenido: {preview}\n")
        
        if len(documents) > 5:
            response_parts.append(f"...y {len(documents) - 5} documentos más.")
        
        return {
            'response': '\n'.join(response_parts),
            'type': 'document_search',
            'sources': documents[:5],
            'metadata': {'total_found': len(documents), 'search_terms': search_terms}
        }
    
    def _extract_search_terms(self, message: str) -> List[str]:
        """Extraer términos de búsqueda del mensaje"""
        # Palabras a ignorar
        stop_words = {
            'buscar', 'encontrar', 'dónde', 'está', 'ubicar', 'localizar', 'ver',
            'el', 'la', 'los', 'las', 'un', 'una', 'de', 'del', 'para', 'por',
            'en', 'con', 'sin', 'sobre', 'bajo', 'desde', 'hasta', 'durante'
        }
        
        words = message.lower().split()
        search_terms = [word for word in words if word not in stop_words and len(word) > 2]
        
        return search_terms
    
    def _handle_special_command(self, command: str) -> Dict:
        """Manejar comandos especiales"""
        cmd_parts = command.split(' ', 1)
        cmd = cmd_parts[0].lower()
        args = cmd_parts[1] if len(cmd_parts) > 1 else ""
        
        if cmd in self.special_commands:
            return self.special_commands[cmd](args)
        else:
            return {
                'response': f"Comando no reconocido: {cmd}. Usa /help para ver comandos disponibles.",
                'type': 'command_error',
                'sources': []
            }
    
    def _handle_help(self, args: str) -> Dict:
        """Mostrar ayuda"""
        help_text = HELP_PROMPT + """
        
**Comandos especiales:**
• `/help` - Mostrar esta ayuda
• `/stats` - Estadísticas de documentos
• `/buscar [términos]` - Buscar documentos específicos
• `/documentos` - Listar documentos cargados
• `/clear` - Limpiar historial de conversación
        """
        
        return {
            'response': help_text,
            'type': 'help',
            'sources': []
        }
    
    def _handle_stats(self, args: str) -> Dict:
        """Mostrar estadísticas del sistema"""
        stats = self.retriever.get_document_stats()
        
        stats_text = f"""📊 **Estadísticas de Maily**
        
• **Documentos cargados:** {stats.get('total_documents', 0)}
• **Base de datos:** {stats.get('backend', 'N/A')}
• **Modelo de embeddings:** {stats.get('embedding_model', 'N/A')}
• **Sesión actual:** {self.current_session.session_id}
• **Mensajes en sesión:** {len(self.current_session.messages)}
• **Última actividad:** {self.current_session.last_activity.strftime('%H:%M:%S')}
        """
        
        return {
            'response': stats_text,
            'type': 'stats',
            'sources': [],
            'metadata': stats
        }
    
    def _handle_search(self, args: str) -> Dict:
        """Manejar comando de búsqueda"""
        if not args.strip():
            return {
                'response': "Por favor especifica términos de búsqueda. Ejemplo: `/buscar política calidad`",
                'type': 'search_help',
                'sources': []
            }
        
        return self._handle_document_search(args)
    
    def _handle_clear(self, args: str) -> Dict:
        """Limpiar historial de conversación"""
        self.memory.clear()
        self.current_session.messages = []
        
        return {
            'response': "✅ Historial de conversación limpiado. ¡Empecemos de nuevo!",
            'type': 'system',
            'sources': []
        }
    
    def _handle_list_docs(self, args: str) -> Dict:
        """Listar documentos disponibles"""
        # Hacer una búsqueda amplia para obtener muestra de documentos
        documents = self.retriever.search_documents("", max_results=50)
        
        if not documents:
            return {
                'response': "No hay documentos cargados en el sistema. Puedes cargar documentos desde la interfaz principal.",
                'type': 'no_docs',
                'sources': []
            }
        
        # Agrupar por archivo
        files = {}
        for doc in documents:
            filename = doc['metadata'].get('source_file', 'Desconocido')
            if filename not in files:
                files[filename] = {
                    'chunks': 0,
                    'file_type': doc['metadata'].get('file_type', ''),
                    'upload_date': doc['metadata'].get('upload_date', '')
                }
            files[filename]['chunks'] += 1
        
        response_parts = [f"📁 **Documentos disponibles ({len(files)} archivos):**\n"]
        
        for filename, info in list(files.items())[:20]:  # Mostrar máximo 20 archivos
            response_parts.append(f"• {filename} ({info['file_type']}) - {info['chunks']} secciones")
        
        if len(files) > 20:
            response_parts.append(f"\n...y {len(files) - 20} archivos más.")
        
        return {
            'response': '\n'.join(response_parts),
            'type': 'document_list',
            'sources': [],
            'metadata': {'total_files': len(files)}
        }
    
    def get_conversation_history(self) -> List[Dict]:
        """Obtener historial de conversación"""
        return [
            {
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'metadata': msg.metadata
            }
            for msg in self.current_session.messages
        ]
    
    def export_session(self) -> Dict:
        """Exportar sesión completa"""
        return {
            'session_id': self.current_session.session_id,
            'created_at': self.current_session.created_at.isoformat(),
            'last_activity': self.current_session.last_activity.isoformat(),
            'messages': self.get_conversation_history(),
            'stats': self.retriever.get_document_stats()
        }
    
    def get_suggested_questions(self) -> List[str]:
        """Obtener preguntas sugeridas basadas en documentos cargados"""
        return self.retriever.suggest_questions()
