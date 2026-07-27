# Banking AI Assistant Platform

Enterprise-grade AI-powered banking assistant with RAG, tool calling, and observability.

## Architecture

```mermaid
graph TD
    A[Angular Material Frontend] -->|REST API| B[FastAPI Backend]
    B --> C[JWT Auth & RBAC]
    B --> D[RAG Pipeline]
    B --> E[Tool Calling]
    B --> F[PII Masking]
    B --> G[Monitoring]
    D --> H[ChromaDB Vector Store]
    D --> I[OpenAI Embeddings]
    D --> J[GPT-4o-mini]
    E --> K[Banking APIs]
    G --> L[Structured Logging]
    G --> M[Audit Trail]
    B --> N[SQLite Database]
    D --> O[LangSmith Tracing]
```

## RAG Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant G as Guardrails
    participant E as Embeddings
    participant V as ChromaDB
    participant LLM as GPT-4o-mini
    participant PII as PII Masker

    U->>API: POST /chat/query
    API->>G: Prompt injection check
    G-->>API: Clean
    API->>E: Embed query
    E->>V: Similarity search (top_k=5, threshold=0.75)
    V-->>API: Retrieved chunks + scores
    API->>LLM: Context + question
    LLM-->>API: Answer
    API->>PII: Mask sensitive data
    PII-->>API: Masked answer
    API-->>U: {answer, sources[], tokens, latency}
```

## Authentication Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant API as FastAPI
    participant JWT as JWT Service

    U->>F: Login (email, password)
    F->>API: POST /auth/login
    API->>JWT: Validate & generate tokens
    JWT-->>API: access_token + refresh_token
    API-->>F: TokenResponse
    F->>F: Store tokens (localStorage/session)
    F->>API: GET /auth/me (Bearer token)
    API-->>F: User profile + role
```

## Tool Calling Flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as Chat API
    participant T as Tool Orchestrator
    participant B as Banking Tools
    participant PII as PII Masker

    U->>API: "What is my balance?"
    API->>T: Select tool from keywords
    T->>B: get_account_balance(customer_id)
    B-->>T: {status: success, data: {...}}
    T->>PII: Mask card numbers, emails, phones
    PII-->>API: Masked response
    API-->>U: Tool result
```

## CI/CD Flow

```mermaid
graph LR
    A[Push/PR] --> B[Lint - Ruff]
    B --> C[Unit Tests - pytest]
    B --> D[Security Scan - Bandit]
    C --> E[RAG Evaluation]
    B --> F[Frontend Build - Angular]
    C --> G[Docker Build]
    F --> G
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Angular 21+, Angular Material, Signals, RxJS |
| Backend | Python 3.12+, FastAPI 0.140+, Uvicorn |
| Database | SQLite3 via SQLAlchemy 2.x |
| Vector DB | ChromaDB |
| AI/LLM | OpenAI GPT-4o-mini, text-embedding-3-small |
| RAG | LangChain 0.3+, RecursiveCharacterTextSplitter |
| Auth | JWT (python-jose), bcrypt, RBAC |
| Observability | LangSmith, structured JSON logging |
| CI/CD | GitHub Actions |
| Deployment | Docker, docker-compose |

## Setup

### Prerequisites

- Python 3.12+
- Node.js 22+
- npm

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # Linux/Mac
# .venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

### Environment

Copy and edit the `.env` file:

```bash
cp .env.example .env
# Edit .env with your OpenAI API key
```

**Required keys:**
- `GITHUB_TOKEN` — fine-grained PAT with `models: read` (recommended for this project)
- or `OPENAI_API_KEY` — OpenAI key from platform.openai.com
- `SECRET_KEY` — change for production
- `LANGSMITH_API_KEY` — optional, for tracing

Set `LLM_PROVIDER=github` (default in `.env.example`) to use GitHub Models:

```bash
LLM_PROVIDER=github
GITHUB_TOKEN=github_pat_...
OPENAI_BASE_URL=https://models.github.ai/inference
OPENAI_MODEL=openai/gpt-4o-mini
OPENAI_EMBEDDING_MODEL=openai/text-embedding-3-small
```

> After changing embedding provider, delete `backend/chroma_db/` and re-upload PDFs so vector dimensions stay consistent.
>
> The app still works in **demo mode** without a token (pseudo-embeddings + extractive answers).

## Run

### Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

API docs at: http://localhost:8000/docs

### Frontend

```bash
cd frontend
ng serve
```

App at: http://localhost:4200

### Docker

```bash
docker compose up --build
```

## Default Users

| Email | Password | Role |
|-------|----------|------|
| admin@bank.ai | Admin@12345 | ADMIN |
| employee@bank.ai | Employee@123 | EMPLOYEE |
| customer@bank.ai | Customer@123 | CUSTOMER |
| auditor@bank.ai | Auditor@123 | AUDITOR |

## API Guide

### Authentication
- `POST /auth/login` — JWT login
- `POST /auth/register` — register (CUSTOMER only)
- `POST /auth/refresh` — refresh token
- `GET /auth/me` — current user profile

### Chat / RAG
- `POST /chat/query` — query with RAG + optional tool calling
- `POST /chat/query/stream` — SSE streaming variant

### Documents
- `POST /documents/upload` — upload PDF (ADMIN/EMPLOYEE)
- `GET /documents` — list all documents

### Banking Tools
- `GET /api/accounts` — list accounts
- `GET /api/balance` — get balance
- `GET /api/transactions` — transaction history
- `GET /api/loans` — loan details
- `GET /api/cards` — credit cards (PII masked)

### Admin
- `GET /users` — list users (ADMIN)
- `POST /users` — create user (ADMIN)
- `PUT /users/{id}` — update user (ADMIN)
- `DELETE /users/{id}` — deactivate user (ADMIN)

### Monitoring
- `GET /monitoring` — metrics summary
- `GET /monitoring/series` — time series data
- `GET /evaluations` — RAG evaluation results

### Audit
- `GET /audit` — audit log entries

## RAG Guide

1. **Upload a PDF** via `/documents/upload` or the UI
2. The ingestion pipeline: extracts pages (pypdf) → chunks text (RecursiveCharacterTextSplitter, 1000 chars, 200 overlap) → embeds (text-embedding-3-small) → stores in ChromaDB
3. **Query** via `/chat/query` — embeds query → top-5 cosine search (threshold 0.75) → GPT generates grounded answer → citations returned
4. **Hallucination guard**: system prompt restricts to context only; weak retrieval returns fallback message
5. **Prompt injection**: middleware rejects known injection patterns before reaching LLM

## Testing

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -v --cov=app
```

17 tests covering auth, security, PII masking, API, RAG ingestion/query, chunking, and weak retrieval fallback.

## Troubleshooting

| Issue | Solution |
|-------|---------|
| `ModuleNotFoundError` | Activate venv: `source .venv/bin/activate` |
| OpenAI errors | Set `OPENAI_API_KEY` in `.env` (or use demo mode) |
| ChromaDB lock error | Delete `backend/chroma_db/` and restart |
| Angular build fails | Run `npm install` in `frontend/` |
| Port 8000 in use | Change port: `uvicorn app.main:app --port 8001` |
| CORS errors | Ensure `CORS_ORIGINS` includes frontend URL |
