"""
Maily MVP Ultra-Simplificado
Solo Streamlit + OpenAI - Sin otras dependencias problemáticas
"""
import streamlit as st
import os
from pathlib import Path
from datetime import datetime
import tempfile
import json

# Cargar configuraciones simples
def load_env():
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

load_env()

# Configurar página
st.set_page_config(
    page_title="Maily MVP",
    page_icon="🤖",
    layout="wide"
)

# Almacenamiento simple en memoria
if 'documents' not in st.session_state:
    st.session_state.documents = []
if 'conversation' not in st.session_state:
    st.session_state.conversation = []

def simple_openai_call(messages, api_key):
    """Llamada simple a OpenAI usando requests"""
    import requests
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "gpt-4",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1000
    }
    
    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error calling OpenAI: {str(e)}"

def simple_search(query, documents):
    """Búsqueda simple por palabras clave"""
    if not documents:
        return []
    
    query_words = query.lower().split()
    results = []
    
    for doc in documents:
        text_lower = doc['content'].lower()
        score = sum(1 for word in query_words if word in text_lower)
        
        if score > 0:
            results.append({
                'content': doc['content'][:300] + "...",
                'filename': doc['filename'],
                'score': score
            })
    
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:3]

def main():
    st.title("🤖 Maily - MVP Ultra-Simple")
    st.caption("Versión básica sin dependencias complejas")
    
    # Verificar API Key
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key or openai_key == "your-openai-api-key-here":
        st.error("Configure su OPENAI_API_KEY en el archivo .env")
        st.code("""
        # Crear archivo .env con:
        OPENAI_API_KEY=sk-su-api-key-aqui
        """)
        st.stop()
    
    # Sidebar con información
    with st.sidebar:
        st.header("📊 Estado")
        st.metric("Documentos", len(st.session_state.documents))
        st.metric("Conversaciones", len(st.session_state.conversation))
        
        if st.button("🗑️ Limpiar Todo"):
            st.session_state.documents = []
            st.session_state.conversation = []
            st.rerun()
    
    # Tabs principales
    tab1, tab2 = st.tabs(["💬 Chat", "📁 Documentos"])
    
    with tab2:
        st.header("Cargar Documentos")
        
        uploaded_files = st.file_uploader(
            "Subir archivos de texto",
            type=['txt'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            for file in uploaded_files:
                if file.name not in [doc['filename'] for doc in st.session_state.documents]:
                    try:
                        content = str(file.read(), "utf-8")
                        st.session_state.documents.append({
                            'filename': file.name,
                            'content': content,
                            'added': datetime.now().isoformat()
                        })
                        st.success(f"✅ {file.name} cargado")
                    except Exception as e:
                        st.error(f"❌ Error cargando {file.name}: {str(e)}")
        
        # Mostrar documentos cargados
        if st.session_state.documents:
            st.subheader("Documentos Cargados")
            for doc in st.session_state.documents:
                with st.expander(f"📄 {doc['filename']}"):
                    st.text(doc['content'][:200] + "...")
    
    with tab1:
        st.header("Chat con sus documentos")
        
        # Mostrar conversación
        for msg in st.session_state.conversation:
            with st.chat_message(msg['role']):
                st.write(msg['content'])
                if 'sources' in msg:
                    with st.expander("📚 Fuentes"):
                        for source in msg['sources']:
                            st.write(f"**{source['filename']}** (score: {source['score']})")
                            st.write(source['content'])
        
        # Input del usuario
        if prompt := st.chat_input("Pregunta sobre sus documentos"):
            # Agregar mensaje del usuario
            st.session_state.conversation.append({
                'role': 'user',
                'content': prompt
            })
            
            with st.chat_message("user"):
                st.write(prompt)
            
            # Buscar en documentos
            relevant_docs = simple_search(prompt, st.session_state.documents)
            
            # Preparar contexto
            if relevant_docs:
                context = "\n\n".join([
                    f"Documento: {doc['filename']}\nContenido: {doc['content']}"
                    for doc in relevant_docs
                ])
                
                system_msg = """Eres Maily, una asistente especializada en asuntos regulatorios. 
                Responde basándote únicamente en los documentos proporcionados. 
                Si la información no está en los documentos, dilo claramente."""
                
                messages = [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": f"Contexto de documentos:\n{context}\n\nPregunta: {prompt}"}
                ]
                
                with st.chat_message("assistant"):
                    with st.spinner("Pensando..."):
                        response = simple_openai_call(messages, openai_key)
                    
                    st.write(response)
                    
                    # Mostrar fuentes
                    with st.expander("📚 Fuentes utilizadas"):
                        for doc in relevant_docs:
                            st.write(f"**{doc['filename']}** (relevancia: {doc['score']})")
                            st.write(doc['content'][:150] + "...")
                    
                    # Guardar respuesta
                    st.session_state.conversation.append({
                        'role': 'assistant',
                        'content': response,
                        'sources': relevant_docs
                    })
            else:
                with st.chat_message("assistant"):
                    no_docs_msg = "No encontré documentos relevantes para su consulta. ¿Ha cargado documentos relacionados con su pregunta?"
                    st.write(no_docs_msg)
                    
                    st.session_state.conversation.append({
                        'role': 'assistant',
                        'content': no_docs_msg
                    })
            
            st.rerun()

if __name__ == "__main__":
    main()
