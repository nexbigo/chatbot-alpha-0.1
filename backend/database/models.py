"""
Database Models
SQLAlchemy models for conversations, sessions, and messages
"""
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()

# Database URL
# Default to local PostgreSQL database named "chatbot"
# Example: postgresql://username:password@localhost:5432/chatbot
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/chatbot",
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Session(Base):
    """Chat session model"""
    __tablename__ = "sessions"
    
    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    meta_data = Column(JSON, default={})
    
    # Relationships
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")

class Message(Base):
    """Message model"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=False, index=True)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    model = Column(String, nullable=True)  # Model used for this message
    created_at = Column(DateTime, default=datetime.utcnow)
    meta_data = Column(Text, nullable=True)  # JSON string for additional data
    
    # Relationships
    session = relationship("Session", back_populates="messages")
    reactions = relationship("Reaction", back_populates="message", cascade="all, delete-orphan")

class Reaction(Base):
    """Reaction model for user feedback"""
    __tablename__ = "reactions"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False, index=True)
    reaction_type = Column(String, nullable=False)  # good, bad, copy, read_aloud, regenerate, report, branch
    created_at = Column(DateTime, default=datetime.utcnow)
    meta_data = Column(JSON, default={})
    
    # Relationships
    message = relationship("Message", back_populates="reactions")


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
