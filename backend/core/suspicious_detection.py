"""
Suspicious user action detection: record events for admin reports.
"""
from datetime import datetime, timedelta
from typing import Optional, Any, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from database.models import User, SuspiciousReport

# In-memory counters for rate/failed-login detection (per identifier)
_failed_login_count: Dict[str, list] = {}  # email -> list of timestamps
_user_request_count: Dict[int, list] = {}   # user_id -> list of timestamps
_CLEANUP_AFTER = 3600  # seconds to keep in window


def _trim_old(timestamps: list, window_seconds: int = _CLEANUP_AFTER) -> list:
    cutoff = datetime.utcnow() - timedelta(seconds=window_seconds)
    return [t for t in timestamps if t > cutoff]


def record_failed_login(db: Session, email: str, ip: Optional[str] = None) -> Optional[SuspiciousReport]:
    """Record a failed login attempt. If too many in short window, create a report."""
    key = email.strip().lower() if email else (ip or "unknown")
    now = datetime.utcnow()
    if key not in _failed_login_count:
        _failed_login_count[key] = []
    _failed_login_count[key].append(now)
    _failed_login_count[key] = _trim_old(_failed_login_count[key], window_seconds=900)  # 15 min window
    count = len(_failed_login_count[key])
    if count >= 5:  # 5+ failed logins in 15 min
        report = SuspiciousReport(
            user_id=None,
            report_type="failed_login_spike",
            description=f"Multiple failed logins for {email or ip} ({count} in 15 min)",
            meta_data={"email": email, "ip": ip, "count": count},
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report
    return None


def record_suspicious_request(
    db: Session,
    user_id: int,
    report_type: str,
    description: str,
    meta_data: Optional[Dict[str, Any]] = None,
) -> SuspiciousReport:
    """Record a suspicious request (e.g. rate abuse, token abuse)."""
    report = SuspiciousReport(
        user_id=user_id,
        report_type=report_type,
        description=description,
        meta_data=meta_data or {},
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def check_request_rate(user_id: int, max_per_minute: int = 30) -> bool:
    """Returns True if rate is OK; False if over limit (caller may then record_suspicious_request)."""
    now = datetime.utcnow()
    if user_id not in _user_request_count:
        _user_request_count[user_id] = []
    _user_request_count[user_id].append(now)
    _user_request_count[user_id] = _trim_old(_user_request_count[user_id], window_seconds=60)
    return len(_user_request_count[user_id]) <= max_per_minute


def get_reports(
    db: Session,
    user_id: Optional[int] = None,
    report_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
):
    """List suspicious reports for admin. Optional filter by user_id or report_type."""
    q = db.query(SuspiciousReport).order_by(SuspiciousReport.created_at.desc())
    if user_id is not None:
        q = q.filter(SuspiciousReport.user_id == user_id)
    if report_type:
        q = q.filter(SuspiciousReport.report_type == report_type)
    return q.offset(offset).limit(limit).all()
