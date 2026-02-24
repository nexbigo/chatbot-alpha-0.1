"""
Auth API: signin, register, me, API key.
"""
from fastapi import APIRouter, HTTPException, Depends, status, Request
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from database.db import get_db
from database.models import User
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
    is_guest: bool
    tokens_used: Optional[int] = None
    last_login_at: Optional[str] = None


class ApiKeyResponse(BaseModel):
    api_key: str
    message: str


class SubscribeResponse(BaseModel):
    user: UserInfo


def _user_to_info(u: User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "position": u.position,
        "subscription_plan": u.subscription_plan,
        "is_guest": u.is_guest,
        "tokens_used": u.tokens_used if u.is_guest or (u.subscription_plan or "").lower() in ("", "free") else None,
        "subscription_started_at": u.subscription_started_at.isoformat() if getattr(u, "subscription_started_at", None) else None,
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
    return UserInfo(
        id=user.id,
        email=user.email,
        name=user.name,
        position=user.position,
        subscription_plan=user.subscription_plan,
        is_guest=user.is_guest,
        tokens_used=user.tokens_used if user.is_guest or (user.subscription_plan or "").lower() in ("", "free") else None,
        subscription_started_at=user.subscription_started_at.isoformat() if getattr(user, "subscription_started_at", None) else None,
        last_login_at=user.last_login_at.isoformat() if user.last_login_at else None,
    )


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
    user: User = Depends(get_current_user_signed_in),
    db: Session = Depends(get_db),
):
    """
    Upgrade the signed-in user to a subscribed plan.
    In production, this would be called after successful payment.
    """
    if (user.subscription_plan or "").lower() not in ("", "free"):
        # Already subscribed
        return SubscribeResponse(user=_user_to_info(user))

    user.subscription_plan = "premium"
    user.subscription_started_at = datetime.utcnow()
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