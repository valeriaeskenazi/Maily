"""
Vector Store para Maily
Maneja la base de datos vectorial con Chroma (local) y Pinecone (producción)
"""
import os
from typing import List, Dict, Optional, Tuple
from abc import ABC, abstractmethod
import json

# Vector databases
import chromadb
from chromadb.config import Settings
try:
    import pinecone
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False

# Embeddings
from langchain_openai import OpenAIEmbeddings
from langchain.docstore.document import Document

# Utilities
from loguru import logger
from config.settings import settings

class VectorStoreInterface(ABC):
    """Interfaz base para vector stores"""
    
    @abstractmethod
    def add_documents(self, documents: List[Dict]) -> bool:
        """Agregar documentos al vector store"""
        pass
    
    @abstractmethod
    def search(self, query: str, k: int = 10, threshold: float = 0.7) -> List[Dict]:
        """Buscar documentos similares"""
        pass
    
    @abstractmethod
    def delete_document(self, document_id: str) -> bool:
        """Eliminar documento"""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict:
        """Obtener estadísticas del vector store"""
        pass

class ChromaVectorStore(VectorStoreInterface):
    """Vector Store usando Chroma (para desarrollo local)"""
    
    def __init__(self, collection_name: str = "maily_documents", persist_directory: str = None):
        self.collection_name = collection_name
        self.persist_directory = persist_directory or str(settings.VECTOR_DB_DIR)
        
        # Configurar cliente Chroma
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Obtener o crear colección
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Colección existente cargada: {self.collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Documentos regulatorios de Maily"}
            )
            logger.info(f"Nueva colección creada: {self.collection_name}")
        
        # Configurar embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.EMBEDDING_MODEL
        )
    
    def add_documents(self, documents: List[Dict]) -> bool:
        """
        Agregar documentos a la colección
        
        Args:
            documents: Lista de documentos con text, metadata, etc.
            
        Returns:
            bool: True si se agregaron correctamente
        """
        try:
            texts = []
            metadatas = []
            ids = []
            
            for i, doc in enumerate(documents):
                # Generar ID único
                doc_id = f"{doc.get('file_hash', 'unknown')}_{doc.get('chunk_number', i)}"
                
                texts.append(doc['text'])
                
                # Preparar metadatos (Chroma requiere strings)
                metadata = {
                    'source_file': str(doc.get('source_file', '')),
                    'file_type': str(doc.get('file_type', '')),
                    'chunk_number': str(doc.get('chunk_number', 0)),
                    'upload_date': str(doc.get('upload_date', '')),
                    'word_count': str(doc.get('word_count', 0))
                }
                
                metadatas.append(metadata)
                ids.append(doc_id)
            
            # Generar embeddings
            logger.info(f"Generando embeddings para {len(texts)} documentos...")
            embeddings = self.embeddings.embed_documents(texts)
            
            # Agregar a la colección
            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"✅ {len(documents)} documentos agregados a Chroma")
            return True
            
        except Exception as e:
            logger.error(f"Error agregando documentos a Chroma: {str(e)}")
            return False
    
    def search(self, query: str, k: int = 10, threshold: float = 0.7) -> List[Dict]:
        """
        Buscar documentos similares
        
        Args:
            query: Consulta de búsqueda
            k: Número máximo de resultados
            threshold: Umbral de similitud mínimo
            
        Returns:
            Lista de documentos encontrados
        """
        try:
            # Generar embedding de la consulta
            query_embedding = self.embeddings.embed_query(query)
            
            # Buscar en la colección
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Procesar resultados
            documents = []
            
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0],
                    results['distances'][0]
                )):
                    # Convertir distancia a score de similitud
                    similarity = 1 - distance
                    
                    if similarity >= threshold:
                        documents.append({
                            'text': doc,
                            'metadata': metadata,
                            'similarity': similarity,
                            'rank': i + 1
                        })
            
            logger.info(f"🔍 Encontrados {len(documents)} documentos para: '{query[:50]}...'")
            return documents
            
        except Exception as e:
            logger.error(f"Error buscando en Chroma: {str(e)}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """Eliminar documento por ID"""
        try:
            self.collection.delete(ids=[document_id])
            logger.info(f"Documento eliminado: {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error eliminando documento {document_id}: {str(e)}")
            return False
    
    def get_stats(self) -> Dict:
        """Obtener estadísticas de la colección"""
        try:
            count = self.collection.count()
            return {
                "total_documents": count,
                "collection_name": self.collection_name,
                "persist_directory": self.persist_directory,
                "embedding_model": settings.EMBEDDING_MODEL
            }
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {str(e)}")
            return {"error": str(e)}
    
    def reset_collection(self) -> bool:
        """Reiniciar la colección (eliminar todos los documentos)"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Documentos regulatorios de Maily"}
            )
            logger.warning(f"⚠️ Colección reiniciada: {self.collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error reiniciando colección: {str(e)}")
            return False

class PineconeVectorStore(VectorStoreInterface):
    """Vector Store usando Pinecone (para producción)"""
    
    def __init__(self, index_name: str = None, dimension: int = 1536):
        if not PINECONE_AVAILABLE:
            raise ImportError("Pinecone no está instalado. Instalar con: pip install pinecone-client")
        
        self.index_name = index_name or settings.PINECONE_INDEX_NAME
        self.dimension = dimension
        
        # Configurar Pinecone
        pinecone.init(
            api_key=settings.PINECONE_API_KEY,
            environment=settings.PINECONE_ENVIRONMENT
        )
        
        # Crear o conectar al índice
        if self.index_name not in pinecone.list_indexes():
            pinecone.create_index(
                name=self.index_name,
                dimension=self.dimension,
                metric='cosine'
            )
            logger.info(f"Índice Pinecone creado: {self.index_name}")
        
        self.index = pinecone.Index(self.index_name)
        
        # Configurar embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.EMBEDDING_MODEL
        )
        
        logger.info(f"Pinecone conectado: {self.index_name}")
    
    def add_documents(self, documents: List[Dict]) -> bool:
        """Agregar documentos a Pinecone"""
        try:
            vectors = []
            
            for i, doc in enumerate(documents):
                # Generar embedding
                text = doc['text']
                embedding = self.embeddings.embed_query(text)
                
                # Preparar metadatos
                metadata = {
                    'text': text[:1000],  # Pinecone tiene límites en metadatos
                    'source_file': doc.get('source_file', ''),
                    'file_type': doc.get('file_type', ''),
                    'chunk_number': doc.get('chunk_number', 0),
                    'upload_date': doc.get('upload_date', ''),
                    'word_count': doc.get('word_count', 0)
                }
                
                # ID único
                doc_id = f"{doc.get('file_hash', 'unknown')}_{doc.get('chunk_number', i)}"
                
                vectors.append({
                    'id': doc_id,
                    'values': embedding,
                    'metadata': metadata
                })
            
            # Subir en lotes
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.index.upsert(vectors=batch)
            
            logger.info(f"✅ {len(documents)} documentos agregados a Pinecone")
            return True
            
        except Exception as e:
            logger.error(f"Error agregando documentos a Pinecone: {str(e)}")
            return False
    
    def search(self, query: str, k: int = 10, threshold: float = 0.7) -> List[Dict]:
        """Buscar en Pinecone"""
        try:
            # Generar embedding de la consulta
            query_embedding = self.embeddings.embed_query(query)
            
            # Buscar
            results = self.index.query(
                vector=query_embedding,
                top_k=k,
                include_metadata=True
            )
            
            # Procesar resultados
            documents = []
            for i, match in enumerate(results['matches']):
                if match['score'] >= threshold:
                    documents.append({
                        'text': match['metadata'].get('text', ''),
                        'metadata': match['metadata'],
                        'similarity': match['score'],
                        'rank': i + 1
                    })
            
            logger.info(f"🔍 Encontrados {len(documents)} documentos en Pinecone")
            return documents
            
        except Exception as e:
            logger.error(f"Error buscando en Pinecone: {str(e)}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """Eliminar documento de Pinecone"""
        try:
            self.index.delete(ids=[document_id])
            logger.info(f"Documento eliminado de Pinecone: {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error eliminando documento: {str(e)}")
            return False
    
    def get_stats(self) -> Dict:
        """Estadísticas de Pinecone"""
        try:
            stats = self.index.describe_index_stats()
            return {
                "total_documents": stats.get('total_vector_count', 0),
                "index_name": self.index_name,
                "dimension": self.dimension,
                "embedding_model": settings.EMBEDDING_MODEL
            }
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas de Pinecone: {str(e)}")
            return {"error": str(e)}

class VectorStoreManager:
    """Manager para alternar entre Chroma y Pinecone"""
    
    def __init__(self, use_pinecone: bool = False):
        self.use_pinecone = use_pinecone and PINECONE_AVAILABLE and settings.PINECONE_API_KEY
        
        if self.use_pinecone:
            try:
                self.vector_store = PineconeVectorStore()
                logger.info("🚀 Usando Pinecone para vector store")
            except Exception as e:
                logger.warning(f"Error configurando Pinecone, usando Chroma: {str(e)}")
                self.vector_store = ChromaVectorStore()
        else:
            self.vector_store = ChromaVectorStore()
            logger.info("🏠 Usando Chroma local para vector store")
    
    def add_documents(self, documents: List[Dict]) -> bool:
        """Agregar documentos"""
        return self.vector_store.add_documents(documents)
    
    def search(self, query: str, k: int = 10, threshold: float = 0.7) -> List[Dict]:
        """Buscar documentos"""
        return self.vector_store.search(query, k, threshold)
    
    def delete_document(self, document_id: str) -> bool:
        """Eliminar documento"""
        return self.vector_store.delete_document(document_id)
    
    def get_stats(self) -> Dict:
        """Obtener estadísticas"""
        stats = self.vector_store.get_stats()
        stats['backend'] = 'pinecone' if self.use_pinecone else 'chroma'
        return stats
    
    def get_backend_info(self) -> str:
        """Información del backend usado"""
        return "Pinecone" if self.use_pinecone else "Chroma (Local)"
