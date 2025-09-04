# 📖 API Documentation - Maily

## Overview

Maily provides both internal APIs for the Streamlit application and future REST APIs for external integrations. This document covers the current internal API structure and planned REST endpoints.

## Current Internal APIs

### Chat Engine API

#### `MailyChatEngine.chat(user_message: str) -> Dict`

Process user messages and generate responses.

**Parameters:**
- `user_message` (str): User's input message

**Returns:**
```python
{
    'response': str,           # Generated response
    'type': str,              # Response type ('rag_response', 'general_chat', etc.)
    'sources': List[Dict],    # Source documents (if applicable)
    'metadata': Dict          # Additional metadata (confidence, processing_time, etc.)
}
```

**Example:**
```python
response = chat_engine.chat("¿Cuál es la política de calidad?")
print(response['response'])
for source in response['sources']:
    print(f"Source: {source['filename']} (similarity: {source['similarity']})")
```

#### Special Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/help` | Show help information | `/help` |
| `/stats` | System statistics | `/stats` |
| `/buscar [terms]` | Search documents | `/buscar política calidad` |
| `/documentos` | List loaded documents | `/documentos` |
| `/clear` | Clear conversation | `/clear` |

### Document Generator API

#### `InteractiveDocumentGenerator.start_generation() -> Dict`

Initialize interactive document generation process.

**Returns:**
```python
{
    'question': str,          # Current question
    'step': int,             # Current step number
    'total_steps': int,      # Total steps
    'step_name': str,        # Step identifier
    'type': str             # Input type expected
}
```

#### `InteractiveDocumentGenerator.process_user_input(user_input: str) -> Dict`

Process user input in generation flow.

**Parameters:**
- `user_input` (str): User's response to current question

**Returns:**
```python
# Next question
{
    'question': str,
    'step': int,
    'total_steps': int,
    'step_name': str,
    'type': str
}

# Or final document
{
    'type': 'document_generated',
    'document': GeneratedDocument,
    'message': str,
    'file_path': str
}
```

#### Document Types Available

```python
DOCUMENT_TYPES = {
    'politica': {
        'name': 'Política Corporativa',
        'sections': ['Propósito', 'Alcance', 'Política', 'Responsabilidades']
    },
    'procedimiento': {
        'name': 'Procedimiento Operativo',
        'sections': ['Objetivo', 'Alcance', 'Procedimiento', 'Registros']
    },
    'reporte_auditoria': {
        'name': 'Reporte de Auditoría',
        'sections': ['Resumen', 'Objetivo', 'Hallazgos', 'Recomendaciones']
    }
}
```

### RAG Module APIs

#### `DocumentProcessor.process_file(file_path: str) -> Tuple[str, DocumentMetadata]`

Process and extract text from documents.

**Parameters:**
- `file_path` (str): Path to document file

**Returns:**
- `content` (str): Extracted text content
- `metadata` (DocumentMetadata): Document metadata

**Supported Formats:**
- PDF (.pdf)
- Word Documents (.docx) 
- Text Files (.txt)
- CSV Files (.csv)

#### `VectorStoreManager.search(query: str, k: int, threshold: float) -> List[Dict]`

Semantic search in document collection.

**Parameters:**
- `query` (str): Search query
- `k` (int): Maximum number of results
- `threshold` (float): Minimum similarity threshold

**Returns:**
```python
[
    {
        'text': str,              # Document chunk text
        'metadata': Dict,         # Document metadata
        'similarity': float,      # Similarity score (0-1)
        'rank': int              # Result ranking
    }
]
```

### File Management APIs

#### `FileManager.save_uploaded_file(file_data, filename: str, subfolder: str) -> str`

Save uploaded file securely.

**Parameters:**
- `file_data`: File data (bytes or file-like object)
- `filename` (str): Original filename
- `subfolder` (str, optional): Subfolder for organization

**Returns:**
- `file_path` (str): Path to saved file

#### `FileManager.list_files(subfolder: str, pattern: str) -> List[Dict]`

List files in directory.

**Parameters:**
- `subfolder` (str, optional): Specific subfolder
- `pattern` (str, optional): Search pattern

**Returns:**
```python
[
    {
        'name': str,           # Filename
        'path': str,          # Full path
        'size_bytes': int,    # File size
        'extension': str,     # File extension
        'modified': float,    # Modification timestamp
        'mime_type': str     # MIME type
    }
]
```

## Planned REST API (Future)

### Authentication

All API endpoints will require authentication via API key:

```http
Authorization: Bearer your-api-key-here
```

### Base URL

```
https://your-domain.com/api/v1
```

### Endpoints

#### Chat Endpoints

##### POST /chat/query

Send a query to Maily and get response.

**Request:**
```json
{
    "message": "¿Cuál es la política de seguridad?",
    "session_id": "optional-session-id",
    "include_sources": true,
    "max_results": 10
}
```

**Response:**
```json
{
    "response": "La política de seguridad establece...",
    "type": "rag_response",
    "sources": [
        {
            "filename": "politica_seguridad.pdf",
            "similarity": 0.92,
            "preview": "La política de seguridad..."
        }
    ],
    "metadata": {
        "confidence": 0.89,
        "processing_time": 1.2,
        "session_id": "sess_123456"
    }
}
```

##### GET /chat/sessions/{session_id}/history

Get conversation history for a session.

**Response:**
```json
{
    "session_id": "sess_123456",
    "messages": [
        {
            "role": "user",
            "content": "¿Cuál es la política de calidad?",
            "timestamp": "2024-01-15T10:30:00Z"
        },
        {
            "role": "assistant", 
            "content": "La política de calidad...",
            "timestamp": "2024-01-15T10:30:02Z"
        }
    ],
    "created_at": "2024-01-15T10:30:00Z",
    "last_activity": "2024-01-15T10:30:02Z"
}
```

##### DELETE /chat/sessions/{session_id}

Clear conversation history.

**Response:**
```json
{
    "message": "Session cleared successfully",
    "session_id": "sess_123456"
}
```

#### Document Management

##### POST /documents/upload

Upload documents for processing.

**Request:** (multipart/form-data)
```
files: [file1.pdf, file2.docx]
subfolder: "policies" (optional)
```

**Response:**
```json
{
    "uploaded_files": [
        {
            "filename": "policy.pdf",
            "path": "/data/documents/policy.pdf",
            "size_bytes": 1024000,
            "status": "processed"
        }
    ],
    "processed_documents": 2,
    "total_chunks": 45,
    "processing_time": 12.5
}
```

##### GET /documents

List uploaded documents.

**Parameters:**
- `subfolder` (optional): Filter by subfolder
- `pattern` (optional): Search pattern
- `limit` (optional): Limit results (default: 50)
- `offset` (optional): Pagination offset (default: 0)

**Response:**
```json
{
    "documents": [
        {
            "filename": "policy.pdf",
            "size_mb": 1.2,
            "upload_date": "2024-01-15T10:30:00Z",
            "chunks": 15,
            "file_type": ".pdf"
        }
    ],
    "total": 25,
    "limit": 50,
    "offset": 0
}
```

##### DELETE /documents/{document_id}

Delete a document and its chunks.

**Response:**
```json
{
    "message": "Document deleted successfully",
    "document_id": "doc_123456",
    "chunks_removed": 15
}
```

#### Document Generation

##### POST /generate/start

Start interactive document generation.

**Request:**
```json
{
    "session_id": "gen_123456"
}
```

**Response:**
```json
{
    "session_id": "gen_123456",
    "question": "¿Qué tipo de documento deseas generar?",
    "step": 1,
    "total_steps": 8,
    "options": ["politica", "procedimiento", "reporte_auditoria"]
}
```

##### POST /generate/continue

Continue document generation process.

**Request:**
```json
{
    "session_id": "gen_123456",
    "answer": "procedimiento"
}
```

**Response:**
```json
{
    "session_id": "gen_123456",
    "question": "¿Cuál será el título del procedimiento?",
    "step": 2,
    "total_steps": 8
}
```

##### GET /generate/{session_id}/document

Get generated document.

**Response:**
```json
{
    "document": {
        "title": "Procedimiento de Auditoría",
        "type": "procedimiento",
        "content": "# PROCEDIMIENTO DE AUDITORÍA...",
        "word_count": 1250,
        "generated_at": "2024-01-15T10:45:00Z"
    },
    "download_url": "/api/v1/documents/download/doc_123456.docx"
}
```

#### Search

##### POST /search

Search documents with advanced filters.

**Request:**
```json
{
    "query": "política de calidad",
    "filters": {
        "file_types": [".pdf", ".docx"],
        "date_range": {
            "start": "2024-01-01",
            "end": "2024-12-31"
        },
        "min_similarity": 0.7
    },
    "limit": 20,
    "include_content": true
}
```

**Response:**
```json
{
    "results": [
        {
            "document": "politica_calidad.pdf",
            "chunk_id": "chunk_123",
            "similarity": 0.92,
            "content": "La política de calidad establece...",
            "metadata": {
                "page": 2,
                "section": "Objetivos"
            }
        }
    ],
    "total_results": 15,
    "query_time": 0.8
}
```

#### Analytics

##### GET /analytics/usage

Get usage analytics.

**Parameters:**
- `period` (optional): "day", "week", "month" (default: "day")
- `start_date` (optional): Start date (ISO format)
- `end_date` (optional): End date (ISO format)

**Response:**
```json
{
    "period": "day",
    "metrics": {
        "total_queries": 150,
        "unique_sessions": 45,
        "documents_processed": 12,
        "avg_response_time": 1.2,
        "top_queries": [
            {"query": "política de calidad", "count": 25},
            {"query": "procedimiento auditoría", "count": 18}
        ]
    },
    "date_range": {
        "start": "2024-01-15",
        "end": "2024-01-15"
    }
}
```

##### GET /analytics/documents

Get document analytics.

**Response:**
```json
{
    "document_stats": {
        "total_documents": 120,
        "total_chunks": 3500,
        "storage_used_mb": 450,
        "by_type": {
            ".pdf": 80,
            ".docx": 35,
            ".txt": 5
        },
        "most_referenced": [
            {"document": "manual_calidad.pdf", "queries": 45},
            {"document": "politica_rrhh.docx", "queries": 32}
        ]
    }
}
```

#### System

##### GET /system/health

Health check endpoint.

**Response:**
```json
{
    "status": "healthy",
    "version": "1.0.0",
    "checks": {
        "database": "ok",
        "vector_store": "ok",
        "llm_service": "ok"
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

##### GET /system/stats

Get system statistics.

**Response:**
```json
{
    "system": {
        "total_documents": 120,
        "active_sessions": 8,
        "vector_store_backend": "pinecone",
        "uptime": "5 days, 2 hours",
        "memory_usage": "1.2GB",
        "disk_usage": "450MB"
    },
    "performance": {
        "avg_query_time": 1.2,
        "queries_per_minute": 15,
        "success_rate": 0.98
    }
}
```

## Error Handling

### Standard Error Response

```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Invalid input provided",
        "details": {
            "field": "message",
            "reason": "Message cannot be empty"
        }
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_123456"
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Invalid request parameters |
| `UNAUTHORIZED` | 401 | Invalid or missing API key |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `RATE_LIMIT` | 429 | Rate limit exceeded |
| `SERVER_ERROR` | 500 | Internal server error |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable |

## Rate Limits

| Endpoint | Limit | Window |
|----------|-------|---------|
| `/chat/query` | 100 requests | 1 minute |
| `/documents/upload` | 10 requests | 1 minute |
| `/generate/*` | 5 requests | 1 minute |
| `/search` | 50 requests | 1 minute |
| Other endpoints | 200 requests | 1 minute |

## Data Models

### DocumentMetadata
```python
@dataclass
class DocumentMetadata:
    filename: str
    file_path: str
    file_type: str
    size_bytes: int
    hash: str
    upload_date: datetime
    processed_date: Optional[datetime]
    page_count: Optional[int]
    word_count: Optional[int]
```

### GeneratedDocument
```python
@dataclass
class GeneratedDocument:
    content: str
    title: str
    doc_type: str
    metadata: Dict
    file_path: Optional[str]
```

### ChatMessage
```python
@dataclass
class ChatMessage:
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime
    metadata: Dict
```

## SDK Examples

### Python SDK (Future)

```python
from maily_client import MailyClient

# Initialize client
client = MailyClient(api_key="your-api-key", base_url="https://api.maily.com/v1")

# Query documents
response = client.chat.query("¿Cuál es la política de calidad?")
print(response.message)

# Upload document
with open("policy.pdf", "rb") as f:
    result = client.documents.upload(f, subfolder="policies")
print(f"Uploaded: {result.filename}")

# Generate document
generator = client.generate.start()
generator.answer("procedimiento")
generator.answer("Proceso de Auditoría Interna")
document = generator.complete()
```

### JavaScript SDK (Future)

```javascript
import { MailyClient } from '@maily/client';

const client = new MailyClient({
    apiKey: 'your-api-key',
    baseUrl: 'https://api.maily.com/v1'
});

// Query documents
const response = await client.chat.query({
    message: '¿Cuál es la política de calidad?',
    includeSource: true
});

console.log(response.message);

// Upload document
const file = new File([...], 'policy.pdf');
const result = await client.documents.upload(file);
console.log(`Uploaded: ${result.filename}`);
```

## Webhooks (Future)

### Document Processing Webhook

**Event:** `document.processed`

**Payload:**
```json
{
    "event": "document.processed",
    "data": {
        "document_id": "doc_123456",
        "filename": "policy.pdf",
        "status": "completed",
        "chunks_created": 15,
        "processing_time": 12.5
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

### Generation Complete Webhook

**Event:** `generation.completed`

**Payload:**
```json
{
    "event": "generation.completed",
    "data": {
        "session_id": "gen_123456",
        "document": {
            "title": "Procedimiento de Auditoría",
            "type": "procedimiento",
            "word_count": 1250
        },
        "download_url": "/api/v1/documents/download/doc_123456.docx"
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

## Versioning

The API uses semantic versioning:
- **v1.0.0**: Initial release
- **v1.1.0**: Minor features, backward compatible
- **v2.0.0**: Breaking changes

Version is specified in the URL: `/api/v1/`

## Support

- **Documentation**: https://docs.maily.com
- **Issues**: GitHub Issues
- **API Status**: https://status.maily.com

---

*API Documentation - Last updated: August 2025*
