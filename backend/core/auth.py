"""
Authentication: JWT, password hashing, API key, and current-user dependency.
Supports: Bearer JWT (signed-in), X-API-Key (programmatic), X-Guest-Id (anonymous).
"""
import os
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Optional

import jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from database.db import get_db
from database.models import User

# JWT
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production-use-long-secret")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int, email: Optional[str] = None) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "email": email or "", "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except Exception:
        return None


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(plain_key: str, hashed: str) -> bool:
    return hashlib.sha256(plain_key.encode()).hexdigest() == hashed


def get_or_create_guest_user(db: Session, guest_id: str) -> User:
    """Get existing guest user by guest_id or create one."""
    user = db.query(User).filter(User.guest_id == guest_id, User.is_guest == True).first()
    if user:
        return user
    user = User(
        is_guest=True,
        guest_id=guest_id,
        name="Guest",
        subscription_plan="free",
        tokens_used=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_current_user_optional(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """
    Resolve current user from request. Every API request that needs user context
    must send one of: Authorization Bearer <jwt>, X-API-Key <key>, or X-Guest-Id <uuid>.
    Returns User (signed-in or guest). Raises 401 if none provided.
    """
    # 1) API Key
    api_key = request.headers.get("X-API-Key")
    if api_key:
        key_hash = hash_api_key(api_key)
        user = db.query(User).filter(User.api_key_hash == key_hash).first()
        if user:
            return user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    # 2) Bearer JWT
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        token = auth.split(" ", 1)[1]
        payload = decode_access_token(token)
        if payload and "sub" in payload:
            user_id = int(payload["sub"])
            user = db.query(User).filter(User.id == user_id).first()
            if user and not user.is_guest:
                return user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    # 3) Guest
    guest_id = request.headers.get("X-Guest-Id")
    if guest_id:
        guest_id = guest_id.strip()
        if guest_id:
            return get_or_create_guest_user(db, guest_id)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required: send Authorization Bearer token, X-API-Key, or X-Guest-Id for guest mode",
    )


def get_current_user_signed_in(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Require a signed-in user (no guest). Use for sign-in-only endpoints."""
    user = get_current_user_optional(request, db)
    if user.is_guest:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign in required",
        )
    return user
