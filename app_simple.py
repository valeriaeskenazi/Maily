"""
Aplicación MVP ultra-simple de Maily - SIN ChromaDB
Versión que funciona sin dependencias problemáticas
"""
import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import tempfile
import os

# Configurar path para imports
sys.path.append(str(Path(__file__).parent))

# Imports locales simplificados
from config.settings import settings
from src.rag.simple_rag import simple_rag
from src.utils.validators import InputValidator

# Configurar página
st.set_page_config(
    page_title="Maily - Asistente Regulatoria",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado (mismo que antes)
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
    .success-box {
        border-left: 3px solid #51cf66;
        padding: 1rem;
        background-color: #f3faf3;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Inicializar variables de sesión"""
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    
    if 'documents_loaded' not in st.session_state:
        st.session_state.documents_loaded = False

def process_simple_query(user_message: str) -> dict:
    """Procesar consulta usando RAG simple"""
    
    # Buscar documentos relevantes
    results = simple_rag.search(user_message, k=5)
    
    if not results:
        return {
            'response': "No encontré información relevante en los documentos cargados. ¿Podrías cargar algunos documentos primero?",
            'sources': [],
            'type': 'no_results'
        }
    
    # Crear respuesta simple basada en resultados
    response_parts = [
        f"Basándome en los documentos cargados, encontré información relevante:\n"
    ]
    
    for i, result in enumerate(results[:3], 1):
        filename = result['metadata']['source_file']
        similarity = result['similarity']
        preview = result['text'][:200]
        
        response_parts.append(f"{i}. **{filename}** (relevancia: {similarity:.2f})")
        response_parts.append(f"   {preview}...\n")
    
    return {
        'response': '\n'.join(response_parts),
        'sources': results[:3],
        'type': 'simple_rag'
    }

def sidebar_configuration():
    """Barra lateral simplificada"""
    st.sidebar.markdown("## ⚙️ Configuración")
    
    # Estado del sistema
    with st.sidebar.expander("📊 Estado del Sistema", expanded=False):
        stats = simple_rag.get_stats()
        st.metric("Documentos cargados", stats.get('total_documents', 0))
        st.metric("Backend", stats.get('backend', 'Simple'))
    
    # Botón para limpiar
    if st.sidebar.button("🗑️ Limpiar Chat"):
        st.session_state.conversation_history = []
        st.rerun()

def document_upload_section():
    """Sección de carga simplificada"""
    st.markdown("### 📁 Cargar Documentos")
    st.info("⚡ Versión simplificada - Solo archivos TXT y DOCX por ahora")
    
    uploaded_files = st.file_uploader(
        "Sube documentos de texto",
        type=['txt', 'docx'],
        accept_multiple_files=True,
        help="Por ahora solo TXT y DOCX (sin PDFs para evitar problemas de instalación)"
    )
    
    if uploaded_files:
        st.info(f"📄 {len(uploaded_files)} archivo(s) seleccionado(s)")
        
        if st.button("🚀 Procesar Archivos"):
            process_uploaded_files_simple(uploaded_files)

def process_uploaded_files_simple(uploaded_files):
    """Procesar archivos de forma simple"""
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    processed_count = 0
    
    for i, uploaded_file in enumerate(uploaded_files):
        try:
            status_text.text(f"📄 Procesando: {uploaded_file.name}")
            
            # Leer contenido del archivo
            if uploaded_file.name.endswith('.txt'):
                content = str(uploaded_file.read(), "utf-8")
            elif uploaded_file.name.endswith('.docx'):
                # Para DOCX necesitaríamos python-docx, pero por simplicidad usamos texto
                content = f"[Archivo DOCX: {uploaded_file.name}] - Contenido no procesado en versión simplificada"
            else:
                continue
            
            # Agregar al RAG simple
            simple_rag.add_document(
                text=content,
                filename=uploaded_file.name,
                metadata={'file_type': Path(uploaded_file.name).suffix}
            )
            
            processed_count += 1
            progress_bar.progress((i + 1) / len(uploaded_files))
            
        except Exception as e:
            st.error(f"❌ Error procesando {uploaded_file.name}: {str(e)}")
            continue
    
    if processed_count > 0:
        st.success(f"✅ {processed_count} documento(s) procesado(s)")
        st.session_state.documents_loaded = True
    
    progress_bar.empty()
    status_text.empty()

def chat_interface():
    """Interfaz de chat simplificada"""
    st.markdown("### 💬 Chat con Maily (Versión Simplificada)")
    
    # Mostrar historial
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
                            for source in message['sources']:
                                st.markdown(f"""
                                <div class="source-box">
                                    <strong>📄 {source['metadata']['source_file']}</strong> (Relevancia: {source['similarity']:.2f})<br>
                                    <small>{source['text'][:150]}...</small>
                                </div>
                                """, unsafe_allow_html=True)
    
    # Input de usuario
    if user_query := st.chat_input("Pregunta algo sobre tus documentos..."):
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
        
        # Mostrar mensaje del usuario
        with st.chat_message("user"):
            st.write(user_query)
        
        # Generar respuesta
        with st.chat_message("assistant"):
            with st.spinner("🤔 Buscando..."):
                response_data = process_simple_query(user_query)
            
            st.write(response_data['response'])
            
            # Mostrar fuentes si hay
            if response_data.get('sources'):
                with st.expander(f"📚 Ver fuentes ({len(response_data['sources'])})"):
                    for source in response_data['sources']:
                        st.markdown(f"""
                        <div class="source-box">
                            <strong>📄 {source['metadata']['source_file']}</strong> (Relevancia: {source['similarity']:.2f})<br>
                            <small>{source['text'][:150]}...</small>
                        </div>
                        """, unsafe_allow_html=True)
        
        # Agregar respuesta al historial
        st.session_state.conversation_history.append({
            'role': 'assistant',
            'content': response_data['response'],
            'sources': response_data.get('sources', []),
            'timestamp': datetime.now()
        })
        
        st.rerun()

def main():
    """Función principal simplificada"""
    
    # Inicializar sesión
    initialize_session_state()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🤖 Maily MVP</h1>
        <h3>Versión Simplificada - Sin ChromaDB</h3>
        <p><small>Esta es una versión ultra-simple para probar rápidamente</small></p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    sidebar_configuration()
    
    # Verificar OpenAI API Key
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your-openai-api-key-here":
        st.error("⚠️ Configura tu OPENAI_API_KEY en el archivo .env")
        st.info("1. Copia .env.example como .env\n2. Agrega tu API key de OpenAI")
        st.stop()
    
    # Tabs
    tab1, tab2 = st.tabs(["💬 Chat Simple", "📁 Cargar Archivos"])
    
    with tab1:
        if not st.session_state.documents_loaded:
            st.warning("⚠️ No hay documentos cargados. Ve a 'Cargar Archivos' para subir documentos.")
            st.info("💡 **Comandos disponibles:**\n- Pregunta sobre documentos cargados\n- '/stats' - Ver estadísticas")
        else:
            chat_interface()
    
    with tab2:
        document_upload_section()
        
        # Mostrar documentos cargados
        stats = simple_rag.get_stats()
        if stats['total_documents'] > 0:
            st.success(f"✅ {stats['total_documents']} documentos cargados")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8em;'>
        🤖 Maily MVP - Versión Simplificada sin ChromaDB<br>
        <strong>Próximo paso:</strong> Una vez que funcione, migraremos a la versión completa
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
