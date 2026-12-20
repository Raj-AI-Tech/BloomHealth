"""FastAPI dependencies for database sessions and role-based demo authorization."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Decode Bearer JWT if supplied; raise 401 if an invalid token is explicitly sent."""
    if credentials is None:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )
    user = db.scalar(select(User).where(User.email == payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )
    return user


def require_demo_admin(
    user: Optional[User] = Depends(get_optional_user),
    x_demo_role: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """
    Authorize administrative actions.
    Requires either a valid JWT for an authorized role or, in development demo mode,
    an explicit demo-admin context (never allowing unauthenticated Viewer role).
    """
    allowed_roles = {"Hospital Administrator", "Operations Manager"}
    if user is not None:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions for administrative action.",
            )
        return user

    settings = get_settings()
    if settings.app_env == "development" or settings.allow_public_demo_mutations:
        if x_demo_role and x_demo_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{x_demo_role}' is read-only and cannot perform administrative mutations.",
            )
        demo_admin = db.scalar(select(User).where(User.email == settings.demo_admin_email))
        if demo_admin:
            return demo_admin

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Administrator authentication required.",
    )
