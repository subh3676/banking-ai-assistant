"""User management API (ADMIN)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.auth.deps import AdminUser
from app.database import get_db
from app.models import Role, User
from app.schemas import MessageResponse, UserCreate, UserOut, UserUpdate
from app.security import hash_password
from app.services.audit import write_audit

router = APIRouter(prefix="/users", tags=["Users"])


def _to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name,
        is_active=user.is_active,
        customer_id=user.customer_id,
        created_at=user.created_at,
    )


@router.get("", response_model=list[UserOut])
def list_users(_: AdminUser, db: Session = Depends(get_db)):
    users = db.query(User).options(joinedload(User.role)).order_by(User.id).all()
    return [_to_out(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, admin: AdminUser, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    role = db.query(Role).filter(Role.name == payload.role.value).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")
    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role_id=role.id,
        is_active=payload.is_active,
        customer_id=payload.customer_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    write_audit(
        db,
        event_type="USER_CREATED",
        event_category="admin",
        details=f"Created user {user.email} as {role.name}",
        user_id=admin.id,
    )
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user.id).first()
    return _to_out(user)


@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, admin: AdminUser, db: Session = Depends(get_db)):
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.customer_id is not None:
        user.customer_id = payload.customer_id
    if payload.password:
        user.hashed_password = hash_password(payload.password)
    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role.value).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role")
        user.role_id = role.id
    db.commit()
    db.refresh(user)
    write_audit(
        db,
        event_type="USER_UPDATED",
        event_category="admin",
        details=f"Updated user {user.email}",
        user_id=admin.id,
    )
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user.id).first()
    return _to_out(user)


@router.delete("/{user_id}", response_model=MessageResponse)
def deactivate_user(user_id: int, admin: AdminUser, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    write_audit(
        db,
        event_type="USER_DEACTIVATED",
        event_category="admin",
        details=f"Deactivated user {user.email}",
        user_id=admin.id,
    )
    return MessageResponse(message="User deactivated")
