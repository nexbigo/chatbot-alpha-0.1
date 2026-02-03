"""
Session API routes
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import os
import shutil

from database.db import get_db
from database.models import Session as DBSession, Message, Attachment, User, ATTACHMENTS_BASE
from core.memory import MemoryOrchestrator
from core.auth import get_current_user_optional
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
async def get_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
    limit: int = 50,
):
    """Get sessions for the current user only."""
    sessions = (
        db.query(DBSession)
        .filter(DBSession.user_id == current_user.id)
        .order_by(desc(DBSession.updated_at))
        .limit(limit)
        .all()
    )
    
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
async def get_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Get session details with messages (own sessions only)."""
    session = (
        db.query(DBSession)
        .filter(DBSession.id == session_id, DBSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at).all()

    messages_data = []
    for msg in messages:
        att_list = [
            {
                "id": a.id,
                "session_id": a.session_id,
                "filename": a.filename,
                "content_type": a.content_type,
                "file_type": a.file_type,
                "file_size": a.file_size,
                "storage_strategy": a.storage_strategy,
                "storage_path": a.storage_path,
                "checksum": a.checksum,
                "upload_status": a.upload_status,
            }
            for a in msg.attachments
        ]
        messages_data.append({
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "model": msg.model,
            "created_at": msg.created_at.isoformat(),
            "has_attachments": msg.has_attachments,
            "attachment_count": msg.attachment_count,
            "attachments": att_list,
        })
    
    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at.isoformat(),
        updated_at=session.updated_at.isoformat(),
        messages=messages_data
    )

@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Delete a session (own sessions only)."""
    session = (
        db.query(DBSession)
        .filter(DBSession.id == session_id, DBSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Clear short-term memory
    memory_orchestrator.clear_short_term_memory(session_id)
    
    # Delete session (cascade will delete messages)
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted successfully"}

@router.post("/{session_id}/branch")
async def branch_session(
    session_id: str,
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Create a new session branching from a specific message (own sessions only)."""
    original_session = (
        db.query(DBSession)
        .filter(DBSession.id == session_id, DBSession.user_id == current_user.id)
        .first()
    )
    if not original_session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get messages up to the branch point
    messages = db.query(Message).filter(
        Message.session_id == session_id,
        Message.id <= message_id
    ).order_by(Message.created_at).all()
    
    if not messages:
        raise HTTPException(status_code=404, detail="Message not found")
    
    new_session_id = str(uuid.uuid4())
    new_session = DBSession(
        id=new_session_id,
        user_id=current_user.id,
        title=f"{original_session.title} (Branch)",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(new_session)
    db.flush()
    
    for msg in messages:
        new_msg = Message(
            session_id=new_session_id,
            user_id=current_user.id,
            role=msg.role,
            content=msg.content,
            model=msg.model,
            created_at=msg.created_at,
            meta_data=msg.meta_data,
            has_attachments=msg.has_attachments,
            attachment_count=msg.attachment_count,
        )
        db.add(new_msg)
        db.flush()

        # Copy attachment records and files (or attachment_data) for messages with attachments
        if msg.has_attachments and msg.attachments:
            new_dir = os.path.join(ATTACHMENTS_BASE, str(new_msg.id))
            for a in msg.attachments:
                if a.storage_strategy == "database" and a.attachment_data is not None:
                    new_att = Attachment(
                        message_id=new_msg.id,
                        session_id=new_session_id,
                        filename=a.filename,
                        content_type=a.content_type,
                        file_type=a.file_type,
                        file_size=a.file_size,
                        storage_strategy="database",
                        storage_path=None,
                        attachment_data=a.attachment_data,
                        checksum=a.checksum,
                        thumbnail_path=a.thumbnail_path,
                        meta_data=a.meta_data,
                        upload_status=a.upload_status,
                    )
                    db.add(new_att)
                else:
                    old_path = os.path.join(ATTACHMENTS_BASE, a.storage_path) if a.storage_path else None
                    new_rel = os.path.join(str(new_msg.id), os.path.basename(a.storage_path or a.filename))
                    new_path = os.path.join(ATTACHMENTS_BASE, new_rel)
                    if old_path and os.path.isfile(old_path):
                        os.makedirs(new_dir, exist_ok=True)
                        shutil.copy2(old_path, new_path)
                    new_att = Attachment(
                        message_id=new_msg.id,
                        session_id=new_session_id,
                        filename=a.filename,
                        content_type=a.content_type,
                        file_type=a.file_type,
                        file_size=a.file_size,
                        storage_strategy=a.storage_strategy or "local",
                        storage_path=new_rel,
                        attachment_data=None,
                        checksum=a.checksum,
                        thumbnail_path=a.thumbnail_path,
                        meta_data=a.meta_data,
                        upload_status=a.upload_status,
                    )
                    db.add(new_att)

    db.commit()
    
    return {"session_id": new_session_id, "message": "Session branched successfully"}
