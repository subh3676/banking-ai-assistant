"""Banking AI Assistant FastAPI application entrypoint."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import audit, auth, banking, chat, documents, monitoring, users
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.middleware import PromptInjectionMiddleware, RateLimitMiddleware, TimingMiddleware
from app.models import Role, User, UserRole
from app.security import hash_password
from app.utils.logging import logger, setup_logging

settings = get_settings()


def seed_database() -> None:
    db = SessionLocal()
    try:
        for role in UserRole:
            existing = db.query(Role).filter(Role.name == role.value).first()
            if not existing:
                db.add(Role(name=role.value, description=f"{role.value} role"))
        db.commit()

        admin_role = db.query(Role).filter(Role.name == UserRole.ADMIN.value).first()
        admin = db.query(User).filter(User.email == settings.admin_email.lower()).first()
        if not admin and admin_role:
            admin = User(
                email=settings.admin_email.lower(),
                hashed_password=hash_password(settings.admin_password),
                full_name=settings.admin_full_name,
                role_id=admin_role.id,
                customer_id="CUST001",
                is_active=True,
            )
            db.add(admin)
            db.commit()

        # Seed demo employee/customer/auditor
        demos = [
            ("employee@bank.ai", "Employee@123", "Branch Employee", UserRole.EMPLOYEE, "CUST001"),
            ("customer@bank.ai", "Customer@123", "John Doe", UserRole.CUSTOMER, "CUST001"),
            ("auditor@bank.ai", "Auditor@123", "Audit Officer", UserRole.AUDITOR, None),
        ]
        for email, password, name, role_enum, customer_id in demos:
            if db.query(User).filter(User.email == email).first():
                continue
            role = db.query(Role).filter(Role.name == role_enum.value).first()
            if role:
                db.add(
                    User(
                        email=email,
                        hashed_password=hash_password(password),
                        full_name=name,
                        role_id=role.id,
                        customer_id=customer_id,
                    )
                )
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.chroma_persist_dir, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    seed_database()
    logger.info("Banking AI Assistant started")
    yield
    logger.info("Banking AI Assistant stopped")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Enterprise Banking AI Assistant with RAG, tool calling, and observability",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(TimingMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(PromptInjectionMiddleware)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(monitoring.router)
app.include_router(audit.router)
app.include_router(banking.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/")
def root():
    return {
        "message": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }
