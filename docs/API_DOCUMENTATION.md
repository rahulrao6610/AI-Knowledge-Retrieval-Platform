
# REST API Documentation

## 1. Overview

The backend exposes REST APIs using Django REST Framework.

Base URL:

http://127.0.0.1:8000/api/

The API supports authentication, document management,
knowledge retrieval, query resolution, conversation
management and analytics.

## 2. Authentication

Protected endpoints require token authentication.

Request header:

Authorization: Token YOUR_TOKEN

For JSON requests:

Content-Type: application/json

Document uploads use multipart/form-data.

Never expose actual authentication tokens in public
documentation or source code.

## 3. HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid request |
| 401 | Authentication required or invalid credentials |
| 403 | Permission denied, where applicable |
| 404 | Resource unavailable or not found |
| 422 | Document processing failed |
| 500 | Internal server error |
| 503 | AI service temporarily unavailable |

## 4. Health Check API

Method: GET

Endpoint: /api/health/

Purpose:

Check whether the Django backend is available.

Authentication: Not required.

## 5. Authentication APIs

### 5.1 User Registration

Method: POST

Endpoint: /api/auth/register/

Purpose:

Create a new user account.

Authentication: Not required.

Successful registration status: 201.

### 5.2 User Login

Method: POST

Endpoint: /api/auth/login/

Authentication: Not required.

Example request:

```json
{
    "username": "demo_user",
    "password": "YOUR_PASSWORD"
}
```

Successful login status: 200.

The successful response contains authentication
information, including the token used for protected APIs.

Invalid credentials return HTTP 401.

### 5.3 User Logout

Method: POST

Endpoint: /api/auth/logout/

Authentication: Required.

Purpose:

Invalidate the authentication token and terminate
the authenticated session.

Successful status: 200.

## 6. Document Management APIs

### 6.1 List Documents

Method: GET

Endpoint: /api/documents/

Authentication: Required.

Purpose:

Return documents belonging to the authenticated user.

Successful status: 200.

### 6.2 Upload Document

Method: POST

Endpoint: /api/documents/

Authentication: Required.

Content-Type: multipart/form-data

Supported file formats:

- PDF
- DOCX
- TXT
- CSV

Maximum file size: 25 MB.

The backend validates the uploaded document, extracts
text, creates chunks and stores embeddings.

Response status codes:

- 201: Document uploaded and indexed.
- 400: Invalid upload.
- 422: Document processing failed.

### 6.3 Retrieve Relevant Chunks

Method: POST

Endpoint: /api/documents/retrieve/

Authentication: Required.

Example request:

```json
{
    "query": "What is machine learning?",
    "top_k": 5
}
```

Optional document-specific request:

```json
{
    "query": "What topics are covered under Databases?",
    "top_k": 5,
    "document_id": "DOCUMENT_UUID"
}
```

Input validation:

- Query must be a non-empty string.
- Maximum query length: 1500 characters.
- Top K must be between 1 and 10.
- Document ID must reference an authorized,
  completed document.

Successful retrieval returns relevant chunks and
associated similarity scores.

No relevant chunks may produce a successful response
with an empty result collection.

## 7. AI Query Resolution API

Method: POST

Endpoint: /api/agents/ask/

Authentication: Required.

### 7.1 Independent Query

```json
{
    "query": "What is ChromaDB?",
    "top_k": 5
}
```

### 7.2 Contextual Query

```json
{
    "query": "Explain the second topic",
    "top_k": 5,
    "conversation_id": "CONVERSATION_UUID"
}
```

### 7.3 Document-Specific Query

```json
{
    "query": "List the database topics",
    "top_k": 5,
    "document_id": "DOCUMENT_UUID",
    "conversation_id": "CONVERSATION_UUID"
}
```

The conversation ID is optional when starting a
new conversation.

The document ID is optional when searching all
authorized completed documents.

### 7.4 Response Fields

| Field | Description |
|---|---|
| status | Request processing status |
| conversation_id | Conversation identifier |
| document_id | Selected document identifier |
| query | Original user query |
| resolved_query | Contextually resolved query |
| answer | Generated or extractive response |
| sources | Retrieved source information |
| retrieved_chunks | Number of retrieved chunks |
| memory_messages_used | Number of context messages |
| intent | Identified query intent |
| response_type | Response classification |
| requires_clarification | Clarification indicator |
| clarification_reason | Reason for clarification |
| retrieval_diagnostics | Retrieval measurements |
| performance | Processing-stage latency |
| citation_status | Citation validation details |
| grounding_diagnostics | Evidence verification details |

### 7.5 Response Types

| Type | Description |
|---|---|
| greeting | Greeting response |
| clarification | Additional information required |
| answer | Response generated using retrieved context |
| no_results | No relevant retrieval results |

### 7.6 Performance Fields

- memory_loading_ms
- query_understanding_ms
- clarification_ms
- query_resolution_ms
- retrieval_ms
- generation_ms
- conversation_save_ms
- analytics_tracking_ms
- total_response_ms

Timing values are measured in milliseconds.

The internal total_response_ms measurement excludes
subsequent analytics tracking overhead.

## 8. Conversation APIs

### 8.1 List Conversations

Method: GET

Endpoint: /api/conversations/

Authentication: Required.

Returns conversations belonging to the current user.

### 8.2 Create Conversation

Method: POST

Endpoint: /api/conversations/

Authentication: Required.

Example request:

```json
{
    "title": "Machine Learning Discussion"
}
```

The title supports a maximum of 255 characters.

### 8.3 Retrieve Conversation History

Method: GET

Endpoint: /api/conversations/{conversation_id}/

Authentication: Required.

Returns the authorized conversation and its messages.

Unauthorized or unavailable conversation identifiers
return HTTP 404.

### 8.4 Add Conversation Message

Method: POST

Endpoint:
/api/conversations/{conversation_id}/messages/

Authentication: Required.

Example request:

```json
{
    "role": "user",
    "content": "Explain machine learning."
}
```

External requests can create user messages only.

Assistant messages are created internally by the
query resolution pipeline.

Maximum message content length: 1500 characters.

## 9. Analytics APIs

All analytics endpoints require authentication.

Analytics results are restricted to the authenticated
user.

### 9.1 Analytics Summary

Method: GET

Endpoint: /api/analytics/summary/

Returns aggregate measurements such as:

- Total queries.
- Total answers.
- Total greetings.
- Total clarifications.
- Total no-results responses.
- Average response latency.
- Average similarity.
- Evidence coverage.
- Citation compliance.

### 9.2 Performance Analytics

Method: GET

Endpoint: /api/analytics/performance/

Returns processing-stage latency statistics.

### 9.3 Grounding Analytics

Method: GET

Endpoint: /api/analytics/grounding/

Returns grounding status distributions, evidence
counts, citation statistics and fallback measurements.

### 9.4 Daily Trends

Method: GET

Endpoint: /api/analytics/trends/?days=7

Supported days range: 1 to 90.

Returns daily query activity statistics.

### 9.5 Recent Activity

Method: GET

Endpoint: /api/analytics/recent/?limit=10

Supported limit range: 1 to 100.

Returns recent query analytics records.

## 10. PowerShell API Testing

### 10.1 Configure Authorization

```powershell
$token = "YOUR_TOKEN"

$headers = @{
    Authorization = "Token $token"
}
```

### 10.2 List Documents

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/documents/" `
    -Method Get `
    -Headers $headers
```

### 10.3 Submit AI Query

```powershell
$body = @{
    query = "What is machine learning?"
    top_k = 5
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/agents/ask/" `
    -Method Post `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $body
```

### 10.4 Retrieve Analytics Summary

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/analytics/summary/" `
    -Method Get `
    -Headers $headers
```

## 11. API Security

The API implements:

- Token authentication.
- Input validation.
- Document ownership validation.
- Conversation ownership validation.
- User-specific analytics filtering.
- Sanitized internal errors.
- Token invalidation during logout.

## 12. Documentation Scope

This document describes the implemented API design.

Example UUIDs, passwords and tokens are placeholders.

Response fields may vary depending on the response
type and available diagnostics.

The documentation is not an automatically generated
OpenAPI specification.

Production deployment requires additional security,
configuration and operational review.
