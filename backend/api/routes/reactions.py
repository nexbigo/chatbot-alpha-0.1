"""
Reactions API routes
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from database.db import get_db
from database.models import Message, Reaction, Session as DBSession, User, GUEST_TOKEN_LIMIT
from core.auth import get_current_user_optional
from datetime import datetime

router = APIRouter()

class ReactionRequest(BaseModel):
    reaction_type: str  # good, bad, copy, read_aloud, regenerate, report, branch
    meta_data: Optional[Dict[str, Any]] = None

class ReactionResponse(BaseModel):
    id: int
    message_id: int
    reaction_type: str
    created_at: str

def _message_owned_by_user(db: Session, message_id: int, user_id: int) -> Optional[Message]:
    msg = db.query(Message).filter(Message.id == message_id).first()
    if not msg:
        return None
    session = db.query(DBSession).filter(DBSession.id == msg.session_id, DBSession.user_id == user_id).first()
    if not session:
        return None
    return msg


@router.post("/messages/{message_id}/reactions", response_model=ReactionResponse)
async def add_reaction(
    message_id: int,
    request: ReactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Add a reaction to a message (own sessions only)."""
    message = _message_owned_by_user(db, message_id, current_user.id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Validate reaction type
    valid_reactions = ["good", "bad", "copy", "read_aloud", "regenerate", "report", "branch"]
    if request.reaction_type not in valid_reactions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid reaction type. Must be one of: {', '.join(valid_reactions)}"
        )
    
    reaction = Reaction(
        message_id=message_id,
        user_id=current_user.id,
        reaction_type=request.reaction_type,
        created_at=datetime.utcnow(),
        meta_data=request.meta_data or {},
    )
    db.add(reaction)
    db.commit()
    db.refresh(reaction)
    
    return ReactionResponse(
        id=reaction.id,
        message_id=reaction.message_id,
        reaction_type=reaction.reaction_type,
        created_at=reaction.created_at.isoformat()
    )

@router.get("/messages/{message_id}/reactions")
async def get_reactions(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Get all reactions for a message (own sessions only)."""
    message = _message_owned_by_user(db, message_id, current_user.id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    reactions = db.query(Reaction).filter(Reaction.message_id == message_id).all()
    
    return [
        {
            "id": r.id,
            "reaction_type": r.reaction_type,
            "created_at": r.created_at.isoformat(),
            "meta_data": r.meta_data
        }
        for r in reactions
    ]

@router.post("/messages/{message_id}/regenerate")
async def regenerate_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """Regenerate a message (own sessions only). Guests are subject to token limit."""
    original_message = _message_owned_by_user(db, message_id, current_user.id)
    if not original_message:
        raise HTTPException(status_code=404, detail="Message not found")
    if original_message.role != "assistant":
        raise HTTPException(status_code=400, detail="Can only regenerate assistant messages")
    if current_user.is_guest and (current_user.tokens_used or 0) >= GUEST_TOKEN_LIMIT:
        raise HTTPException(
            status_code=402,
            detail=f"Guest token limit reached ({GUEST_TOKEN_LIMIT}). Sign in for more.",
        )
    
    # Get conversation context up to this message
    messages = db.query(Message).filter(
        Message.session_id == original_message.session_id,
        Message.id < message_id
    ).order_by(Message.created_at).all()
    
    # Format for LLM
    from core.llm_router import LLMRouter
    llm_router = LLMRouter()
    
    formatted_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in messages
    ]
    
    # Get the user query that prompted this message
    user_query = ""
    if messages:
        user_query = messages[-1].content if messages[-1].role == "user" else ""
    
    # Generate new response
    llm_response = await llm_router.generate_response(
        model_id=original_message.model or "qwen3-software",
        messages=formatted_messages,
        session_id=original_message.session_id,
        user_query=user_query
    )
    
    new_message = Message(
        session_id=original_message.session_id,
        user_id=current_user.id,
        role="assistant",
        content=llm_response["content"],
        model=llm_response["model"],
        created_at=datetime.utcnow(),
        meta_data=str(llm_response.get("meta_data", {})),
    )
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    if current_user.is_guest:
        current_user.tokens_used = (current_user.tokens_used or 0) + 1
        db.commit()

    return {
        "message_id": new_message.id,
        "content": new_message.content,
        "model": new_message.model
    }
