"""
Maily ULTRA-MINIMO - Solo terminal/consola
Sin Streamlit, sin PyArrow, sin nada problemático
"""
import os
import requests
import json
from pathlib import Path

def load_env():
    """Cargar variables de .env"""
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

def call_openai(messages, api_key):
    """Llamada directa a OpenAI API"""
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
    
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers=headers,
        json=data,
        timeout=30
    )
    
    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        return f"Error: {response.status_code} - {response.text}"

class SimpleChatBot:
    def __init__(self):
        load_env()
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.documents = []
        self.conversation = []
        
        if not self.api_key:
            print("❌ Error: Configure OPENAI_API_KEY en archivo .env")
            exit(1)
    
    def add_document(self, filename, content):
        """Agregar documento simple"""
        self.documents.append({
            'filename': filename,
            'content': content
        })
        print(f"✅ Documento agregado: {filename}")
    
    def search_documents(self, query):
        """Búsqueda simple por palabras"""
        if not self.documents:
            return []
        
        query_words = query.lower().split()
        results = []
        
        for doc in self.documents:
            text = doc['content'].lower()
            score = sum(1 for word in query_words if word in text)
            
            if score > 0:
                results.append({
                    'filename': doc['filename'],
                    'content': doc['content'][:300] + "...",
                    'score': score
                })
        
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:3]
    
    def chat(self, user_message):
        """Chat principal"""
        print(f"\n👤 Usuario: {user_message}")
        
        # Buscar documentos relevantes
        relevant_docs = self.search_documents(user_message)
        
        if relevant_docs:
            context = "\n\n".join([
                f"Documento: {doc['filename']}\n{doc['content']}"
                for doc in relevant_docs
            ])
            
            system_msg = """Eres Maily, asistente regulatoria. 
            Responde basándote en los documentos proporcionados."""
            
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": f"Contexto:\n{context}\n\nPregunta: {user_message}"}
            ]
        else:
            messages = [
                {"role": "system", "content": "Eres Maily, asistente regulatoria."},
                {"role": "user", "content": user_message}
            ]
        
        # Llamar a OpenAI
        response = call_openai(messages, self.api_key)
        
        print(f"\n🤖 Maily: {response}")
        
        if relevant_docs:
            print(f"\n📚 Fuentes consultadas:")
            for doc in relevant_docs:
                print(f"  - {doc['filename']} (relevancia: {doc['score']})")
        
        return response
    
    def load_document_from_file(self, filepath):
        """Cargar documento desde archivo"""
        try:
            path = Path(filepath)
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.add_document(path.name, content)
            else:
                print(f"❌ Archivo no encontrado: {filepath}")
        except Exception as e:
            print(f"❌ Error cargando {filepath}: {str(e)}")
    
    def run(self):
        """Ejecutar chat interactivo"""
        print("🤖 MAILY - Asistente Regulatoria (Versión Terminal)")
        print("=" * 50)
        print("Comandos disponibles:")
        print("  'load <archivo>' - Cargar documento")
        print("  'docs' - Ver documentos cargados")
        print("  'quit' - Salir")
        print("=" * 50)
        
        while True:
            try:
                user_input = input("\n💬 Escriba su consulta: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == 'quit':
                    print("👋 ¡Hasta luego!")
                    break
                
                elif user_input.startswith('load '):
                    filepath = user_input[5:].strip()
                    self.load_document_from_file(filepath)
                
                elif user_input.lower() == 'docs':
                    print(f"\n📁 Documentos cargados ({len(self.documents)}):")
                    for i, doc in enumerate(self.documents, 1):
                        print(f"  {i}. {doc['filename']}")
                
                else:
                    self.chat(user_input)
                    
            except KeyboardInterrupt:
                print("\n👋 ¡Hasta luego!")
                break
            except Exception as e:
                print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    bot = SimpleChatBot()
    bot.run()
