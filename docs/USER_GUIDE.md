
# End-User Guide

## 1. Introduction

The AI-Based Knowledge Retrieval Platform allows
users to upload documents and ask questions using
natural language.

The application retrieves relevant document content
and provides evidence-grounded answers.

## 2. Accessing the Application

Open the following URL in a web browser:

http://localhost:8501/

The backend, database and Ollama services must
be available.

## 3. User Registration

New users can create an account through the
registration interface.

Enter the required account details and submit
the registration form.

After successful registration, proceed to login.

## 4. User Login

Enter your registered username and password.

Select Login.

After successful authentication, the application
dashboard becomes available.

## 5. Application Navigation

| Page | Purpose |
|---|---|
| Dashboard | Application overview |
| Document Management | Upload and view documents |
| AI Chat | Ask questions and view answers |
| Analytics | Monitor query statistics |
| Settings | Available application settings |

## 6. Uploading Documents

1. Open Document Management.
2. Select a supported document.
3. Submit the upload.
4. Wait for document processing.
5. Verify the document status.

Supported formats:

- PDF
- DOCX
- TXT
- CSV

Maximum file size: 25 MB.

Documents must contain readable text.

Scanned image-only PDFs are not supported by the
current text extraction pipeline.

## 7. Document Processing Status

| Status | Meaning |
|---|---|
| Uploaded | Document received |
| Processing | Text extraction and indexing |
| Completed | Document ready for retrieval |
| Failed | Document processing unsuccessful |

Only completed documents are available for normal
knowledge retrieval.

## 8. Asking Questions

1. Open AI Chat.
2. Select All My Documents or a specific document.
3. Configure Top K if required.
4. Enter a question.
5. Submit the question.
6. Wait for the system response.
7. Review the answer and supporting sources.

Example questions:

- What is machine learning?
- What is ChromaDB?
- Explain deep learning.
- List the database topics.

The answers depend on the content of uploaded
documents.

## 9. Understanding Source Information

A response may include:

- Source document name.
- Page number, when available.
- Similarity score.
- Supporting document evidence.
- Inline source citations.

A higher similarity score indicates stronger
semantic similarity between the query and the
retrieved content.

It does not represent answer accuracy.

## 10. Conversation Memory

The system maintains conversation history.

Users can ask follow-up questions such as:

- Explain the second topic.
- Tell me more.
- Give me an example.

The system uses recent conversation messages
to resolve contextual references.

If the question is ambiguous, the system may
request clarification.

## 11. Starting a New Conversation

Select New Chat to start an independent conversation.

Previous conversation context is not automatically
carried into the new conversation.

## 12. Viewing Previous Conversations

Select an existing conversation from the sidebar.

The application restores the saved conversation
messages.

Detailed source metadata may not be available
for every restored historical response.

## 13. Insufficient Information Responses

If relevant information is unavailable, the system
may indicate that the uploaded documents do not
contain enough verified information.

Users can:

- Rephrase the question.
- Provide additional context.
- Select a different document.
- Upload a more relevant document.

The application is designed to avoid inventing
unsupported document information.

## 14. Analytics Dashboard

Open the Analytics page to view system statistics.

### Overview

Displays query counts, response types,
similarity and evidence statistics.

### Performance

Displays retrieval and generation latency.

### Grounding

Displays verified evidence, citation compliance
and fallback measurements.

### Daily Trends

Displays query activity over selected time periods.

### Recent Activity

Displays recent query analytics records.

Users can export available recent activity
statistics as a CSV file.

## 15. Logging Out

Select Logout when finished.

The current authentication token is invalidated.

Login again to access saved documents and
conversation history.

## 16. Frequently Asked Questions

### Why is the first query slow?

The embedding model or language model may require
initial loading.

### Why does the system ask for clarification?

The question may not contain enough information
to identify the intended topic.

### Can I ask questions outside my documents?

The application may reject questions that cannot
be supported by uploaded document content.

### Can other users access my documents?

The application applies user-specific document
and conversation access controls.

### Does a similarity score of 90% mean the
answer is 90% accurate?

No. Similarity measures semantic relatedness,
not factual answer accuracy.

### Can the system make mistakes?

Yes. Evidence verification reduces unsupported
output but does not guarantee complete or
semantically correct answers.

## 17. Recommended Usage

- Upload relevant, readable documents.
- Ask clear and specific questions.
- Review supporting source information.
- Verify important answers against original documents.
- Avoid uploading confidential documents without
  appropriate authorization.
- Log out after using shared computers.
