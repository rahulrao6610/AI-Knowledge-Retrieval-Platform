
# System Architecture

## 1. Introduction

The AI-Based Knowledge Retrieval Platform with Query
Resolution System is a modular, document-based intelligent
question-answering application.

The system integrates semantic retrieval, natural language
processing, local language models, conversation memory,
evidence verification and performance analytics.

## 2. Architectural Design

The application follows a layered architecture consisting of:

1. Presentation Layer
2. API Layer
3. AI Processing Layer
4. Data Storage Layer
5. Analytics and Evaluation Layer

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[End User] <--> F[Streamlit Frontend]
    F <--> API[Django REST Framework]
    API --> AUTH[Authentication and Authorization]
    AUTH --> DOC[Document Management]
    AUTH --> AI[AI Query Processing]
    AUTH --> MEM[Conversation Management]
    AUTH --> AN[Analytics Dashboard API]

    DOC --> EXT[Text Extraction]
    EXT --> CH[Document Chunking]
    CH --> EMB[MiniLM Embeddings]
    EMB --> VDB[ChromaDB]

    AI --> QU[Query Understanding]
    QU --> CL[Clarification Agent]
    CL --> QR[Query Resolver]
    QR --> RET[Retrieval Agent]
    RET <--> VDB
    RET --> GEN[Response Generator]
    GEN <--> LLM[Qwen via Ollama]
    GEN --> GV[Grounding Validator]
    GV --> RES[Final Response]

    DOC --> DB[PostgreSQL]
    MEM <--> DB
    RET --> DB
    RES --> MEM
    RES --> AN
    AN --> DB
    RES --> F
```

The diagram represents logical component relationships.
Greeting, clarification and deterministic extraction
responses may bypass retrieval or language model generation.

## 4. Presentation Layer

Technology: Streamlit

The presentation layer provides the user interface.

Responsibilities:

- User registration and login.
- Authentication session management.
- Document upload.
- Document status visualization.
- Document selection.
- Natural language chat interface.
- Conversation history.
- Source citation display.
- Analytics visualization.
- Logout.

Main files:

- frontend/app.py
- frontend/analytics_dashboard.py

## 5. API Layer

Technology: Django REST Framework

The API layer connects the frontend with backend services.

Responsibilities:

- Request validation.
- Token authentication.
- Authorization.
- Document ownership verification.
- Conversation ownership verification.
- Routing requests to AI services.
- JSON response generation.
- Error handling.

The backend contains the following main applications:

| Application | Responsibility |
|---|---|
| accounts | Authentication and account management |
| documents | Document ingestion and retrieval |
| agents | Intelligent query processing |
| conversations | Persistent conversation memory |
| analytics | Query statistics and monitoring |
| evaluation | Offline system evaluation |

## 6. Document Ingestion Pipeline

```mermaid
flowchart TD
    A[Upload Document] --> B[File Validation]
    B --> C{Valid File?}
    C -->|No| D[Reject Upload]
    C -->|Yes| E[Create Document Record]
    E --> F[Extract Text]
    F --> G[Create Chunks]
    G --> H[Generate Embeddings]
    H --> I[Store Vectors in ChromaDB]
    I --> J[Update Document Status]
    J --> K[Document Ready for Retrieval]
```

### 6.1 File Validation

Supported formats:

- PDF
- DOCX
- TXT
- CSV

Maximum file size: 25 MB.

The system validates file extensions, file size and
supported content characteristics before processing.

### 6.2 Text Extraction

Different extraction libraries are used according to
the uploaded file format.

| Format | Extraction Method |
|---|---|
| PDF | PyMuPDF |
| DOCX | python-docx |
| TXT | Python text decoding |
| CSV | Pandas |

### 6.3 Document Chunking

Large documents are divided into smaller text segments.

Current ingestion configuration:

- Chunk size: 1000 characters.
- Chunk overlap: 150 characters.

Overlapping chunks help preserve information across
chunk boundaries.

### 6.4 Embedding Generation

Model: all-MiniLM-L6-v2

Embedding dimension: 384

The embedding model converts text into numerical
vectors representing semantic information.

Both document chunks and user queries are converted
into the same vector representation space.

### 6.5 Vector Storage

ChromaDB stores document embeddings and metadata.

Metadata includes:

- Document ID.
- Chunk ID.
- User ID.
- Chunk index.
- Source document.
- Page number.

PostgreSQL stores document and chunk records.

User ownership metadata is used to restrict retrieval
to authorized documents.

### 6.6 Processing Failure Handling

If document processing fails, the system attempts to
remove partially stored vectors and chunk records.

The document status is marked as failed.

Internal exception details are not exposed directly
to the end user.

PostgreSQL and ChromaDB do not share a distributed
transaction, so cleanup is implemented as a best-effort
recovery mechanism.

## 7. Multi-Agent Query Processing

The platform uses specialized software components
to perform different stages of query resolution.

These components form an orchestrated pipeline rather
than independent autonomous agents.

### 7.1 Query Understanding Agent

File:

backend/agents/services/query_understanding.py

Responsibilities:

- Normalize user queries.
- Identify query intent.
- Detect greetings.
- Detect follow-up questions.
- Identify contextual references.
- Determine whether retrieval is required.

### 7.2 Clarification Agent

File:

backend/agents/services/clarification.py

Responsibilities:

- Detect incomplete questions.
- Identify ambiguous references.
- Request additional information.
- Prevent unnecessary retrieval for unclear queries.

Example:

User: Explain it.

System: Could you specify which topic you would
like me to explain?

### 7.3 Query Resolver

File:

backend/agents/services/query_resolver.py

Responsibilities:

- Resolve references to previous topics.
- Interpret ordinal references.
- Convert contextual queries into meaningful queries.
- Use conversation history when required.

Example:

Previous response:
1. ER Model
2. Relational Model
3. SQL

User: Explain the second topic.

Resolved query: Explain the Relational Model.

### 7.4 Retrieval Agent

File:

backend/documents/services/retriever.py

Responsibilities:

- Generate query embeddings.
- Search ChromaDB.
- Apply user ownership filtering.
- Apply optional document filtering.
- Calculate similarity scores.
- Filter low-similarity results.
- Remove duplicate content.
- Return relevant document chunks.

Default backend configuration:

- Top K: 5
- Similarity threshold: 0.25
- Supported Top K range: 1 to 10

The frontend may supply a different Top K value.

### 7.5 Cosine Similarity

Cosine similarity measures the directional similarity
between two numerical vectors.

Formula:

cosine_similarity(A, B) =
(A dot B) / (norm(A) * norm(B))

The retrieval system uses cosine distance returned
by ChromaDB to derive a similarity score.

The displayed similarity score is not a probability
that an answer is correct.

### 7.6 Response Generator

File:

backend/agents/services/response_generator.py

Language model: Qwen2.5:1.5b

Runtime: Ollama

Responsibilities:

- Prepare retrieved document context.
- Filter irrelevant syllabus sections.
- Construct model prompts.
- Select supporting evidence.
- Generate structured evidence output.
- Perform deterministic topic extraction.
- Handle insufficient information.
- Apply evidence fallback when appropriate.

The system can answer certain structured syllabus
questions without invoking the language model.

### 7.7 Grounding Validator

File:

backend/agents/services/grounding_validator.py

Responsibilities:

- Validate structured model output.
- Verify source references.
- Verify extracted quotations against source passages.
- Reject unsupported quotations.
- Remove duplicate evidence.
- Construct extractive responses.
- Report grounding diagnostics.

Grounding validation confirms quotation presence
within retrieved evidence.

It does not independently establish complete semantic
correctness or relevance.

## 8. Conversation Memory

File:

backend/conversations/services/memory.py

Conversation history is stored in PostgreSQL.

The query processing pipeline loads up to six recent
messages for contextual understanding.

Responsibilities:

- Create conversation sessions.
- Store user messages.
- Store assistant messages.
- Retrieve recent context.
- Restore conversation history.
- Maintain user-specific conversation isolation.

## 9. Database Architecture

### 9.1 PostgreSQL

PostgreSQL stores structured application data.

Main entities:

- User
- Authentication Token
- Document
- DocumentChunk
- Conversation
- ConversationMessage
- QueryAnalytics

### 9.2 Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ DOCUMENT : owns
    USER ||--o{ CONVERSATION : creates
    USER ||--o{ QUERY_ANALYTICS : generates
    USER ||--o| TOKEN : authenticates
    DOCUMENT ||--o{ DOCUMENT_CHUNK : contains
    CONVERSATION ||--o{ CONVERSATION_MESSAGE : contains
    DOCUMENT o|--o{ QUERY_ANALYTICS : references
    CONVERSATION o|--o{ QUERY_ANALYTICS : references
```

This is a logical ER diagram. Legacy document records
may have nullable ownership fields.

### 9.3 ChromaDB

ChromaDB stores numerical vector embeddings and
retrieval metadata.

Document chunk identifiers connect retrieved vector
metadata with corresponding PostgreSQL records.

## 10. Analytics Architecture

The analytics engine records successful query
processing events.

Recorded measurements include:

- Query intent.
- Response type.
- Retrieved chunk count.
- Average and maximum similarity.
- Retrieval latency.
- Generation latency.
- Total backend processing latency.
- Grounding status.
- Verified evidence count.
- Citation status.
- Fallback usage.
- Memory messages used.

The analytics dashboard obtains aggregated statistics
through protected REST API endpoints.

## 11. Security Architecture

Security controls include:

- Token authentication.
- Protected API endpoints.
- User-specific document filtering.
- Conversation ownership validation.
- Document upload validation.
- Query input validation.
- Private media protection.
- Sanitized error responses.
- Token invalidation during logout.

These controls have been tested during development,
but do not constitute a complete production security audit.

## 12. Evaluation Architecture

The evaluation module measures:

- Retrieval effectiveness.
- Answer quality.
- Evidence coverage.
- Citation compliance.
- Hallucination-related indicators.
- Conversation memory behavior.
- API processing latency.
- Functional regression behavior.

Evaluation reports are generated locally.

Manual review is required to establish semantic answer
accuracy and unsupported-claim rates.

## 13. Deployment Architecture

Current deployment environment:

- Windows development machine.
- Python virtual environment.
- Local Streamlit application.
- Local Django backend.
- Local PostgreSQL database.
- Persistent ChromaDB storage.
- Local Ollama service.

Default service ports:

| Service | Port |
|---|---|
| Streamlit | 8501 |
| Django | 8000 |
| PostgreSQL | 5432 |
| Ollama | 11434 |

The current architecture is designed for local
development and project demonstration.

## 14. Conclusion

The layered and modular architecture separates user
interaction, document processing, semantic retrieval,
answer generation, conversation memory and analytics.

This separation supports maintainability, testing
and future system enhancements.
