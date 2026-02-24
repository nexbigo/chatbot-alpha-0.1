"""
Main FastAPI application for AI Chatbot
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
from datetime import datetime

from api.routes import chat, sessions, reactions, attachments, auth, admin
from core.memory import MemoryOrchestrator
from core.llm_router import LLMRouter
from core.rag import RAGEngine
from database.models import init_db

app = FastAPI(title="AI Chatbot API", version="0.1.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_db()

# Seed first admin from env if set (ADMIN_EMAIL, ADMIN_PASSWORD)
def _seed_admin():
    import os
    from database.models import SessionLocal, Admin
    from core.admin_auth import hash_password
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        return
    db = SessionLocal()
    try:
        if db.query(Admin).filter(Admin.email == email).first():
            return
        db.add(Admin(email=email, password_hash=hash_password(password), name="Admin"))
        db.commit()
    finally:
        db.close()

_seed_admin()

# Initialize core components
memory_orchestrator = MemoryOrchestrator()
llm_router = LLMRouter()
rag_engine = RAGEngine()

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
app.include_router(attachments.router, prefix="/api/attachments", tags=["attachments"])
app.include_router(reactions.router, prefix="/api/reactions", tags=["reactions"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])

@app.get("/")
async def root():
    return {"message": "AI Chatbot API", "version": "0.1.0"}

@app.get("/api/models")
async def get_models():
    """Get available LLM models"""
    return {
        "models": [
            {"id": "qwen3-software", "name": "Qwen3 Software", "type": "local"},
            {"id": "qwen3-math", "name": "Qwen3 Math", "type": "local"},
            {"id": "qwen3-rag", "name": "Qwen3 with RAG", "type": "rag"},
            {"id": "qwen3-analysis", "name": "Qwen3 Analysis", "type": "local"},
            {"id": "qwen3-medical", "name": "Qwen3 Medical", "type": "local"},
            {"id": "qwen3-choice", "name": "Qwen3 Choice", "type": "local"},
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
