"""
Attachment content serving - returns file bytes for preview/download.
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
import os

from database.db import get_db
from database.models import Attachment, Session as DBSession, User, ATTACHMENTS_BASE
from core.auth import get_current_user_optional

router = APIRouter()


@router.get("/{attachment_id}/content")
async def get_attachment_content(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Serve attachment content (for preview/download). Own sessions only.
    """
    att = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found")
    session = (
        db.query(DBSession)
        .filter(DBSession.id == att.session_id, DBSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Attachment not found")

    content_type = att.content_type or "application/octet-stream"

    if att.storage_strategy == "database" and att.attachment_data is not None:
        return Response(
            content=bytes(att.attachment_data),
            media_type=content_type,
            headers={
                "Content-Disposition": f'inline; filename="{att.filename}"',
            },
        )

    if not att.storage_path:
        raise HTTPException(status_code=404, detail="Attachment content not found")

    path = os.path.join(ATTACHMENTS_BASE, att.storage_path)
    print("Path: ", path)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Attachment file not found")

    with open(path, "rb") as f:
        data = f.read()

    return Response(
        content=data,
        media_type=content_type,
        headers={
            "Content-Disposition": f'inline; filename="{att.filename}"',
        },
    )
