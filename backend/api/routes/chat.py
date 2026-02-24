"""
Chat API routes
"""
from fastapi import APIRouter, HTTPException, Depends, Form, File, UploadFile
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
import tempfile
import os
import shutil
import hashlib
import json

from database.db import get_db
from database.models import (
    Session as DBSession,
    Message,
    Attachment,
    User,
    ATTACHMENTS_BASE,
    ATTACHMENT_STORAGE_STRATEGY,
    GUEST_TOKEN_LIMIT,
)
from core.memory import MemoryOrchestrator
from core.auth import get_current_user_optional
from core.llm_router import LLMRouter
from core.attachment_logging import get_attachment_logger
from core.suspicious_detection import check_request_rate, record_suspicious_request
from datetime import datetime
import uuid

router = APIRouter()
logger = get_attachment_logger()

# Initialize components (in production, use dependency injection)
memory_orchestrator = MemoryOrchestrator()
llm_router = LLMRouter()


def _get_token_limit(user: User) -> int:
    """Return token cap based on user plan."""
    plan = (user.subscription_plan or "").lower() if getattr(user, "subscription_plan", None) else ""
    if user.is_guest or plan in ("", "free"):
        return GUEST_TOKEN_LIMIT
    if plan == "month_1":
        return 3000
    if plan == "month_3":
        return 10000
    if plan == "month_6":
        return 22000
    if plan == "year_1":
        return 45000
    return GUEST_TOKEN_LIMIT

# Allowed attachment types (MIME type prefixes and extensions)
ALLOWED_IMAGE = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_VIDEO = {"video/mp4", "video/webm", "video/quicktime"}
ALLOWED_AUDIO = {"audio/mpeg", "audio/wav", "audio/ogg", "audio/webm", "audio/mp4"}
ALLOWED_DOCS = {"application/pdf", "text/plain", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
ALLOWED_TYPES = ALLOWED_IMAGE | ALLOWED_VIDEO | ALLOWED_AUDIO | ALLOWED_DOCS
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB per file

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

def _checksum_file(path: str) -> str:
    """Compute SHA256 hex digest of file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_filename(filename: str, index: int) -> str:
    """Sanitize filename for storage; add index if needed to avoid collisions."""
    base = "".join(c for c in filename if c.isalnum() or c in "._- ") or "file"
    if len(base) > 200:
        base = base[:200]
    return base.strip() or f"file_{index}"


def _content_type_to_file_type(content_type: str) -> str:
    """Derive file_type (image, audio, video, document) from content_type."""
    ct = (content_type or "").lower()
    if ct.startswith("image/"):
        return "image"
    if ct.startswith("audio/"):
        return "audio"
    if ct.startswith("video/"):
        return "video"
    return "document"


def _persist_attachments(
    db: Session,
    message_id: int,
    session_id: str,
    attachments_info: List[Dict[str, Any]],
) -> None:
    """
    Persist attachments based on ATTACHMENT_STORAGE_STRATEGY:
    - "local": store files under data/attachments/<message_id>/, set storage_path
    - "database": store raw bytes in attachment_data field, storage_path is null
    """
    if not attachments_info:
        return
    strategy = (ATTACHMENT_STORAGE_STRATEGY or "local").strip().lower()
    if strategy not in ("local", "database"):
        strategy = "local"

    if strategy == "local":
        storage_dir = os.path.join(ATTACHMENTS_BASE, str(message_id))
        os.makedirs(storage_dir, exist_ok=True)

    for i, info in enumerate(attachments_info):
        path = info.get("path")
        content_type = info.get("content_type", "")
        filename = info.get("filename", "file")
        if not path or not os.path.isfile(path):
            continue
        try:
            with open(path, "rb") as f:
                raw_data = f.read()
            size = len(raw_data)
            file_type = _content_type_to_file_type(content_type)
            checksum = hashlib.sha256(raw_data).hexdigest()

            if strategy == "database":
                att = Attachment(
                    message_id=message_id,
                    session_id=session_id,
                    filename=filename,
                    content_type=content_type,
                    file_type=file_type,
                    file_size=size,
                    storage_strategy="database",
                    storage_path=None,
                    attachment_data=raw_data,
                    checksum=checksum,
                    thumbnail_path=None,
                    meta_data={"original_path": path},
                    upload_status="completed",
                )
            else:
                safe_name = _safe_filename(filename, i)
                dest_path = os.path.join(storage_dir, safe_name)
                with open(dest_path, "wb") as f:
                    f.write(raw_data)
                rel_path = os.path.join(str(message_id), safe_name)
                att = Attachment(
                    message_id=message_id,
                    session_id=session_id,
                    filename=filename,
                    content_type=content_type,
                    file_type=file_type,
                    file_size=size,
                    storage_strategy="local",
                    storage_path=rel_path,
                    attachment_data=None,
                    checksum=checksum,
                    thumbnail_path=None,
                    meta_data={"original_path": path},
                    upload_status="completed",
                )
            db.add(att)
        except Exception as e:
            logger.exception("Failed to persist attachment %s: %s", filename, e)


def _save_upload(upload: UploadFile) -> Optional[Dict[str, Any]]:
    """Save uploaded file to temp and return path, content_type, filename."""
    if not upload.filename or not upload.content_type:
        logger.warning("Upload skipped: missing filename or content_type")
        return None
    if upload.content_type not in ALLOWED_TYPES:
        logger.warning("Upload skipped: disallowed type %s for %s", upload.content_type, upload.filename)
        return None
    try:
        content = upload.file.read()
        size = len(content)
        if size > MAX_FILE_SIZE:
            logger.warning("Upload skipped: file too large %s bytes for %s (max %s)", size, upload.filename, MAX_FILE_SIZE)
            return None
        suffix = os.path.splitext(upload.filename)[1] or ""
        fd, path = tempfile.mkstemp(suffix=suffix, prefix="chat_attach_")
        os.write(fd, content)
        os.close(fd)
        logger.info("Saved attachment: filename=%s content_type=%s size=%s path=%s", upload.filename, upload.content_type, size, path)
        return {"path": path, "content_type": upload.content_type, "filename": upload.filename}
    except Exception as e:
        logger.exception("Save upload failed for %s: %s", getattr(upload, "filename", "?"), e)
        return None

@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Send a chat message and get AI response. Requires auth: Bearer token, X-API-Key, or X-Guest-Id.
    """
    try:
        # Suspicious: request rate (e.g. >30/min)
        if not check_request_rate(current_user.id, max_per_minute=30):
            record_suspicious_request(
                db,
                current_user.id,
                "rate_abuse",
                f"User {current_user.id} exceeded chat request rate (30/min)",
                {"user_id": current_user.id},
            )
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please slow down.",
            )
        # Token limit per plan
        limit_tokens = _get_token_limit(current_user)
        if (current_user.tokens_used or 0) >= limit_tokens:
            raise HTTPException(
                status_code=402,
                detail="Token limit reached for your current plan. Please renew or upgrade your subscription.",
            )
        # Get or create session
        if request.session_id:
            session = (
                db.query(DBSession)
                .filter(
                    DBSession.id == request.session_id,
                    DBSession.user_id == current_user.id,
                )
                .first()
            )
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
        else:
            session_id = str(uuid.uuid4())
            title = memory_orchestrator.generate_session_title(session_id, request.message)
            session = DBSession(
                id=session_id,
                user_id=current_user.id,
                title=title,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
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
        
        # Generate response using LLM router (no attachments for JSON request)
        llm_response = await llm_router.generate_response(
            model_id=request.model_id,
            messages=messages,
            session_id=session.id,
            user_query=request.message,
            attachments=None
        )
        
        # Store user message
        user_message = Message(
            session_id=session.id,
            user_id=current_user.id,
            role="user",
            content=request.message,
            model=request.model_id,
            created_at=datetime.utcnow(),
        )
        db.add(user_message)
        db.flush()

        print("Storing assistant message", llm_response["content"])
        # Store assistant message
        assistant_message = Message(
            session_id=session.id,
            user_id=current_user.id,
            role="assistant",
            content=llm_response["content"],
            model=llm_response["model"],
            created_at=datetime.utcnow(),
            meta_data=str(llm_response.get("meta_data", {})),
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        print("Storing assistant message done")


        # Increment token usage for all plans (guest + subscriptions)
        current_user.tokens_used = (current_user.tokens_used or 0) + 1
        db.commit()

        print("Adding message to memory")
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
        print("Adding message to memory done")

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


@router.post("/upload", response_model=ChatResponse)
async def chat_upload(
    message: str = Form(""),
    session_id: Optional[str] = Form(None),
    model_id: str = Form("qwen3-software"),
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Send a chat message with optional file attachments. Requires auth: Bearer, X-API-Key, or X-Guest-Id.
    """
    if not message.strip() and not files:
        raise HTTPException(status_code=400, detail="Message or at least one file is required.")
    if not check_request_rate(current_user.id, max_per_minute=30):
        record_suspicious_request(
            db,
            current_user.id,
            "rate_abuse",
            f"User {current_user.id} exceeded chat upload rate (30/min)",
            {"user_id": current_user.id},
        )
        raise HTTPException(status_code=429, detail="Too many requests. Please slow down.")
    limit_tokens = _get_token_limit(current_user)
    if (current_user.tokens_used or 0) >= limit_tokens:
        raise HTTPException(
            status_code=402,
            detail="Token limit reached for your current plan. Please renew or upgrade your subscription.",
        )

    logger.info("Chat upload: message_len=%s file_count=%s model_id=%s session_id=%s", len(message or ""), len(files or []), model_id, session_id)
    attachments = []
    temp_paths = []
    try:
        for upload in files:
            if not upload.filename:
                logger.debug("Skipping upload with no filename")
                continue
            if upload.content_type and upload.content_type not in ALLOWED_TYPES:
                logger.warning("Rejected file type: %s for %s", upload.content_type, upload.filename)
                raise HTTPException(
                    status_code=400,
                    detail=f"File type not allowed: {upload.content_type}. Allowed: images, video, audio, PDF, text, Word.",
                )
            info = _save_upload(upload)
            if info:
                temp_paths.append(info["path"])
                attachments.append(info)

        if session_id:
            session = (
                db.query(DBSession)
                .filter(DBSession.id == session_id, DBSession.user_id == current_user.id)
                .first()
            )
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
        else:
            session_id = str(uuid.uuid4())
            title_input = message.strip() or (attachments[0]["filename"] if attachments else "Chat")
            title = memory_orchestrator.generate_session_title(session_id, title_input)
            session = DBSession(
                id=session_id,
                user_id=current_user.id,
                title=title,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.add(session)
            db.commit()
            db.refresh(session)

        context = memory_orchestrator.get_conversation_context(session.id)
        messages = [{"role": msg["role"], "content": msg["content"]} for msg in context]

        user_message = Message(
            session_id=session.id,
            user_id=current_user.id,
            role="user",
            content=message,
            model=model_id,
            created_at=datetime.utcnow(),
            has_attachments=bool(attachments),
            attachment_count=len(attachments) if attachments else 0,
        )
        db.add(user_message)
        db.flush()

        # Persist attachments to storage and DB (conversation history)
        if attachments:
            _persist_attachments(db, user_message.id, session.id, attachments)
            logger.info("Persisted %s attachment(s) for message_id=%s", len(attachments), user_message.id)

        llm_response = await llm_router.generate_response(
            model_id=model_id,
            messages=messages,
            session_id=session.id,
            user_query=message,
            attachments=attachments if attachments else None,
        )
        logger.info("Chat upload response: model=%s response_len=%s", llm_response.get("model"), len(llm_response.get("content", "")))

        assistant_message = Message(
            session_id=session.id,
            user_id=current_user.id,
            role="assistant",
            content=llm_response["content"],
            model=llm_response["model"],
            created_at=datetime.utcnow(),
            meta_data=str(llm_response.get("meta_data", {})),
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)

        current_user.tokens_used = (current_user.tokens_used or 0) + 1
        db.commit()

        memory_orchestrator.add_message(session.id, "user", message)
        memory_orchestrator.add_message(
            session.id,
            "assistant",
            llm_response["content"],
            meta_data={"model": llm_response["model"], "message_id": assistant_message.id},
        )
        session.updated_at = datetime.utcnow()
        db.commit()

        return ChatResponse(
            response=llm_response["content"],
            session_id=session.id,
            message_id=assistant_message.id,
            model=llm_response["model"],
            meta_data=llm_response,
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for path in temp_paths:
            try:
                if os.path.isfile(path):
                    os.unlink(path)
                    logger.debug("Cleaned up temp file: %s", path)
            except Exception as e:
                logger.warning("Cleanup failed for %s: %s", path, e)
