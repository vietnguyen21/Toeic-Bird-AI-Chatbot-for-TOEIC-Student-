<div align="center">
  <img src="https://raw.githubusercontent.com/yourusername/multi-llm/main/frontend/public/icons/toucan.png" width="80" alt="Toeic Bird"/>
  <h1>Multi-LLM TOEIC Tutor</h1>
  <p><strong>Personalized TOEIC learning assistant powered by multiple LLMs</strong></p>
  <p><strong>http://boptoeic.duckdns.org/</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python" alt="Python"/>
    <img src="https://img.shields.io/badge/TypeScript-5.0-blue?logo=typescript" alt="TypeScript"/>
    <img src="https://img.shields.io/badge/FastAPI-0.112-green?logo=fastapi" alt="FastAPI"/>
    <img src="https://img.shields.io/badge/Next.js-14.2-black?logo=next.js" alt="Next.js"/>
    <img src="https://img.shields.io/badge/Docker-ready-blue?logo=docker" alt="Docker"/>
  </p>
</div>

## Features

- **Multi-LLM Fallback**: Auto-fallback chain Cloud1 → Cloud2 → Local, never downtime
- **RAG Context Retrieval**: TOEIC knowledge base with pgvector semantic search
- **OCR for Images**: Upload TOEIC screenshots — auto-extract text and answer
- **Quiz Generator**: Generate Part 5 & Part 6 quizzes from images
- **Session History**: Persistent chat sessions with auto-summary
- **Learning Memory**: Tracks grammar errors, vocabulary, weak skills over time
- **Vietnamese Support**: Bilingual teacher speaks Vietnamese + English

## Architecture

```
User ──► nginx (80/443)
            ├── /api/* ──► backend:9000 (FastAPI)
            │                ├── Auth (JWT)
            │                ├── Chat + RAG (pgvector)
            │                ├── OCR (Tesseract + Gemini Vision)
            │                ├── Quiz Generator (LLM)
            │                └── Sessions + Memory
            └── /* ──► frontend:3000 (Next.js)
```

**LLM Chain:** `Gemma4:Cloud` → `LLaMA 3.2:Cloud` → `Local Ollama` (fallback)

## Tech Stack

| Layer           | Technology                                                       |
|-----------------|------------------------------------------------------------------|
| Frontend        | Next.js 14, React, TypeScript, Tailwind CSS                      |
| Backend         | FastAPI, Python 3.12, SQLite (local) / Supabase (production)     |
| Database        | PostgreSQL + pgvector (Supabase), or local SQLite                |
| LLM             | Ollama Cloud, Google Gemini Vision                               |
| OCR             | Tesseract OCR + Gemini Vision caption fallback                   |
| Container       | Docker & Docker Compose                                          |

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose (optional)

### Local Development

```bash
# Backend
cp .env.example .env
# Edit .env with your API keys

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 9000

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`

### Docker (full stack)

```bash
./deploy.sh
```

Open `http://localhost:8080`

## Project Structure

```
multi-llm/
├── backend/
│   └── app/
│       ├── api/routes/        # FastAPI route handlers
│       │   ├── auth.py        # Login, register
│       │   ├── chat.py        # Chat endpoint
│       │   ├── quiz.py        # Quiz generation
│       │   ├── sessions.py    # Session management
│       │   └── ...
│       ├── core/              # Config, auth middleware
│       ├── db/                # Database layer (local + Supabase)
│       ├── llm/               # LLM prompts
│       ├── services/          # Business logic
│       │   ├── chat_service.py
│       │   ├── llm_service.py
│       │   ├── vision_service.py
│       │   └── ...
│       └── main.py
├── frontend/
│   ├── app/                   # Next.js pages & components
│   │   ├── page.tsx           # Main chat UI
│   │   └── layout.tsx         # Root layout
│   ├── lib/                   # Auth context, Supabase client
│   └── public/icons/          # Bird icons
├── Data/                      # Knowledge base PDFs
│   └── System_knowledge/
│       ├── Grammar/
│       └── Vocabulary/
├── tests/                     # Pytest suite
├── docker-compose.yml         # Production deployment
├── nginx.conf                 # Reverse proxy config
└── init_database.sql          # Supabase schema
```

## API Endpoints

| Method | Path                | Description                  |
|--------|---------------------|------------------------------|
| GET    | `/health`           | Health check                 |
| POST   | `/auth/register`    | Create account               |
| POST   | `/auth/login`       | Login                        |
| POST   | `/chat/`            | Send message to AI tutor     |
| POST   | `/image/`           | Upload image for OCR + help  |
| POST   | `/quiz/generate`    | Generate quiz from image     |
| GET    | `/quiz/`            | List quizzes                 |
| GET    | `/quiz/{id}`        | Get quiz with questions      |
| DELETE | `/quiz/{id}`        | Delete a quiz                |
| GET    | `/sessions/`        | List chat sessions           |
| POST   | `/sessions/`        | Create new session           |
| GET    | `/sessions/{id}`    | Get session with messages    |
| PATCH  | `/sessions/{id}`    | Rename session               |
| DELETE | `/sessions/{id}`    | Delete session               |
| GET    | `/history/`         | Chat history                 |
| GET    | `/memory/`          | Learning memory              |

## Deployment

Deploy to Oracle Cloud Free Tier or any Docker host.

```bash
# Package source
./package.sh

# Copy to server
scp multi-llm-deploy.tar.gz ubuntu@<server>:/home/ubuntu/
```

## License

MIT
# Toeic-Bird-AI-Chatbot-for-TOEIC-Student-
