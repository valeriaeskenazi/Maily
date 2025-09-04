# 🤖 Maily - Asistente Regulatorio con IA

**La primera asistente especializada en asuntos regulatorios**

Maily es un sistema inteligente que combina RAG (Retrieval Augmented Generation) con generación automática de documentos para ayudar a equipos regulatorios a gestionar normativas, políticas y procedimientos de manera eficiente.

## 🎯 Funcionalidades Principales

### 1. **Chatbot con RAG Avanzado**
- 📚 Conecta con todos los documentos de la empresa
- 🔍 Búsqueda semántica inteligente en políticas, normativas y procedimientos
- 💬 Responde preguntas como:
  - *"¿Dónde está la versión más actualizada del procedimiento X?"*
  - *"¿Qué requisitos regulatorios aplican para este producto?"*
  - *"¿Cuándo vence la certificación Y?"*

### 2. **Generación Inteligente de Documentos**
- 📝 Crea documentos regulatorios con formato predefinido
- 🎨 Mantiene consistencia en fuentes, encabezados, referencias
- 🔄 Proceso interactivo y colaborativo
- 📊 Soporte para tablas, imágenes y referencias cruzadas

## 🛠 Tecnologías

- **Backend**: FastAPI + Python 3.11+
- **Frontend**: Streamlit (MVP) → React (Producción)
- **RAG Engine**: LangChain + OpenAI
- **Vector DB**: Chroma (Local) → Pinecone (Producción)
- **Documents**: PDF, DOCX, TXT parsing
- **Database**: PostgreSQL

## 🚀 Inicio Rápido

```bash
# 1. Clonar repositorio
git clone https://github.com/valeriaeskenazi/Maily.git
cd MAILY

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus API keys

# 5. Ejecutar aplicación
streamlit run app.py
```

## 📁 Estructura del Proyecto

```
MAILY/
├── README.md
├── requirements.txt
├── .env.example
├── app.py                 # Aplicación principal Streamlit
├── config/
│   ├── settings.py        # Configuraciones
│   └── prompts.py         # Templates de prompts
├── src/
│   ├── rag/
│   │   ├── document_processor.py
│   │   ├── vector_store.py
│   │   └── retriever.py
│   ├── llm/
│   │   ├── chat_engine.py
│   │   └── document_generator.py
│   └── utils/
│       ├── file_handlers.py
│       └── validators.py
├── data/
│   ├── documents/         # Documentos fuente
│   ├── templates/         # Plantillas de documentos
│   └── vector_db/         # Base de datos vectorial
├── tests/
└── docs/
    ├── ARCHITECTURE.md
    ├── API.md
    └── DEPLOYMENT.md
```

## 🔧 Configuración

### Variables de Entorno
```env
OPENAI_API_KEY=tu-api-key-aqui
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### Documentos Soportados
- **PDF**: Extracción con OCR
- **DOCX**: Preservación de formato
- **TXT**: Procesamiento básico
- **CSV**: Para datos tabulares

## 🎮 Uso

### 1. Cargar Documentos
```python
# Subir documentos desde la interfaz
# o usar la API programáticamente
```

### 2. Consultas RAG
```
"¿Cuáles son los requisitos para el producto X?"
"Muéstrame el procedimiento de auditoría más reciente"
"¿Qué normativas han cambiado este mes?"
```

### 3. Generar Documentos
```
1. Definir tipo de documento
2. Proporcionar contexto y detalles
3. Revisar borrador generado
4. Exportar en formato deseado
```

## 🔒 Seguridad y Compliance

- ✅ Encriptación de documentos sensibles
- ✅ Logs de auditoría completos
- ✅ Control de acceso por roles
- ✅ Versionado de documentos
- ✅ Backup automático

## 🚧 Roadmap

### Fase 1: MVP (4-6 semanas)
- [x] Estructura base del proyecto
- [ ] RAG básico con Chroma
- [ ] Interface Streamlit
- [ ] Generación de documentos simple

### Fase 2: Producción (8-12 semanas)
- [ ] Migración a Pinecone
- [ ] Interface React
- [ ] Sistema de usuarios
- [ ] API REST completa

### Fase 3: Avanzado (12+ semanas)
- [ ] OCR avanzado
- [ ] Integración con sistemas externos
- [ ] Analytics y reportes
- [ ] Mobile app

## 🤝 Contribución

1. Fork del proyecto
2. Crear feature branch (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agrega nueva funcionalidad'`)
4. Push al branch (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.

## 📞 Soporte

- 📧 Email: soporte@maily.ai
- 📚 Documentación: [docs/](docs/)
- 🐛 Issues: GitHub Issues

---

**Maily** - *Transformando la gestión regulatoria con Inteligencia Artificial* 🚀
