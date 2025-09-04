"""
Simple RAG sin vector database para MVP ultra-rápido
Usa búsqueda de texto simple hasta que resolvamos PyArrow
"""
from typing import List, Dict, Optional
import re
from datetime import datetime

class SimpleRAG:
    """RAG simplificado sin base de datos vectorial"""
    
    def __init__(self):
        self.documents = []  # Lista simple de documentos
        
    def add_document(self, text: str, filename: str, metadata: Dict = None):
        """Agregar documento a la colección simple"""
        doc = {
            'id': len(self.documents),
            'text': text,
            'filename': filename,
            'metadata': metadata or {},
            'added_at': datetime.now().isoformat()
        }
        self.documents.append(doc)
        return True
    
    def search(self, query: str, k: int = 5) -> List[Dict]:
        """Búsqueda simple por palabras clave"""
        query_words = query.lower().split()
        results = []
        
        for doc in self.documents:
            text_lower = doc['text'].lower()
            
            # Calcular score simple basado en palabras coincidentes
            score = 0
            for word in query_words:
                if word in text_lower:
                    score += text_lower.count(word)
            
            if score > 0:
                results.append({
                    'text': doc['text'][:500] + '...' if len(doc['text']) > 500 else doc['text'],
                    'similarity': min(score / 10, 1.0),  # Normalizar score
                    'metadata': {
                        'source_file': doc['filename'],
                        'chunk_number': 1,
                        'file_type': doc['metadata'].get('file_type', ''),
                        'upload_date': doc['added_at']
                    }
                })
        
        # Ordenar por score y devolver top k
        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:k]
    
    def get_stats(self) -> Dict:
        """Estadísticas simples"""
        return {
            'total_documents': len(self.documents),
            'backend': 'simple_search',
            'embedding_model': 'keyword_matching'
        }

# Instancia global para usar en lugar de ChromaDB
simple_rag = SimpleRAG()
