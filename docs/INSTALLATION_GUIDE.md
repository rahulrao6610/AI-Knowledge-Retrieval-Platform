
# Installation and Configuration Guide

## 1. System Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows 10/11 |
| RAM | 8 GB for the local prototype |
| Processor | 64-bit CPU |
| GPU | Optional |
| Python | 3.12 |
| Database | PostgreSQL |
| LLM Runtime | Ollama |
| IDE | Visual Studio Code |

An internet connection is required for the initial
dependency installation and model downloads.

## 2. Required Software

Install the following software:

- Python
- PostgreSQL
- Ollama
- Visual Studio Code
- Git (optional for local execution)

Official websites:

- https://www.python.org/
- https://www.postgresql.org/
- https://ollama.com/
- https://code.visualstudio.com/
- https://git-scm.com/

## 3. Project Setup

Open the project folder in Visual Studio Code.

Open a PowerShell terminal from the project root.

Create a virtual environment:

```powershell
python -m venv venv
```

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install project dependencies:

```powershell
pip install -r requirements.txt
```

## 4. PostgreSQL Configuration

Open PostgreSQL using pgAdmin or SQL Shell.

For a fresh installation, create the project database:

```sql
CREATE DATABASE knowledge_platform;
```

Configure Django with the correct database name,
username, password, host and port.

Default local connection parameters:

- Database: knowledge_platform
- Host: 127.0.0.1
- Port: 5432

Database credentials must be configured according to
the project's Django settings.

Do not expose credentials in public repositories.

Do not recreate or delete an existing project database.

## 5. Environment Configuration

Configure the application's environment variables
according to backend/config/settings.py.

Sensitive configuration includes:

- Django secret key.
- PostgreSQL username.
- PostgreSQL password.
- Debug configuration.
- Allowed hosts.

The final environment variable names must match the
implemented Django configuration.

Never commit the actual .env file to GitHub.

## 6. Ollama Configuration

Install Ollama and download the required language model:

```powershell
ollama pull qwen2.5:1.5b
```

Verify the installed model:

```powershell
ollama list
```

Start Ollama if it is not already running:

```powershell
ollama serve
```

Verify the Ollama API:

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

## 7. Django Backend Setup

Navigate to the backend directory:

```powershell
cd backend
```

Apply database migrations:

```powershell
python manage.py migrate
```

Verify the application configuration:

```powershell
python manage.py check
```

Optionally create a Django administrator account:

```powershell
python manage.py createsuperuser
```

Start the backend:

```powershell
python manage.py runserver
```

Backend URL:

http://127.0.0.1:8000/

Health check:

http://127.0.0.1:8000/api/health/

## 8. Streamlit Frontend Setup

Open another terminal from the project root.

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Navigate to the frontend:

```powershell
cd frontend
```

Start Streamlit:

```powershell
streamlit run app.py
```

Frontend URL:

http://localhost:8501/

## 9. Embedding Model Initialization

The application uses all-MiniLM-L6-v2.

The embedding model is loaded automatically when
required by document processing or retrieval.

The initial model download and loading process may
take longer than subsequent requests.

## 10. Service Configuration

| Service | Default Port |
|---|---|
| Django | 8000 |
| Streamlit | 8501 |
| PostgreSQL | 5432 |
| Ollama | 11434 |

ChromaDB runs as a persistent local vector store
within the application.

A separate ChromaDB server is not required for the
current implementation.

## 11. Installation Verification

Verify the following:

- PostgreSQL connection is successful.
- Django system checks pass.
- Required migrations are applied.
- Ollama model is available.
- Backend health endpoint responds.
- Streamlit frontend opens.
- User registration and login work.
- Document upload and indexing work.
- AI query processing works.
- Analytics dashboard displays query statistics.

## 12. Troubleshooting

| Problem | Possible Solution |
|---|---|
| Python not recognized | Check Python installation and PATH |
| Module not found | Activate venv and install dependencies |
| PostgreSQL connection failed | Verify service and credentials |
| Database table missing | Apply Django migrations |
| Ollama connection failed | Start Ollama |
| Model not found | Download qwen2.5:1.5b |
| Backend disconnected | Start Django server |
| Unauthorized API request | Login again |
| Document processing failed | Verify readable document content |
| Slow initial request | Allow model initialization to complete |

## 13. Security Considerations

- Keep authentication tokens private.
- Keep database credentials private.
- Do not expose development servers publicly.
- Protect uploaded documents and vector storage.
- Disable debug mode for production deployment.
- Use HTTPS and appropriate production servers
  when deploying outside the local environment.

## 14. Installation Scope

This guide describes the local development and
demonstration environment.

Production deployment requires additional configuration,
security review, monitoring and infrastructure planning.
