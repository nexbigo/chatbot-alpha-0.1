"""
Chat API routes
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from database.db import get_db
from database.models import Session as DBSession, Message
from core.memory import MemoryOrchestrator
from core.llm_router import LLMRouter
from datetime import datetime
import uuid

router = APIRouter()

# Initialize components (in production, use dependency injection)
memory_orchestrator = MemoryOrchestrator()
llm_router = LLMRouter()

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    model_id: str = "qwen3-software"

class ChatResponse(BaseModel):
    response: str
    session_id: str
    message_id: int
    model: str
    meta_data: Optional[Dict[str, Any]] = None

@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Send a chat message and get AI response
    """
    try:
        # Get or create session
        if request.session_id:
            session = db.query(DBSession).filter(DBSession.id == request.session_id).first()
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
        else:
            # Create new session
            session_id = str(uuid.uuid4())
            title = memory_orchestrator.generate_session_title(session_id, request.message)
            session = DBSession(
                id=session_id,
                title=title,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        
        # Get conversation context
        context = memory_orchestrator.get_conversation_context(session.id)
        
        # Format messages for LLM
        messages = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in context
        ]
        
        # Generate response using LLM router
        llm_response = await llm_router.generate_response(
            model_id=request.model_id,
            messages=messages,
            session_id=session.id,
            user_query=request.message
        )
        
        # Store user message
        user_message = Message(
            session_id=session.id,
            role="user",
            content=request.message,
            model=request.model_id,
            created_at=datetime.utcnow()
        )
        db.add(user_message)
        db.flush()
        
        # Store assistant message
        assistant_message = Message(
            session_id=session.id,
            role="assistant",
            content=llm_response["content"],
            model=llm_response["model"],
            created_at=datetime.utcnow(),
            meta_data=str(llm_response.get("meta_data", {}))
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # Update memory
        memory_orchestrator.add_message(session.id, "user", request.message)
        memory_orchestrator.add_message(
            session.id,
            "assistant",
            llm_response["content"],
            meta_data={"model": llm_response["model"], "message_id": assistant_message.id}
        )
        
        # Update session timestamp
        session.updated_at = datetime.utcnow()
        db.commit()
        
        return ChatResponse(
            response=llm_response["content"],
            session_id=session.id,
            message_id=assistant_message.id,
            model=llm_response["model"],
            meta_data=llm_response
        )
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
