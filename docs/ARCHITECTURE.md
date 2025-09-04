# 🏗️ Arquitectura de Maily

## Descripción General

Maily está construida como una aplicación modular con separación clara de responsabilidades, siguiendo principios de arquitectura limpia.

## Arquitectura de Alto Nivel

```
┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │
│   (Streamlit)   │◄──►│   (FastAPI)     │
└─────────────────┘    └─────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────────────────────────────┐
│           Chat Engine                   │
├─────────────────┬───────────────────────┤
│   RAG Module    │  Document Generator   │
└─────────────────┴───────────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│   Vector Store  │    │   LLM Services  │
│   (Chroma/      │    │   (OpenAI)      │
│    Pinecone)    │    │                 │
└─────────────────┘    └─────────────────┘
```

## Módulos Principales

### 1. **Frontend (app.py)**
- **Responsabilidad**: Interfaz de usuario con Streamlit
- **Características**:
  - Chat interactivo
  - Carga de documentos
  - Generación de documentos
  - Configuración del sistema

### 2. **Chat Engine (src/llm/chat_engine.py)**
- **Responsabilidad**: Coordinación de conversaciones
- **Características**:
  - Gestión de sesiones
  - Clasificación de consultas
  - Comandos especiales
  - Memoria conversacional

### 3. **RAG Module (src/rag/)**

#### DocumentProcessor
- **Responsabilidad**: Procesamiento de documentos
- **Formatos soportados**: PDF, DOCX, TXT, CSV
- **Características**:
  - Extracción de texto
  - Metadatos de documentos
  - Validación de archivos

#### VectorStore
- **Responsabilidad**: Gestión de embeddings
- **Backends**:
  - **Chroma**: Desarrollo local
  - **Pinecone**: Producción escalable
- **Características**:
  - Búsqueda semántica
  - Persistencia de datos
  - Métricas de similitud

#### Retriever
- **Responsabilidad**: Recuperación y ranking
- **Características**:
  - RAG avanzado
  - Análisis multi-consulta
  - Verificación de compliance

### 4. **Document Generator (src/llm/document_generator.py)**
- **Responsabilidad**: Generación de documentos
- **Características**:
  - Flujo interactivo
  - Plantillas predefinidas
  - Exportación a Word
  - Validación de contenido

### 5. **Utilities (src/utils/)**

#### FileManager
- **Responsabilidad**: Gestión de archivos
- **Características**:
  - Upload seguro
  - Validación de tipos
  - Gestión de temporales

#### Validators
- **Responsabilidad**: Validación y seguridad
- **Características**:
  - Sanitización de inputs
  - Validación de configuración
  - Checks de seguridad

## Flujo de Datos

### Flujo RAG (Consultas)
```
Usuario → Chat Engine → Retriever → Vector Store → LLM → Respuesta
```

1. **Input del usuario** → validación de entrada
2. **Clasificación de consulta** → determinar tipo de respuesta
3. **Búsqueda semántica** → recuperar documentos relevantes
4. **Generación de contexto** → preparar prompt para LLM
5. **Generación de respuesta** → usar LLM con contexto
6. **Post-procesamiento** → formatear y validar respuesta

### Flujo de Carga de Documentos
```
Archivo → Processor → Chunker → Embeddings → Vector Store
```

1. **Validación de archivo** → seguridad y formato
2. **Extracción de texto** → procesamiento por tipo
3. **Chunking** → división en fragmentos
4. **Generación de embeddings** → OpenAI embeddings
5. **Almacenamiento** → Vector store con metadatos

### Flujo de Generación de Documentos
```
Usuario → Generator → LLM → Template → Word Export
```

1. **Especificación interactiva** → recolección de requerimientos
2. **Búsqueda de referencias** → documentos relacionados
3. **Generación de contenido** → LLM con plantillas
4. **Post-procesamiento** → mejoras y validación
5. **Exportación** → formato Word con estilos

## Patrones de Diseño

### 1. **Strategy Pattern**
- **VectorStoreInterface**: Abstracción para diferentes backends
- **Implementaciones**: ChromaVectorStore, PineconeVectorStore

### 2. **Factory Pattern**
- **VectorStoreManager**: Selección automática de backend
- **DocumentProcessor**: Procesadores específicos por tipo

### 3. **Observer Pattern**
- **Chat Engine**: Observa estado de conversación
- **Session Management**: Tracking de actividad de usuario

### 4. **Template Method**
- **Document Generation**: Flujo consistente con variaciones por tipo
- **Content Validation**: Pasos comunes con validaciones específicas

## Configuración y Extensibilidad

### Variables de Entorno
- **OpenAI**: API key y modelos
- **Pinecone**: Configuración de producción
- **Limits**: Tamaños de archivo, chunks, etc.

### Extensión de Tipos de Documento
1. Agregar plantilla en `config/prompts.py`
2. Definir estructura en `DOCUMENT_TYPES`
3. Implementar validación específica

### Integración de Nuevos Backends
1. Implementar `VectorStoreInterface`
2. Agregar a `VectorStoreManager`
3. Configurar en settings

## Consideraciones de Seguridad

### Input Validation
- **Sanitización**: Prevención de inyecciones
- **File Validation**: Tipos y tamaños permitidos
- **Path Security**: Prevención de directory traversal

### Data Privacy
- **Local Processing**: Datos sensibles localmente
- **API Security**: Rotación de keys
- **Audit Logs**: Trazabilidad de acciones

## Performance y Escalabilidad

### Optimizaciones Implementadas
- **Chunking inteligente**: División por párrafos y oraciones
- **Caching de embeddings**: Evita recálculo innecesario
- **Batch processing**: Carga eficiente de múltiples documentos
- **Lazy loading**: Inicialización bajo demanda

### Métricas de Performance
- **Tiempo de respuesta**: < 3 segundos para consultas típicas
- **Throughput**: 100+ documentos por minuto
- **Memory usage**: < 2GB para 10,000 documentos
- **Storage**: 1MB por 1000 chunks típicos

## Migración y Deployment

### Desarrollo → Producción
1. **Vector Store**: Chroma → Pinecone
2. **Backend**: Streamlit → FastAPI + React
3. **Database**: SQLite → PostgreSQL
4. **Infrastructure**: Local → Cloud (AWS/Azure)

### Estrategia de Migración
- **Datos**: Export/import automático de embeddings
- **Configuración**: Environment-specific configs
- **Zero-downtime**: Blue-green deployment
- **Rollback**: Versioning de modelos y datos

## Monitoreo y Logging

### Métricas Clave
- **Usage**: Consultas por minuto/hora
- **Quality**: Ratings de respuestas de usuarios
- **Performance**: Tiempos de respuesta, errores
- **Resources**: CPU, memoria, storage

### Alertas
- **High error rate**: > 5% de consultas fallidas
- **Slow responses**: > 10s tiempo promedio
- **Storage full**: > 90% capacidad
- **API limits**: Cerca de límites de OpenAI

## Extensiones Futuras

### Funcionalidades Planificadas
- **Multi-idioma**: Soporte para español, inglés, portugués
- **OCR avanzado**: Reconocimiento de documentos escaneados
- **APIs REST**: Integración con sistemas externos
- **Analytics dashboard**: Métricas y reportes avanzados

### Integraciones
- **Microsoft Office**: Plugin para Word/Excel
- **Slack/Teams**: Bot de Maily en chat corporativo
- **JIRA/Asana**: Vinculación con tickets
- **SharePoint**: Sincronización automática

## Troubleshooting

### Problemas Comunes

#### 1. **Error de API Key**
```
Error: OpenAI API key not found
```
**Solución**: Configurar `OPENAI_API_KEY` en `.env`

#### 2. **Documentos no se cargan**
```
Error: VectorStore connection failed
```
**Solución**: Verificar permisos de escritura en `data/vector_db/`

#### 3. **Respuestas de baja calidad**
```
Warning: Low confidence response
```
**Solución**: 
- Cargar más documentos relacionados
- Mejorar formulación de preguntas
- Ajustar `SIMILARITY_THRESHOLD`

#### 4. **Performance lenta**
```
Response time > 10s
```
**Solución**:
- Reducir `MAX_RESULTS`
- Migrar a Pinecone
- Optimizar chunks con `CHUNK_SIZE`

### Debug Mode
```bash
# Habilitar logs detallados
export LOG_LEVEL=DEBUG

# Ejecutar con profiling
python -m cProfile app.py
```

## Testing Strategy

### Unit Tests
- **Coverage**: > 90% código crítico
- **Frameworks**: pytest, unittest
- **Mocking**: APIs externas (OpenAI, Pinecone)

### Integration Tests
- **End-to-end**: Flujos completos de usuario
- **Performance**: Tests de carga y stress
- **Security**: Penetration testing

### Quality Gates
- **Code review**: Obligatorio para PRs
- **Static analysis**: flake8, black, mypy
- **Security scan**: bandit, safety

## Documentación Adicional

- **[API.md](API.md)**: Documentación de APIs
- **[DEPLOYMENT.md](DEPLOYMENT.md)**: Guía de deployment
- **[CONTRIBUTING.md](../CONTRIBUTING.md)**: Guía para contribuidores
- **[SECURITY.md](../SECURITY.md)**: Políticas de seguridad
