# Backend API

FastAPI backend for the AI Chatbot application.

## Requirements

- **Python 3.8 or higher** (recommended: Python 3.10+)

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables (see `.env.example`)

3. Run the server:
   ```bash
   python main.py
   ```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Architecture

- **FastAPI**: Web framework
- **SQLAlchemy**: ORM for database operations (PostgreSQL)
- **Transformers**: For local LLM models
- **Qdrant**: Vector DB for RAG
- **Sentence Transformers**: Text embeddings

## Environment Variables

- `OPENAI_API_KEY`: OpenAI API key (optional)
- `QWEN3_MODEL_PATH`: Path to Qwen3 model (optional)
- `DATABASE_URL`: Database connection string (PostgreSQL, defaults to local `chatbot` DB)
- `QDRANT_URL`: Qdrant endpoint (defaults to `http://localhost:6333`)
- `QDRANT_API_KEY`: Qdrant API key (optional, for secured deployments)
