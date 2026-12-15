"""Health check and authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_user
from app.core.config import TRAINED_MODELS_DIR
from app.core.security import create_access_token, verify_password
from app.database.connection import get_db
from app.models import Bed, Department, User
from app.schemas.common import LoginRequest, TokenResponse

router = APIRouter(tags=["System & Auth"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Verify API, SQLite database connectivity, and trained ML model availability."""
    dept_count = db.scalar(select(func.count(Department.id))) or 0
    bed_count = db.scalar(select(func.count(Bed.id))) or 0
    model_ready = (TRAINED_MODELS_DIR / "admission_forecaster.joblib").exists()
    return {
        "status": "ok",
        "service": "BloomHealth API",
        "database_connected": True,
        "departments_seeded": dept_count,
        "beds_seeded": bed_count,
        "ml_model_ready": model_ready,
    }


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a demo administrator account and return a signed JWT token."""
    user = db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    token = create_access_token({"sub": user.email, "role": user.role, "name": user.full_name})
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    )


@router.get("/auth/me")
def get_me(user: User | None = Depends(get_optional_user)):
    """Return current authenticated user profile or demo context info."""
    if not user:
        return {"authenticated": False, "user": None}
    return {
        "authenticated": True,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }
