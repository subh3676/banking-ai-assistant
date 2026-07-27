"""Authentication API routes."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.auth.deps import CurrentUser
from app.config import get_settings
from app.database import get_db
from app.models import Role, User, UserRole
from app.schemas import LoginRequest, MessageResponse, RefreshRequest, RegisterRequest, TokenResponse, UserOut
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.services.audit import write_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == payload.email.lower())
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        write_audit(
            db,
            event_type="LOGIN_FAILED",
            event_category="authentication",
            details=f"Failed login for {payload.email}",
            ip_address=request.client.host if request.client else None,
            success=False,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User deactivated")

    expire_minutes = settings.access_token_expire_minutes * (7 if payload.remember_me else 1)
    access = create_access_token(
        user.email, user.role.name, expires_delta=timedelta(minutes=expire_minutes)
    )
    refresh = create_refresh_token(user.email, user.role.name)
    write_audit(
        db,
        event_type="LOGIN_SUCCESS",
        event_category="authentication",
        details=f"User {user.email} logged in",
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        role=user.role.name,
        expires_in=expire_minutes * 60,
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    role = db.query(Role).filter(Role.name == payload.role.value).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")

    # Only allow self-registration as CUSTOMER by default
    if payload.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Public registration limited to CUSTOMER role")

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role_id=role.id,
        customer_id=payload.customer_id or f"CUST{db.query(User).count() + 1:03d}",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    write_audit(
        db,
        event_type="USER_REGISTERED",
        event_category="authentication",
        details=f"Registered {user.email}",
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role.name,
        is_active=user.is_active,
        customer_id=user.customer_id,
        created_at=user.created_at,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        data = decode_token(payload.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    if data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    email = data.get("sub")
    user = db.query(User).options(joinedload(User.role)).filter(User.email == email).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    access = create_access_token(user.email, user.role.name)
    refresh = create_refresh_token(user.email, user.role.name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        role=user.role.name,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name,
        is_active=user.is_active,
        customer_id=user.customer_id,
        created_at=user.created_at,
    )


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(email: str, db: Session = Depends(get_db)):
    # Demo endpoint — does not send email; logs audit event only
    user = db.query(User).filter(User.email == email.lower()).first()
    write_audit(
        db,
        event_type="FORGOT_PASSWORD",
        event_category="authentication",
        details=f"Password reset requested for {email}",
        user_id=user.id if user else None,
        success=bool(user),
    )
    return MessageResponse(message="If the account exists, reset instructions were sent.")
