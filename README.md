
# AI-Based Knowledge Retrieval Platform with Query Resolution System
## Live Application

The AI-Based Knowledge Retrieval Platform is deployed and publicly accessible.

- **Live Demo:** https://ai-knowledge-retrieval-platform.streamlit.app/
- **Backend API:** https://ai-knowledge-retrieval-platform-nsd0.onrender.com/
- **Source Code:** https://github.com/rahulrao6610/AI-Knowledge-Retrieval-Platform

## Video Demonstration
[Infosys Project Demonstration.webm](https://github.com/user-attachments/assets/701383ba-046f-4e81-abf6-56a1d57be955)

### Cloud Deployment

The application uses Streamlit Community Cloud for the frontend, Render for the Django REST backend, Neon PostgreSQL with pgvector for persistent knowledge storage, FastEmbed with ONNX Runtime for semantic embeddings, and Google Gemini for document-grounded AI responses.

The cloud deployment operates independently of the local development machine and uses free-tier cloud infrastructure, subject to provider usage limits.
## Project Overview

The AI-Based Knowledge Retrieval Platform with Query Resolution
System is an intelligent document-based question-answering
application developed as part of the Infosys Springboard
Virtual Internship 7.0.

The platform enables users to upload documents, ask questions
in natural language, retrieve relevant information and receive
evidence-grounded responses with source citations.

The system uses Retrieval-Augmented Generation (RAG),
semantic search, a local Large Language Model and multiple
specialized AI components to improve query resolution.

## Problem Statement

Traditional document search systems primarily depend on
keyword matching, making it difficult to retrieve relevant
information from large collections of unstructured documents.

Users often need to manually search multiple documents
to find answers to their questions.

This project addresses the problem through semantic retrieval,
contextual query understanding, conversation memory and
evidence-grounded answer generation.

## Project Objectives

- Develop an intelligent document retrieval platform.
- Support natural language question answering.
- Retrieve information using semantic similarity.
- Understand contextual and follow-up questions.
- Request clarification for ambiguous queries.
- Reduce unsupported AI-generated information.
- Provide document sources and citations.
- Maintain secure user-specific document access.
- Monitor system performance through analytics.

## Key Features

### Authentication and Authorization

- User registration and login.
- Token-based authentication.
- Protected REST API endpoints.
- User-specific document access.
- Conversation isolation.
- Logout and token invalidation.

### Document Management

- PDF, DOCX, TXT and CSV support.
- Maximum upload size of 25 MB.
- Document content validation.
- Automatic text extraction.
- Document chunking.
- Embedding generation.
- Vector indexing.
- Document processing status tracking.

### Intelligent Knowledge Retrieval

- Semantic search using sentence embeddings.
- ChromaDB vector database.
- Cosine similarity-based retrieval.
- Configurable Top-K retrieval.
- Similarity threshold filtering.
- Duplicate content filtering.
- User-specific and document-specific retrieval.

### Multi-Agent Query Resolution

- Query Understanding Agent.
- Clarification Agent.
- Query Resolver.
- Retrieval Agent.
- Response Generator.
- Grounding Validator.

### Conversation Memory

- Persistent conversation history.
- Contextual follow-up questions.
- Ordinal topic references.
- Clarification reply handling.
- Independent conversation sessions.
- Recent six-message context window.

### Grounded Answer Generation

- Local Qwen language model.
- Document-supported evidence selection.
- Exact quotation verification.
- Source citation validation.
- Deterministic evidence fallback.
- Insufficient-information responses.

### Analytics Dashboard

- Total query statistics.
- Response type distribution.
- Retrieval similarity measurements.
- Response latency measurements.
- Grounding statistics.
- Citation compliance.
- Daily query trends.
- Recent activity.
- CSV export.

## Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | Django |
| REST API | Django REST Framework |
| Relational Database | PostgreSQL |
| Vector Database | ChromaDB |
| Embedding Model | all-MiniLM-L6-v2 |
| Large Language Model | Qwen2.5:1.5b |
| LLM Runtime | Ollama |
| PDF Processing | PyMuPDF |
| DOCX Processing | python-docx |
| Data Processing | Pandas |
| Visualization | Altair |
| Authentication | DRF Token Authentication |
| Development Environment | Visual Studio Code |

## System Architecture

```mermaid
flowchart TD
    A[End User] --> B[Streamlit Frontend]
    B --> C[Django REST API]
    C --> D[Authentication and Authorization]
    D --> E[Query Understanding Agent]
    E --> F{Clarification Required?}
    F -->|Yes| G[Clarification Response]
    F -->|No| H[Query Resolver]
    H --> I[Retrieval Agent]
    I --> J[MiniLM Embedding Model]
    J --> K[ChromaDB]
    K --> I
    I --> L[Response Generator]
    L --> M[Qwen via Ollama]
    M --> N[Grounding Validator]
    N --> O[Grounded Response]
    G --> P[Conversation Storage]
    O --> P
    P --> Q[PostgreSQL]
    P --> R[Analytics Engine]
    P --> B
    R --> Q
```

## Document Processing Workflow

1. User uploads a supported document.
2. The backend validates the file.
3. Text is extracted from the document.
4. Extracted text is divided into chunks.
5. MiniLM generates vector embeddings.
6. Embeddings and metadata are stored in ChromaDB.
7. Document and chunk records are stored in PostgreSQL.
8. Document processing status is updated.

## Query Resolution Workflow

1. User submits a natural language query.
2. The backend validates the request.
3. Recent conversation history is loaded.
4. The Query Understanding Agent identifies intent.
5. The Clarification Agent checks for ambiguity.
6. Contextual queries are converted into standalone queries.
7. Query embeddings are generated.
8. Relevant document chunks are retrieved.
9. The response generator selects supporting evidence.
10. The grounding validator verifies quotations.
11. The response is returned with source citations.
12. Conversation and analytics records are saved.

## Project Structure

```text
AI_KNOWLEDGE_PLATFORM/
|
|-- backend/
|   |-- accounts/
|   |-- agents/
|   |   |-- services/
|   |   |-- views.py
|   |   |-- urls.py
|   |
|   |-- analytics/
|   |   |-- services/
|   |   |-- models.py
|   |   |-- views.py
|   |   |-- urls.py
|   |
|   |-- conversations/
|   |   |-- services/
|   |   |-- models.py
|   |   |-- serializers.py
|   |   |-- views.py
|   |
|   |-- documents/
|   |   |-- services/
|   |   |-- models.py
|   |   |-- serializers.py
|   |   |-- views.py
|   |
|   |-- evaluation/
|   |   |-- retrieval_dataset.py
|   |   |-- retrieval_evaluator.py
|   |   |-- run_baseline.py
|   |   |-- threshold_optimizer.py
|   |   |-- evaluation_report.py
|   |   |-- answer_dataset.py
|   |   |-- answer_evaluator.py
|   |   |-- grounding_evaluator.py
|   |   |-- hallucination_evaluator.py
|   |   |-- answer_quality_report.py
|   |   |-- memory_evaluator.py
|   |   |-- performance_evaluator.py
|   |   |-- reports/
|   |
|   |-- config/
|   |-- manage.py
|
|-- frontend/
|   |-- app.py
|   |-- analytics_dashboard.py
|
|-- vector_store/
|-- media/
|-- requirements.txt
|-- README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- Ollama
- Visual Studio Code or another Python IDE
- Approximately 8 GB RAM for the local prototype

### Create a Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Install Dependencies

```powershell
pip install -r requirements.txt
```

### Configure PostgreSQL

Create a PostgreSQL database named:

```text
knowledge_platform
```

Configure the database connection according to the Django
settings and local environment configuration.

Do not commit database passwords or secret keys to GitHub.

### Install the Language Model

```powershell
ollama pull qwen2.5:1.5b
```

Start Ollama if it is not already running:

```powershell
ollama serve
```

### Apply Database Migrations

```powershell
cd backend
python manage.py migrate
python manage.py check
```

### Start the Backend

```powershell
python manage.py runserver
```

Backend URL:

http://127.0.0.1:8000/

### Start the Frontend

Open a separate terminal, activate the virtual environment
and navigate to the frontend directory.

```powershell
cd frontend
streamlit run app.py
```

Frontend URL:

http://localhost:8501/

## REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health/ | Backend health check |
| POST | /api/auth/register/ | Register user |
| POST | /api/auth/login/ | User login |
| POST | /api/auth/logout/ | User logout |
| GET | /api/documents/ | List user documents |
| POST | /api/documents/ | Upload document |
| POST | /api/documents/retrieve/ | Retrieve relevant chunks |
| POST | /api/agents/ask/ | Resolve user query |
| GET | /api/conversations/ | List conversations |
| POST | /api/conversations/ | Create conversation |
| GET | /api/conversations/{id}/ | Conversation history |
| POST | /api/conversations/{id}/messages/ | Add user message |
| GET | /api/analytics/summary/ | Analytics overview |
| GET | /api/analytics/performance/ | Performance metrics |
| GET | /api/analytics/grounding/ | Grounding metrics |
| GET | /api/analytics/trends/ | Daily trends |
| GET | /api/analytics/recent/ | Recent activity |

Protected endpoints require the following authorization header:

```text
Authorization: Token YOUR_TOKEN
```

## Example Query Request

```json
{
    "query": "What is machine learning?",
    "top_k": 5
}
```

Endpoint:

```text
POST /api/agents/ask/
```

The response contains the generated answer, retrieved sources,
conversation ID, query intent, grounding diagnostics and
performance measurements.

## Evaluation Methodology

### Retrieval Evaluation

- 50 manually labelled retrieval queries.
- 30 development queries.
- 20 held-out test queries.
- Precision.
- Recall.
- F1-score.
- Mean Reciprocal Rank.
- Hit rate.
- Unanswerable query rejection.
- Similarity threshold evaluation.

### Answer Quality Evaluation

- 40 answer evaluation cases.
- Expected fact coverage.
- Evidence coverage.
- Citation compliance.
- Manual semantic correctness.
- Answer relevance and completeness.
- Hallucination evaluation.
- Prompt injection resistance.

### Conversation Memory Evaluation

- Conversation continuity.
- Clarification handling.
- Contextual query resolution.
- Topic switching.
- Conversation isolation.
- History persistence.

### Performance Evaluation

- Retrieval latency.
- Generation latency.
- Overall API latency.
- Average response time.
- Median response time.
- P95 latency.

### Functional Regression Testing

The final 41-item application checklist was marked as passed
during developer testing.

This represents functional checklist completion rather than
general AI answer accuracy.

## Observed Performance

Five of the slowest requests from the sequential benchmark
were inspected.

| Metric | Observed Value |
|---|---|
| Average retrieval latency | Approximately 78 ms |
| Average generation latency | Approximately 4.39 seconds |
| Average API latency | Approximately 4.49 seconds |
| Maximum observed latency | Approximately 5.57 seconds |

Answer generation was the dominant latency contributor
among these five requests.

These values do not represent the complete benchmark average.

## Security Features

- Token-based API authentication.
- User-specific document filtering.
- Conversation ownership validation.
- File type and size validation.
- File content validation.
- Input validation.
- Private media access protection.
- Sanitized processing errors.
- Failed ingestion cleanup.
- Evidence and citation verification.

## Current Limitations

- The local language model has limited reasoning capacity.
- Response quality depends on uploaded document content.
- Scanned PDFs without extractable text require OCR support.
- The contextual memory window is limited to six messages.
- Exact evidence verification does not guarantee semantic
  correctness or complete answers.
- CPU-based language model generation increases latency.
- Prompt injection testing covers a limited set of cases.
- Production-scale concurrent load testing is pending.
- Final semantic accuracy requires completed manual review.

## Applications

- Educational knowledge assistants.
- Enterprise document search.
- Employee knowledge management.
- Customer support knowledge bases.
- Research document retrieval.
- Policy and procedure assistants.
- Internal organizational knowledge platforms.

## Future Enhancements

- Hybrid keyword and semantic retrieval.
- Cross-encoder reranking.
- OCR for scanned documents.
- Multilingual document retrieval.
- Advanced conversation summarization.
- Improved semantic grounding.
- Role-based access control.
- Asynchronous document processing.
- Cloud deployment.
- Concurrent load testing.

## Conclusion

The AI-Based Knowledge Retrieval Platform demonstrates
the integration of semantic search, Retrieval-Augmented
Generation, local language models, contextual query
resolution and secure document management.

The platform provides a foundation for intelligent
knowledge retrieval applications while emphasizing
document-supported answers, user isolation and
system performance monitoring.

## Acknowledgement

Developed as part of the Infosys Springboard Virtual
Internship 7.0.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for more details.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
