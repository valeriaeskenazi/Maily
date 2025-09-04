"""
Aplicación principal de Maily
Interfaz Streamlit para la asistente regulatoria
"""
import streamlit as st
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import tempfile
import time

# Configurar path para imports
sys.path.append(str(Path(__file__).parent))

# Imports locales
from config.settings import settings, validate_settings
from src.llm.chat_engine import MailyChatEngine
from src.llm.document_generator import InteractiveDocumentGenerator
from src.rag.document_processor import DocumentProcessor, DocumentChunker
from src.rag.vector_store import VectorStoreManager
from src.utils.file_handlers import FileManager
from src.utils.validators import InputValidator, SecurityValidator

# Configurar página
st.set_page_config(
    page_title="Maily - Asistente Regulatoria",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .chat-container {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
        background-color: #f8f9fa;
    }
    .source-box {
        border-left: 3px solid #1f77b4;
        padding-left: 1rem;
        margin: 0.5rem 0;
        background-color: #f0f8ff;
    }
    .warning-box {
        border-left: 3px solid #ff6b6b;
        padding: 1rem;
        background-color: #fff5f5;
        margin: 1rem 0;
    }
    .success-box {
        border-left: 3px solid #51cf66;
        padding: 1rem;
        background-color: #f3faf3;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar estado de sesión
def initialize_session_state():
    """Inicializar variables de sesión"""
    if 'chat_engine' not in st.session_state:
        st.session_state.chat_engine = None
    
    if 'document_generator' not in st.session_state:
        st.session_state.document_generator = None
    
    if 'file_manager' not in st.session_state:
        st.session_state.file_manager = FileManager()
    
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    
    if 'documents_loaded' not in st.session_state:
        st.session_state.documents_loaded = False
    
    if 'generation_state' not in st.session_state:
        st.session_state.generation_state = None

def check_configuration():
    """Verificar configuración de la aplicación"""
    try:
        validation = validate_settings()
        
        if not validation:
            st.error("❌ Error validando configuración")
            st.stop()
        
        return True
        
    except Exception as e:
        st.error(f"❌ Error de configuración: {str(e)}")
        with st.expander("📝 Instrucciones de configuración"):
            st.markdown("""
            **Para configurar Maily:**
            
            1. Copia el archivo `.env.example` como `.env`
            2. Agrega tu API key de OpenAI:
               ```
               OPENAI_API_KEY=sk-tu-api-key-aqui
               ```
            3. Reinicia la aplicación
            """)
        st.stop()

def sidebar_configuration():
    """Barra lateral con configuración"""
    st.sidebar.markdown("## ⚙️ Configuración")
    
    # Estado del sistema
    with st.sidebar.expander("📊 Estado del Sistema", expanded=False):
        if st.session_state.chat_engine:
            stats = st.session_state.chat_engine.retriever.get_document_stats()
            st.metric("Documentos cargados", stats.get('total_documents', 0))
            st.metric("Backend", stats.get('backend', 'N/A'))
        else:
            st.info("Motor de chat no inicializado")
    
    # Configuraciones de RAG
    st.sidebar.markdown("### 🔍 Configuración RAG")
    max_results = st.sidebar.slider(
        "Máx. resultados", 
        min_value=1, 
        max_value=20, 
        value=settings.MAX_RESULTS
    )
    
    similarity_threshold = st.sidebar.slider(
        "Umbral similitud", 
        min_value=0.1, 
        max_value=1.0, 
        value=settings.SIMILARITY_THRESHOLD,
        step=0.1
    )
    
    # Botón para limpiar conversación
    if st.sidebar.button("🗑️ Limpiar Chat"):
        st.session_state.conversation_history = []
        if st.session_state.chat_engine:
            st.session_state.chat_engine._handle_clear("")
        st.rerun()
    
    # Usar Pinecone
    use_pinecone = st.sidebar.checkbox(
        "🚀 Usar Pinecone (Producción)", 
        value=False,
        help="Requiere configuración de Pinecone API"
    )
    
    return max_results, similarity_threshold, use_pinecone

def initialize_engines(use_pinecone: bool = False):
    """Inicializar motores de chat y generación"""
    try:
        if not st.session_state.chat_engine:
            with st.spinner("🤖 Inicializando Maily..."):
                st.session_state.chat_engine = MailyChatEngine(
                    use_pinecone=use_pinecone,
                    session_id=f"streamlit_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                )
        
        if not st.session_state.document_generator:
            st.session_state.document_generator = InteractiveDocumentGenerator(
                use_pinecone=use_pinecone
            )
        
        return True
        
    except Exception as e:
        st.error(f"❌ Error inicializando motores: {str(e)}")
        return False

def document_upload_section():
    """Sección de carga de documentos"""
    st.markdown("### 📁 Cargar Documentos")
    
    uploaded_files = st.file_uploader(
        "Sube documentos regulatorios",
        type=['pdf', 'docx', 'txt', 'csv'],
        accept_multiple_files=True,
        help=f"Formatos soportados: {', '.join(settings.SUPPORTED_FORMATS)}"
    )
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if uploaded_files:
            st.info(f"📄 {len(uploaded_files)} archivo(s) seleccionado(s)")
    
    with col2:
        process_files = st.button("🚀 Procesar", disabled=not uploaded_files)
    
    if process_files and uploaded_files:
        process_uploaded_files(uploaded_files)

def process_uploaded_files(uploaded_files):
    """Procesar archivos subidos"""
    processor = DocumentProcessor()
    chunker = DocumentChunker()
    vector_store = st.session_state.chat_engine.retriever.vector_store
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    all_chunks = []
    processed_count = 0
    
    for i, uploaded_file in enumerate(uploaded_files):
        try:
            status_text.text(f"📄 Procesando: {uploaded_file.name}")
            
            # Validar archivo
            security_check = SecurityValidator.validate_file_safety(uploaded_file.name)
            if not security_check[0]:
                st.error(f"❌ {uploaded_file.name}: {security_check[1]}")
                continue
            
            # Guardar archivo temporalmente
            with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uploaded_file.name}") as tmp_file:
                tmp_file.write(uploaded_file.getvalue())
                tmp_file_path = tmp_file.name
            
            # Procesar documento
            content, metadata = processor.process_file(tmp_file_path)
            
            # Dividir en chunks
            chunks = chunker.chunk_text(content, metadata)
            all_chunks.extend(chunks)
            
            processed_count += 1
            
            # Limpiar archivo temporal
            os.unlink(tmp_file_path)
            
            # Actualizar progreso
            progress_bar.progress((i + 1) / len(uploaded_files))
            
        except Exception as e:
            st.error(f"❌ Error procesando {uploaded_file.name}: {str(e)}")
            continue
    
    if all_chunks:
        # Agregar chunks al vector store
        status_text.text("🔄 Agregando documentos a la base de conocimientos...")
        success = vector_store.add_documents(all_chunks)
        
        if success:
            st.success(f"✅ {processed_count} documento(s) procesado(s) correctamente")
            st.session_state.documents_loaded = True
        else:
            st.error("❌ Error agregando documentos a la base de datos")
    
    progress_bar.empty()
    status_text.empty()

def chat_interface():
    """Interfaz de chat principal"""
    st.markdown("### 💬 Chat con Maily")
    
    # Mostrar historial de conversación
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.conversation_history:
            if message['role'] == 'user':
                with st.chat_message("user"):
                    st.write(message['content'])
            else:
                with st.chat_message("assistant"):
                    st.write(message['content'])
                    
                    # Mostrar fuentes si existen
                    if 'sources' in message and message['sources']:
                        with st.expander(f"📚 Ver fuentes ({len(message['sources'])})"):
                            for i, source in enumerate(message['sources'][:3]):  # Mostrar máximo 3
                                st.markdown(f"""
                                <div class="source-box">
                                    <strong>📄 {source['filename']}</strong> (Relevancia: {source['similarity']:.2f})<br>
                                    <small>{source['preview']}</small>
                                </div>
                                """, unsafe_allow_html=True)
    
    # Input de usuario
    if user_query := st.chat_input("Pregunta algo sobre tus documentos regulatorios..."):
        # Validar entrada
        is_valid, error_msg = InputValidator.validate_query(user_query)
        if not is_valid:
            st.error(f"❌ {error_msg}")
            return
        
        # Agregar mensaje del usuario
        st.session_state.conversation_history.append({
            'role': 'user',
            'content': user_query,
            'timestamp': datetime.now()
        })
        
        # Mostrar mensaje del usuario inmediatamente
        with st.chat_message("user"):
            st.write(user_query)
        
        # Generar respuesta
        with st.chat_message("assistant"):
            with st.spinner("🤔 Pensando..."):
                response_data = st.session_state.chat_engine.chat(user_query)
            
            # Mostrar respuesta
            st.write(response_data['response'])
            
            # Mostrar fuentes
            if response_data.get('sources'):
                with st.expander(f"📚 Ver fuentes ({len(response_data['sources'])})"):
                    for source in response_data['sources'][:3]:
                        st.markdown(f"""
                        <div class="source-box">
                            <strong>📄 {source['filename']}</strong> (Relevancia: {source['similarity']:.2f})<br>
                            <small>{source['preview']}</small>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Mostrar metadatos si hay
            if 'metadata' in response_data:
                metadata = response_data['metadata']
                if 'confidence' in metadata:
                    confidence = metadata['confidence']
                    if confidence < 0.6:
                        st.warning("⚠️ Respuesta con baja confianza. Considera reformular la pregunta.")
        
        # Agregar respuesta al historial
        st.session_state.conversation_history.append({
            'role': 'assistant',
            'content': response_data['response'],
            'sources': response_data.get('sources', []),
            'metadata': response_data.get('metadata', {}),
            'timestamp': datetime.now()
        })
        
        st.rerun()

def document_generation_interface():
    """Interfaz de generación de documentos"""
    st.markdown("### 📝 Generar Documentos")
    
    # Estado de generación
    if st.session_state.generation_state is None:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.info("🚀 ¿Listo para generar un documento regulatorio? ¡Empecemos!")
        
        with col2:
            if st.button("▶️ Iniciar Generación"):
                st.session_state.generation_state = st.session_state.document_generator.start_generation()
                st.rerun()
    
    else:
        generation_step = st.session_state.generation_state
        
        # Mostrar progreso
        if 'step' in generation_step:
            st.progress(generation_step['step'] / generation_step['total_steps'])
            st.caption(f"Paso {generation_step['step']} de {generation_step['total_steps']}")
        
        # Mostrar pregunta actual
        st.markdown(f"**{generation_step['question']}**")
        
        # Input del usuario
        user_input = st.text_area(
            "Tu respuesta:",
            height=100,
            key=f"gen_input_{generation_step.get('step', 0)}"
        )
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("➡️ Continuar") and user_input.strip():
                # Procesar input del usuario
                with st.spinner("Procesando..."):
                    result = st.session_state.document_generator.process_user_input(user_input)
                
                if result.get('type') == 'document_generated':
                    # Documento generado exitosamente
                    document = result['document']
                    
                    st.success(result['message'])
                    
                    # Mostrar preview del documento
                    with st.expander("👀 Vista previa del documento", expanded=True):
                        st.markdown(document.content[:2000] + "..." if len(document.content) > 2000 else document.content)
                    
                    # Botón de descarga
                    if document.file_path:
                        with open(document.file_path, 'rb') as f:
                            st.download_button(
                                label="⬇️ Descargar documento (.docx)",
                                data=f.read(),
                                file_name=f"{document.title}.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )
                    
                    # Reset para nueva generación
                    st.session_state.generation_state = None
                    
                elif result.get('type') == 'generation_error':
                    st.error(result['message'])
                    st.session_state.generation_state = None
                
                else:
                    # Continuar con siguiente pregunta
                    st.session_state.generation_state = result
                    st.rerun()
        
        with col2:
            if st.button("🔄 Reiniciar"):
                st.session_state.generation_state = st.session_state.document_generator.restart_generation()
                st.rerun()
        
        with col3:
            if st.button("❌ Cancelar"):
                st.session_state.generation_state = None
                st.rerun()

def main():
    """Función principal"""
    
    # Inicializar sesión
    initialize_session_state()
    
    # Verificar configuración
    check_configuration()
    
    # Header principal
    st.markdown("""
    <div class="main-header">
        <h1>🤖 Maily</h1>
        <h3>Tu Asistente Especializada en Asuntos Regulatorios</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # Configuración de sidebar
    max_results, similarity_threshold, use_pinecone = sidebar_configuration()
    
    # Inicializar motores
    if not initialize_engines(use_pinecone):
        st.stop()
    
    # Pestañas principales
    tab1, tab2, tab3 = st.tabs(["💬 Chat", "📝 Generar Documentos", "📁 Gestionar Archivos"])
    
    with tab1:
        if not st.session_state.documents_loaded:
            st.warning("⚠️ No hay documentos cargados. Ve a la pestaña 'Gestionar Archivos' para cargar documentos regulatorios.")
        else:
            chat_interface()
    
    with tab2:
        document_generation_interface()
    
    with tab3:
        document_upload_section()
        
        # Mostrar documentos cargados
        st.markdown("### 📚 Documentos Cargados")
        
        if st.session_state.chat_engine:
            stats = st.session_state.chat_engine.retriever.get_document_stats()
            
            if stats.get('total_documents', 0) > 0:
                st.success(f"✅ {stats['total_documents']} documentos en la base de conocimientos")
                
                # Botón para ver estadísticas detalladas
                if st.button("📊 Ver estadísticas detalladas"):
                    st.json(stats)
            else:
                st.info("ℹ️ No hay documentos cargados aún")
        
        # Comandos de chat útiles
        with st.expander("💡 Comandos útiles"):
            st.markdown("""
            **Comandos de chat que puedes usar:**
            
            • `/help` - Mostrar ayuda
            • `/stats` - Ver estadísticas del sistema
            • `/documentos` - Listar documentos cargados
            • `/buscar [términos]` - Buscar documentos específicos
            • `/clear` - Limpiar historial de chat
            
            **Ejemplos de preguntas:**
            
            • "¿Cuál es el procedimiento de auditoría más reciente?"
            • "¿Qué normativas aplican para productos farmacéuticos?"
            • "¿Dónde encuentro la política de calidad?"
            • "¿Cuándo vence la certificación ISO 9001?"
            """)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8em;'>
        🤖 Maily v1.0 - Desarrollado para optimizar la gestión regulatoria con IA<br>
        Sesión actual: {} documentos cargados
    </div>
    """.format(
        st.session_state.chat_engine.retriever.get_document_stats().get('total_documents', 0) if st.session_state.chat_engine else 0
    ), unsafe_allow_html=True)

if __name__ == "__main__":
    main()
