"""
Memory Orchestration System
Handles short-term and long-term memory for conversations
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from database.models import Message, Session
from database.db import get_db
from sqlalchemy.orm import Session as DBSession
import hashlib
import json

class MemoryOrchestrator:
    """
    Orchestrates short-term (current session) and long-term (historical) memory
    """
    
    def __init__(self):
        self.short_term_memory: Dict[str, List[Dict]] = {}  # session_id -> messages
        self.max_short_term_messages = 20  # Keep last 20 messages in short-term
        
    def add_message(self, session_id: str, role: str, content: str, meta_data: Optional[Dict] = None):
        """Add message to short-term memory"""
        if session_id not in self.short_term_memory:
            self.short_term_memory[session_id] = []
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "meta_data": meta_data or {}
        }
        
        self.short_term_memory[session_id].append(message)
        
        # Trim to max short-term messages
        if len(self.short_term_memory[session_id]) > self.max_short_term_messages:
            # Move oldest messages to long-term storage
            messages_to_store = self.short_term_memory[session_id][:-self.max_short_term_messages]
            # self._store_to_long_term(session_id, messages_to_store)
            self.short_term_memory[session_id] = self.short_term_memory[session_id][-self.max_short_term_messages:]
    
    def get_conversation_context(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Get recent conversation context from short-term memory"""
        if session_id not in self.short_term_memory:
            return []
        return self.short_term_memory[session_id][-limit:]
    
    def _store_to_long_term(self, session_id: str, messages: List[Dict]):
        """Store messages to long-term database storage"""
        db: DBSession = next(get_db())
        try:
            session = db.query(Session).filter(Session.id == session_id).first()
            if not session:
                return
            
            for msg in messages:
                message = Message(
                    session_id=session_id,
                    role=msg["role"],
                    content=msg["content"],
                    meta_data=json.dumps(msg.get("meta_data", {}))
                )
                db.add(message)
            
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"Error storing to long-term memory: {e}")
        finally:
            db.close()
    
    def get_long_term_context(self, session_id: str, query: str, limit: int = 5) -> List[Dict]:
        """Retrieve relevant historical context from long-term memory"""
        db: DBSession = next(get_db())
        try:
            # Simple keyword-based retrieval (can be enhanced with embeddings)
            messages = db.query(Message).filter(
                Message.session_id == session_id,
                Message.role == "assistant"
            ).order_by(Message.created_at.desc()).limit(limit).all()
            
            return [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.created_at.isoformat()
                }
                for msg in messages
            ]
        except Exception as e:
            print(f"Error retrieving long-term context: {e}")
            return []
        finally:
            db.close()
    
    def generate_session_title(self, session_id: str, first_message: str) -> str:
        """Generate auto-summarized title for session"""
        # Simple title generation (first 50 chars or first sentence)
        if len(first_message) <= 50:
            return first_message
        # Try to find first sentence
        sentences = first_message.split('.')
        if sentences and len(sentences[0]) <= 50:
            return sentences[0].strip() + "..."
        return first_message[:47] + "..."
    
    def clear_short_term_memory(self, session_id: str):
        """Clear short-term memory for a session"""
        if session_id in self.short_term_memory:
            del self.short_term_memory[session_id]
