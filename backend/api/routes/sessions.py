"""
Session API routes
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database.db import get_db
from database.models import Session as DBSession, Message
from core.memory import MemoryOrchestrator
from datetime import datetime
import uuid

router = APIRouter()
memory_orchestrator = MemoryOrchestrator()

class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int

class SessionDetailResponse(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[dict]

@router.get("/", response_model=List[SessionResponse])
async def get_sessions(db: Session = Depends(get_db), limit: int = 50):
    """Get all sessions"""
    sessions = db.query(DBSession).order_by(desc(DBSession.updated_at)).limit(limit).all()
    
    result = []
    for session in sessions:
        message_count = db.query(Message).filter(Message.session_id == session.id).count()
        result.append(SessionResponse(
            id=session.id,
            title=session.title,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            message_count=message_count
        ))
    
    return result

@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(session_id: str, db: Session = Depends(get_db)):
    """Get session details with messages"""
    session = db.query(DBSession).filter(DBSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at).all()
    
    messages_data = [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "model": msg.model,
            "created_at": msg.created_at.isoformat()
        }
        for msg in messages
    ]
    
    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at.isoformat(),
        updated_at=session.updated_at.isoformat(),
        messages=messages_data
    )

@router.delete("/{session_id}")
async def delete_session(session_id: str, db: Session = Depends(get_db)):
    """Delete a session"""
    session = db.query(DBSession).filter(DBSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Clear short-term memory
    memory_orchestrator.clear_short_term_memory(session_id)
    
    # Delete session (cascade will delete messages)
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted successfully"}

@router.post("/{session_id}/branch")
async def branch_session(session_id: str, message_id: int, db: Session = Depends(get_db)):
    """Create a new session branching from a specific message"""
    original_session = db.query(DBSession).filter(DBSession.id == session_id).first()
    if not original_session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get messages up to the branch point
    messages = db.query(Message).filter(
        Message.session_id == session_id,
        Message.id <= message_id
    ).order_by(Message.created_at).all()
    
    if not messages:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Create new session
    new_session_id = str(uuid.uuid4())
    new_session = DBSession(
        id=new_session_id,
        title=f"{original_session.title} (Branch)",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_session)
    db.flush()
    
    # Copy messages to new session
    for msg in messages:
        new_msg = Message(
            session_id=new_session_id,
            role=msg.role,
            content=msg.content,
            model=msg.model,
            created_at=msg.created_at,
            meta_data=msg.meta_data
        )
        db.add(new_msg)
    
    db.commit()
    
    return {"session_id": new_session_id, "message": "Session branched successfully"}
