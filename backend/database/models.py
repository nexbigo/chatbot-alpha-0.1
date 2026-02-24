"""
Database Models
SQLAlchemy models for conversations, sessions, messages, and attachments
"""
from sqlalchemy import create_engine, Column, Integer, SmallInteger, Boolean, String, Text, DateTime, ForeignKey, JSON, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()

# Guest AI token limit (for anonymous users); subscribed users get unlimited
GUEST_TOKEN_LIMIT = int(os.getenv("GUEST_TOKEN_LIMIT", "100"))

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

# Base path for attachment storage (local filesystem)
ATTACHMENTS_BASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "attachments")

# Storage strategy: "local" = files on disk, "database" = raw data in attachment_data field
ATTACHMENT_STORAGE_STRATEGY = os.getenv("ATTACHMENT_STORAGE_STRATEGY", "local")


class User(Base):
    """User model: signed-in users and guest (anonymous) users."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), nullable=True, unique=True, index=True)
    password_hash = Column(String(255), nullable=True)
    name = Column(String(255), nullable=True)
    position = Column(String(255), nullable=True)
    phone = Column(String(64), nullable=True)
    citizen_id = Column(String(64), nullable=True)
    subscription_plan = Column(String(64), nullable=True, default="free")  # free, premium, etc.
    last_login_at = Column(DateTime, nullable=True)
    job_type = Column(String(128), nullable=True)
    is_guest = Column(Boolean, default=False, nullable=False)
    guest_id = Column(String(64), nullable=True, unique=True, index=True)  # client-provided UUID for guest
    api_key_hash = Column(String(255), nullable=True)  # hashed API key for programmatic access
    tokens_used = Column(Integer, default=0, nullable=False)  # token usage count (guest + plans)
    subscription_started_at = Column(DateTime, nullable=True)  # when user upgraded to paid plan
    subscription_ends_at = Column(DateTime, nullable=True)  # when current subscription period ends
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")


class Admin(Base):
    """Admin user for manager/backend panel. Separate from app User."""
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SuspiciousReport(Base):
    """Suspicious user action reported by detection system."""
    __tablename__ = "suspicious_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    report_type = Column(String(64), nullable=False)  # e.g. failed_login_spike, rate_abuse, token_abuse
    description = Column(Text, nullable=True)
    meta_data = Column(JSON, default={})  # ip, count, window, etc.
    created_at = Column(DateTime, default=datetime.utcnow)


class Session(Base):
    """Chat session model"""
    __tablename__ = "sessions"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    meta_data = Column(JSON, default={})

    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")


class Message(Base):
    """Message model"""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    model = Column(String, nullable=True)  # Model used for this message
    created_at = Column(DateTime, default=datetime.utcnow)
    meta_data = Column(Text, nullable=True)  # JSON string for additional data
    has_attachments = Column(Boolean, default=False, nullable=False)
    attachment_count = Column(SmallInteger, default=0, nullable=False)
    
    # Relationships
    session = relationship("Session", back_populates="messages")
    reactions = relationship("Reaction", back_populates="message", cascade="all, delete-orphan")
    attachments = relationship("Attachment", back_populates="message", cascade="all, delete-orphan")


class Attachment(Base):
    """Attachment model - stores file metadata and storage info for message attachments.
    Depending on storage_strategy: data is either on disk (storage_path) or in DB (attachment_data).
    """
    __tablename__ = "attachments"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False, index=True)
    session_id = Column(String, ForeignKey("sessions.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(128), nullable=False)
    file_type = Column(String(32), nullable=False)  # image, audio, video, document
    file_size = Column(Integer, nullable=False)  # bytes
    storage_strategy = Column(String(32), nullable=False, default="local")  # local, database, s3, etc.
    storage_path = Column(String(512), nullable=True)  # path or key; null when storage_strategy=database
    attachment_data = Column(LargeBinary, nullable=True)  # raw file bytes when storage_strategy=database
    checksum = Column(String(64), nullable=True)  # sha256 hex for deduplication/validation
    thumbnail_path = Column(String(512), nullable=True)  # path to thumbnail (images)
    meta_data = Column(JSON, nullable=True)  # extra metadata
    upload_status = Column(String(32), nullable=False, default="completed")  # pending, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    message = relationship("Message", back_populates="attachments")

class Reaction(Base):
    """Reaction model for user feedback"""
    __tablename__ = "reactions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    reaction_type = Column(String, nullable=False)  # good, bad, copy, read_aloud, regenerate, report, branch
    created_at = Column(DateTime, default=datetime.utcnow)
    meta_data = Column(JSON, default={})
    
    # Relationships
    message = relationship("Message", back_populates="reactions")


def init_db():
    """Initialize database tables and attachment storage directory"""
    os.makedirs(ATTACHMENTS_BASE, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _migrate_add_attachment_fields(engine)
    _migrate_users_and_user_id(engine)
    _migrate_admin_and_suspicious(engine)


def _migrate_add_attachment_fields(engine):
    """
    Add has_attachments and attachment_count to messages table if they don't exist.
    Add session_id, file_type, attachment_data to attachments table; make storage_path nullable.
    """
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            if "postgresql" in str(engine.url):
                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='messages' AND column_name IN ('has_attachments','attachment_count')"
                ))
                existing = {row[0] for row in r}
                if "has_attachments" not in existing:
                    conn.execute(text("ALTER TABLE messages ADD COLUMN has_attachments BOOLEAN DEFAULT FALSE NOT NULL"))
                if "attachment_count" not in existing:
                    conn.execute(text("ALTER TABLE messages ADD COLUMN attachment_count SMALLINT DEFAULT 0 NOT NULL"))

                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='attachments' AND column_name IN ('session_id','file_type','attachment_data')"
                ))
                att_existing = {row[0] for row in r}
                if "session_id" not in att_existing:
                    conn.execute(text("ALTER TABLE attachments ADD COLUMN session_id VARCHAR REFERENCES sessions(id)"))
                if "file_type" not in att_existing:
                    conn.execute(text("ALTER TABLE attachments ADD COLUMN file_type VARCHAR(32) DEFAULT 'document'"))
                if "attachment_data" not in att_existing:
                    conn.execute(text("ALTER TABLE attachments ADD COLUMN attachment_data BYTEA"))
            elif "sqlite" in str(engine.url):
                r = conn.execute(text("PRAGMA table_info(messages)"))
                existing = {row[1] for row in r}
                if "has_attachments" not in existing:
                    conn.execute(text("ALTER TABLE messages ADD COLUMN has_attachments BOOLEAN DEFAULT 0"))
                if "attachment_count" not in existing:
                    conn.execute(text("ALTER TABLE messages ADD COLUMN attachment_count INTEGER DEFAULT 0"))

                try:
                    r = conn.execute(text("PRAGMA table_info(attachments)"))
                    att_existing = {row[1] for row in r}
                    if "session_id" not in att_existing:
                        conn.execute(text("ALTER TABLE attachments ADD COLUMN session_id VARCHAR"))
                    if "file_type" not in att_existing:
                        conn.execute(text("ALTER TABLE attachments ADD COLUMN file_type VARCHAR(32) DEFAULT 'document'"))
                    if "attachment_data" not in att_existing:
                        conn.execute(text("ALTER TABLE attachments ADD COLUMN attachment_data BLOB"))
                except Exception:
                    pass
            conn.commit()
    except Exception:
        pass


def _migrate_users_and_user_id(engine):
    """
    Create users table if missing; add user_id to sessions, messages, reactions.
    """
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            if "postgresql" in str(engine.url):
                # Create users table if not exists (SQLAlchemy create_all already does this; here we add columns to existing tables)
                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='sessions' AND column_name='user_id'"
                ))
                if r.fetchone() is None:
                    conn.execute(text(
                        "ALTER TABLE sessions ADD COLUMN user_id INTEGER REFERENCES users(id)"
                    ))
                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='messages' AND column_name='user_id'"
                ))
                if r.fetchone() is None:
                    conn.execute(text(
                        "ALTER TABLE messages ADD COLUMN user_id INTEGER REFERENCES users(id)"
                    ))
                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='reactions' AND column_name='user_id'"
                ))
                if r.fetchone() is None:
                    conn.execute(text(
                        "ALTER TABLE reactions ADD COLUMN user_id INTEGER REFERENCES users(id)"
                    ))
            elif "sqlite" in str(engine.url):
                r = conn.execute(text("PRAGMA table_info(sessions)"))
                existing_s = {row[1] for row in r}
                if "user_id" not in existing_s:
                    conn.execute(text("ALTER TABLE sessions ADD COLUMN user_id INTEGER REFERENCES users(id)"))
                r = conn.execute(text("PRAGMA table_info(messages)"))
                existing_m = {row[1] for row in r}
                if "user_id" not in existing_m:
                    conn.execute(text("ALTER TABLE messages ADD COLUMN user_id INTEGER REFERENCES users(id)"))
                r = conn.execute(text("PRAGMA table_info(reactions)"))
                existing_r = {row[1] for row in r}
                if "user_id" not in existing_r:
                    conn.execute(text("ALTER TABLE reactions ADD COLUMN user_id INTEGER REFERENCES users(id)"))
            conn.commit()
    except Exception:
        pass


def _migrate_admin_and_suspicious(engine):
    """Add subscription_started_at / subscription_ends_at to users; ensure admins and suspicious_reports exist."""
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            if "postgresql" in str(engine.url):
                r = conn.execute(text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name='users' AND column_name IN ('subscription_started_at','subscription_ends_at')"
                ))
                existing = {row[0] for row in r}
                if "subscription_started_at" not in existing:
                    conn.execute(text(
                        "ALTER TABLE users ADD COLUMN subscription_started_at TIMESTAMP"
                    ))
                if "subscription_ends_at" not in existing:
                    conn.execute(text(
                        "ALTER TABLE users ADD COLUMN subscription_ends_at TIMESTAMP"
                    ))
            elif "sqlite" in str(engine.url):
                r = conn.execute(text("PRAGMA table_info(users)"))
                existing = {row[1] for row in r}
                if "subscription_started_at" not in existing:
                    conn.execute(text("ALTER TABLE users ADD COLUMN subscription_started_at DATETIME"))
                if "subscription_ends_at" not in existing:
                    conn.execute(text("ALTER TABLE users ADD COLUMN subscription_ends_at DATETIME"))
            conn.commit()
    except Exception:
        pass


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
