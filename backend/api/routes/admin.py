"""
Admin API: signin (sliding token), dashboard stats, users, reports.
"""
import os
from datetime import datetime, timedelta
from typing import Optional, List, Any
from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, case

from database.db import get_db
from database.models import User, Session as DBSession, Message, Reaction, Admin, SuspiciousReport, GUEST_TOKEN_LIMIT
from core.admin_auth import (
    verify_password,
    create_admin_token,
    get_current_admin,
    hash_password
)

router = APIRouter()

# Sliding expiry: on every admin request we can send a new token in response header
ADMIN_TOKEN_HEADER = "X-New-Admin-Token"


# --- Request/Response models ---
class AdminSignInRequest(BaseModel):
    email: EmailStr
    password: str


class AdminSignInResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin: dict


class DashboardStats(BaseModel):
    total_signed_in_users: int
    total_guest_users: int
    subscription_users: int
    requests_today: int
    window_days: int
    requests_history: List[dict]  # [{date, count}, ...]
    earnings_placeholder: float  # optional: from config or 0


class UserListItem(BaseModel):
    id: int
    email: Optional[str]
    name: Optional[str]
    is_guest: bool
    subscription_plan: Optional[str]
    subscription_started_at: Optional[str]
    subscription_ends_at: Optional[str]
    tokens_used: int
    tokens_remaining: Optional[int]  # for guest: GUEST_TOKEN_LIMIT - tokens_used
    last_login_at: Optional[str]
    created_at: str
    session_count: int


class UserListResponse(BaseModel):
    items: List[UserListItem]
    total: int


class UserDetailResponse(BaseModel):
    user: dict
    sessions: List[dict]
    reactions_summary: List[dict]
    token_limit: int
    tokens_used: int
    tokens_remaining: Optional[int]


class ReportListItem(BaseModel):
    id: int
    user_id: Optional[int]
    report_type: str
    description: Optional[str]
    meta_data: dict
    created_at: str


class ConversationSearchHit(BaseModel):
    message_id: int
    user_id: int
    session_id: str
    session_title: str
    role: str
    snippet: str
    created_at: str


def _user_token_limit(u: User) -> int:
    """Return token cap based on user plan."""
    plan = (u.subscription_plan or "").lower()
    if u.is_guest or plan in ("", "free"):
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


def _inject_new_token(response: Response, admin: Admin) -> None:
    """Set response header with new admin token for sliding expiry."""
    token = create_admin_token(admin.id, admin.email)
    response.headers[ADMIN_TOKEN_HEADER] = token


@router.post("/signin", response_model=AdminSignInResponse)
async def admin_signin(
    body: AdminSignInRequest,
    db: Session = Depends(get_db),
):
    """Admin sign in. Returns JWT with short expiry; use X-New-Admin-Token from responses to slide expiry."""
    admin = db.query(Admin).filter(Admin.email == body.email).first()
    if not admin or not verify_password(body.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials",
        )
    token = create_admin_token(admin.id, admin.email)
    return AdminSignInResponse(
        access_token=token,
        admin={
            "id": admin.id,
            "email": admin.email,
            "name": admin.name,
        },
    )


@router.get("/me")
async def admin_me(
    response: Response,
    admin: Admin = Depends(get_current_admin),
):
    """Current admin; returns new token in X-New-Admin-Token for sliding expiry."""
    _inject_new_token(response, admin)
    return {
        "id": admin.id,
        "email": admin.email,
        "name": admin.name,
    }


@router.get("/stats/dashboard", response_model=DashboardStats)
async def dashboard(
    response: Response,
    window_days: int = 7,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Dashboard: signed-in count, subscription count, requests today and past days, earnings."""
    _inject_new_token(response, admin)

    # Clamp window to allowed values (7, 30, 365)
    if window_days not in (7, 30, 365):
        window_days = 7

    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Users who have signed in (non-guest with email)
    total_signed_in = db.query(User).filter(User.is_guest == False).count()
    total_guest = db.query(User).filter(User.is_guest == True).count()
    # Subscription = non-free plan
    subscription_users = db.query(User).filter(
        User.is_guest == False,
        User.subscription_plan.isnot(None),
        User.subscription_plan != "free",
    ).count()

    # Requests = user messages per day
    requests_today = (
        db.query(func.count(Message.id))
        .filter(Message.role == "user", Message.created_at >= today_start)
        .scalar() or 0
    )

    requests_history: List[dict] = []
    # Daily aggregation for 7 or 30 days
    if window_days in (7, 30):
        for d in range(window_days):
            day_start = today_start - timedelta(days=d)
            day_end = day_start + timedelta(days=1)
            cnt = (
                db.query(func.count(Message.id))
                .filter(
                    Message.role == "user",
                    Message.created_at >= day_start,
                    Message.created_at < day_end,
                )
                .scalar() or 0
            )
            requests_history.append({"date": day_start.date().isoformat(), "count": cnt})
        requests_history.reverse()
    else:
        # Monthly aggregation for past ~12 months when window_days == 365
        # Start from the current month and go back 11 months
        year = today_start.year
        month = today_start.month
        for _ in range(12):
            month_start = datetime(year, month, 1)
            # Compute next month start
            if month == 12:
                next_year = year + 1
                next_month = 1
            else:
                next_year = year
                next_month = month + 1
            month_end = datetime(next_year, next_month, 1)
            cnt = (
                db.query(func.count(Message.id))
                .filter(
                    Message.role == "user",
                    Message.created_at >= month_start,
                    Message.created_at < month_end,
                )
                .scalar() or 0
            )
            # Label as YYYY-MM
            label = f"{month_start.year:04d}-{month_start.month:02d}"
            requests_history.append({"date": label, "count": cnt})
            # Move to previous month
            if month == 1:
                month = 12
                year -= 1
            else:
                month -= 1
        requests_history.reverse()

    # Earnings: optional env or 0
    earnings = float(os.getenv("ADMIN_EARNINGS_PLACEHOLDER", "0"))

    return DashboardStats(
        total_signed_in_users=total_signed_in,
        total_guest_users=total_guest,
        subscription_users=subscription_users,
        requests_today=requests_today,
        window_days=window_days,
        requests_history=requests_history,
        earnings_placeholder=earnings,
    )


@router.get("/users", response_model=UserListResponse)
async def list_users(
    response: Response,
    type: Optional[str] = None,  # guest | subscribed | all
    q: Optional[str] = None,  # search email or name
    plan: Optional[str] = None,
    min_tokens: Optional[int] = None,
    max_tokens: Optional[int] = None,
    created_from: Optional[str] = None,
    created_to: Optional[str] = None,
    last_login_from: Optional[str] = None,
    last_login_to: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: Optional[str] = None,
    sort_dir: Optional[str] = None,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List users. type=guest|subscribed|all (default all)."""
    _inject_new_token(response, admin)

    if limit <= 0:
        limit = 50
    if limit > 200:
        limit = 200
    if offset < 0:
        offset = 0

    query = db.query(User)
    if type == "guest":
        query = query.filter(User.is_guest == True)
    elif type == "subscribed":
        query = query.filter(User.is_guest == False).filter(
            User.subscription_plan.isnot(None),
            User.subscription_plan != "free",
        )
    # else all
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(or_(User.email.ilike(term), User.name.ilike(term)))
    if plan:
        query = query.filter(User.subscription_plan == plan)
    if min_tokens is not None:
        query = query.filter(User.tokens_used >= min_tokens)
    if max_tokens is not None:
        query = query.filter(User.tokens_used <= max_tokens)

    def _parse_dt(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None

    created_from_dt = _parse_dt(created_from)
    created_to_dt = _parse_dt(created_to)
    last_login_from_dt = _parse_dt(last_login_from)
    last_login_to_dt = _parse_dt(last_login_to)

    if created_from_dt:
        query = query.filter(User.created_at >= created_from_dt)
    if created_to_dt:
        query = query.filter(User.created_at <= created_to_dt)
    if last_login_from_dt:
        query = query.filter(User.last_login_at >= last_login_from_dt)
    if last_login_to_dt:
        query = query.filter(User.last_login_at <= last_login_to_dt)

    total = query.count()

    # Sorting
    sort_field = (sort_by or "").lower()
    sort_direction = (sort_dir or "desc").lower()
    if sort_field == "tokens":
        # Sort by remaining tokens for limited users (guest or free); others grouped
        remaining_expr = case(
            (
                or_(
                    User.is_guest == True,
                    User.subscription_plan == None,
                    User.subscription_plan == "free",
                ),
                GUEST_TOKEN_LIMIT - func.coalesce(User.tokens_used, 0),
            ),
            else_=GUEST_TOKEN_LIMIT,
        )
        order_col = remaining_expr
    else:
        order_col = User.created_at
    if sort_direction == "asc":
        query = query.order_by(order_col.asc())
    else:
        query = query.order_by(order_col.desc())

    users = query.offset(offset).limit(limit).all()
    out = []
    for u in users:
        session_count = db.query(DBSession).filter(DBSession.user_id == u.id).count()
        limit_tokens = _user_token_limit(u)
        tokens_used = u.tokens_used or 0
        tokens_remaining = max(0, limit_tokens - tokens_used)
        out.append(
            UserListItem(
                id=u.id,
                email=u.email,
                name=u.name,
                is_guest=u.is_guest,
                subscription_plan=u.subscription_plan,
                subscription_started_at=u.subscription_started_at.isoformat() if u.subscription_started_at else None,
                subscription_ends_at=u.subscription_ends_at.isoformat() if getattr(u, "subscription_ends_at", None) else None,
                tokens_used=tokens_used,
                tokens_remaining=tokens_remaining,
                last_login_at=u.last_login_at.isoformat() if u.last_login_at else None,
                created_at=u.created_at.isoformat() if u.created_at else "",
                session_count=session_count,
            )
        )
    return UserListResponse(items=out, total=total)


@router.get("/users/{user_id}", response_model=UserDetailResponse)
async def user_detail(
    user_id: int,
    response: Response,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """User detail: info, sessions (conversation list), reactions summary, token usage."""
    _inject_new_token(response, admin)

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    sessions = (
        db.query(DBSession)
        .filter(DBSession.user_id == user_id)
        .order_by(DBSession.updated_at.desc())
        .all()
    )
    sessions_data = [
        {
            "id": s.id,
            "title": s.title,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            "message_count": db.query(Message).filter(Message.session_id == s.id).count(),
        }
        for s in sessions
    ]

    # Reactions by type for this user's messages
    rq = (
        db.query(Reaction.reaction_type, func.count(Reaction.id))
        .join(Message)
        .filter(Message.user_id == user_id)
        .group_by(Reaction.reaction_type)
    )
    reactions_summary = [{"reaction_type": r, "count": c} for r, c in rq]

    tokens_used = user.tokens_used or 0
    limit_tokens = _user_token_limit(user)
    tokens_remaining = max(0, limit_tokens - tokens_used)

    return UserDetailResponse(
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "is_guest": user.is_guest,
            "subscription_plan": user.subscription_plan,
            "subscription_started_at": user.subscription_started_at.isoformat() if user.subscription_started_at else None,
            "subscription_ends_at": user.subscription_ends_at.isoformat() if getattr(user, "subscription_ends_at", None) else None,
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        },
        sessions=sessions_data,
        reactions_summary=reactions_summary,
        token_limit=limit_tokens,
        tokens_used=tokens_used,
        tokens_remaining=tokens_remaining,
    )


@router.get("/users/{user_id}/sessions/{session_id}/messages")
async def session_messages(
    user_id: int,
    session_id: str,
    response: Response,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get conversation (messages) for a session. Admin only."""
    _inject_new_token(response, admin)

    session = db.query(DBSession).filter(DBSession.id == session_id, DBSession.user_id == user_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    messages = (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    # Include attachment metadata so admin can see and preview files.
    # Also include full_content for optional expansion in the UI.
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content[:500] + "..." if m.content and len(m.content) > 500 else (m.content or ""),
            "full_content": m.content or "",
            "model": m.model,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "attachments": [
                {
                    "id": a.id,
                    "filename": a.filename,
                    "content_type": a.content_type,
                    "file_type": a.file_type,
                }
                for a in (m.attachments or [])
            ],
        }
        for m in messages
    ]


@router.get("/attachments/{attachment_id}/content")
async def admin_get_attachment_content(
    attachment_id: int,
    response: Response,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Serve attachment content for admin preview/download.
    Unlike the user endpoint, this allows any attachment (no ownership check).
    """
    _inject_new_token(response, admin)

    from database.models import Attachment, ATTACHMENTS_BASE  # avoid circular import
    import os

    att = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found")

    content_type = att.content_type or "application/octet-stream"

    # Database storage
    if att.storage_strategy == "database" and att.attachment_data is not None:
        return Response(
            content=bytes(att.attachment_data),
            media_type=content_type,
            headers={"Content-Disposition": f'inline; filename="{att.filename}"'},
        )

    # Local/disk storage
    if not att.storage_path:
        raise HTTPException(status_code=404, detail="Attachment content not found")

    path = os.path.join(ATTACHMENTS_BASE, att.storage_path)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Attachment file not found")

    with open(path, "rb") as f:
        data = f.read()

    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'inline; filename="{att.filename}"'},
    )


@router.get("/reports", response_model=List[ReportListItem])
async def list_reports(
    response: Response,
    user_id: Optional[int] = None,
    report_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List suspicious action reports."""
    _inject_new_token(response, admin)

    from core.suspicious_detection import get_reports

    reports = get_reports(db, user_id=user_id, report_type=report_type, limit=limit, offset=offset)
    return [
        ReportListItem(
            id=r.id,
            user_id=r.user_id,
            report_type=r.report_type,
            description=r.description,
            meta_data=r.meta_data or {},
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in reports
    ]


@router.get("/search/conversations", response_model=List[ConversationSearchHit])
async def search_conversations(
    response: Response,
    q: str,
    user_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Search for a word or sentence inside user conversations.
    Optionally filter by user_id.
    """
    _inject_new_token(response, admin)

    term = (q or "").strip()
    if not term:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if limit <= 0:
        limit = 50
    if limit > 200:
        limit = 200
    if offset < 0:
        offset = 0

    query = (
        db.query(Message, DBSession)
        .join(DBSession, Message.session_id == DBSession.id)
    )
    if user_id is not None:
        query = query.filter(DBSession.user_id == user_id)

    like = f"%{term}%"
    query = query.filter(Message.content.ilike(like))
    query = query.order_by(Message.created_at.desc()).offset(offset).limit(limit)

    rows = query.all()

    term_lower = term.lower()

    def make_snippet(text: str) -> str:
        if not text:
            return ""
        lower = text.lower()
        idx = lower.find(term_lower)
        if idx == -1:
            return text[:200] + "..." if len(text) > 200 else text
        start = max(0, idx - 60)
        end = min(len(text), idx + len(term) + 140)
        snippet = text[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."
        return snippet

    results: List[ConversationSearchHit] = []
    for msg, session in rows:
        snippet = make_snippet(msg.content or "")
        results.append(
            ConversationSearchHit(
                message_id=msg.id,
                user_id=session.user_id or 0,
                session_id=session.id,
                session_title=session.title,
                role=msg.role,
                snippet=snippet,
                created_at=msg.created_at.isoformat() if msg.created_at else "",
            )
        )
    return results
