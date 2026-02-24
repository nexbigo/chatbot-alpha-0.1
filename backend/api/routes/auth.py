"""
Auth API: signin, register, me, API key.
"""
from fastapi import APIRouter, HTTPException, Depends, status, Request
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from database.db import get_db
from database.models import User, GUEST_TOKEN_LIMIT
from core.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user_optional,
    get_current_user_signed_in,
    hash_api_key,
)

router = APIRouter()


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None
    position: Optional[str] = None
    phone: Optional[str] = None
    citizen_id: Optional[str] = None
    job_type: Optional[str] = None


class SignInRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserInfo(BaseModel):
    id: int
    email: Optional[str]
    name: Optional[str]
    position: Optional[str]
    subscription_plan: Optional[str]
    subscription_started_at: Optional[str] = None
    subscription_ends_at: Optional[str] = None
    is_guest: bool
    # Token usage information for the current period
    tokens_used: Optional[int] = None
    token_limit: Optional[int] = None
    tokens_remaining: Optional[int] = None
    last_login_at: Optional[str] = None


class ApiKeyResponse(BaseModel):
    api_key: str
    message: str


class SubscribeResponse(BaseModel):
    user: UserInfo


class SubscribeRequest(BaseModel):
    plan_id: str


def _user_token_limit(u: User) -> int:
    """Return token cap based on user plan (same rules as chat/admin)."""
    plan = (u.subscription_plan or "").lower() if getattr(u, "subscription_plan", None) else ""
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


def _user_to_info(u: User) -> dict:
    limit_tokens = _user_token_limit(u)
    used_tokens = u.tokens_used or 0
    return {
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "position": u.position,
        "subscription_plan": u.subscription_plan,
        "is_guest": u.is_guest,
        "tokens_used": used_tokens,
        "token_limit": limit_tokens,
        "tokens_remaining": max(0, limit_tokens - used_tokens),
        "subscription_started_at": u.subscription_started_at.isoformat() if getattr(u, "subscription_started_at", None) else None,
        "subscription_ends_at": u.subscription_ends_at.isoformat() if getattr(u, "subscription_ends_at", None) else None,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    db: Session = Depends(get_db),
):
    """Register a new user. Returns JWT and user info."""
    existing = db.query(User).filter(User.email == body.email).first()
    if existing and not existing.is_guest:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    if existing and existing.is_guest:
        # Convert guest to real user (reuse row)
        existing.email = body.email
        existing.password_hash = hash_password(body.password)
        existing.name = body.name or existing.name
        existing.position = body.position
        existing.phone = body.phone
        existing.citizen_id = body.citizen_id
        existing.job_type = body.job_type
        existing.is_guest = False
        existing.guest_id = None
        existing.subscription_plan = "free"
        existing.tokens_used = 0
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        user = existing
    else:
        user = User(
            email=body.email,
            password_hash=hash_password(body.password),
            name=body.name,
            position=body.position,
            phone=body.phone,
            citizen_id=body.citizen_id,
            job_type=body.job_type,
            is_guest=False,
            subscription_plan="free",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=_user_to_info(user))


@router.post("/signin", response_model=TokenResponse)
async def signin(
    body: SignInRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Sign in with email and password. Returns JWT and user info."""
    from core.suspicious_detection import record_failed_login

    user = db.query(User).filter(User.email == body.email, User.is_guest == False).first()
    if not user or not user.password_hash:
        record_failed_login(db, body.email, request.client.host if request.client else None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not verify_password(body.password, user.password_hash):
        record_failed_login(db, body.email, request.client.host if request.client else None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    user.last_login_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=_user_to_info(user))


@router.get("/me", response_model=UserInfo)
async def me(
    user: User = Depends(get_current_user_optional),
):
    """Return current user (signed-in or guest)."""
    return UserInfo(**_user_to_info(user))


@router.post("/api-key", response_model=ApiKeyResponse)
async def create_api_key(
    user: User = Depends(get_current_user_signed_in),
    db: Session = Depends(get_db),
):
    """Generate a new API key for the signed-in user. Previous key is replaced."""
    import secrets
    raw_key = f"sk-{secrets.token_urlsafe(32)}"
    user.api_key_hash = hash_api_key(raw_key)
    db.commit()
    return ApiKeyResponse(
        api_key=raw_key,
        message="Store this key securely; it will not be shown again.",
    )


@router.post("/subscribe", response_model=SubscribeResponse)
async def subscribe(
    body: SubscribeRequest,
    user: User = Depends(get_current_user_signed_in),
    db: Session = Depends(get_db),
):
    """
    Upgrade or change the signed-in user's subscription plan.
    In production, this would be called after successful payment.
    """
    plan_id = (body.plan_id or "").strip()
    plan_months_map = {
        "month_1": 1,
        "month_3": 3,
        "month_6": 6,
        "year_1": 12,
    }
    if plan_id not in plan_months_map:
        raise HTTPException(status_code=400, detail="Invalid subscription plan")

    now = datetime.utcnow()

    # Helper to add months to a datetime (approx, month-based)
    def _add_months(dt: datetime, months: int) -> datetime:
        year = dt.year
        month = dt.month + months
        day = dt.day
        year += (month - 1) // 12
        month = ((month - 1) % 12) + 1
        # clamp day to last day of target month
        from calendar import monthrange

        last_day = monthrange(year, month)[1]
        day = min(day, last_day)
        return dt.replace(year=year, month=month, day=day)

    user.subscription_plan = plan_id
    user.subscription_started_at = now
    user.subscription_ends_at = _add_months(now, plan_months_map[plan_id])
    # Reset token usage for the new subscription period
    user.tokens_used = 0
    db.commit()
    db.refresh(user)
    return SubscribeResponse(user=_user_to_info(user))


@router.post("/guest")
async def guest_ensure(
    guest_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Ensure a guest user exists for the given X-Guest-Id or body guest_id.
    Call with X-Guest-Id header (or body) to get or create guest. Returns guest user id for client to store.
    """
    # Prefer header; we don't have request in body for guest_id here, so require header or we generate one
    from fastapi import Request
    # This endpoint is called without auth; we need to accept optional guest_id in body or header
    gid = guest_id  # from query/body if we add it
    if not gid:
        gid = None  # will generate below
    # Actually for this endpoint we don't have Request in the signature. So we need to inject Request and read header
    # Let me change to use Request
    pass
    # Simpler: client generates UUID and sends X-Guest-Id on first request; get_current_user_optional creates guest.
    # So we don't need a separate /guest endpoint. Remove this and document that client must send X-Guest-Id (client-generated UUID) for guest mode.
    # I'll remove the stub and leave only register, signin, me, api-key.
# </think>
# Removing the incomplete guest endpoint and fixing the auth route.
# <｜tool▁calls▁begin｜><｜tool▁call▁begin｜>
# StrReplace