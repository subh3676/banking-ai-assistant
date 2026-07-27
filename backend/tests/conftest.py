"""Shared pytest fixtures."""

from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Isolate test DB / chroma before app import
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["OPENAI_API_KEY"] = "sk-your-openai-api-key-here"
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["ADMIN_EMAIL"] = "admin@bank.ai"
os.environ["ADMIN_PASSWORD"] = "Admin@12345"

tmpdir = tempfile.mkdtemp()
os.environ["CHROMA_PERSIST_DIR"] = os.path.join(tmpdir, "chroma")
os.environ["UPLOAD_DIR"] = os.path.join(tmpdir, "uploads")

from app.config import get_settings
from app.database import Base, get_db
from app.main import app, seed_database
from app.models import Role, User, UserRole
from app.security import hash_password

get_settings.cache_clear()
settings = get_settings()

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    for role in UserRole:
        db.add(Role(name=role.value, description=role.value))
    db.commit()
    admin_role = db.query(Role).filter(Role.name == "ADMIN").first()
    db.add(
        User(
            email="admin@bank.ai",
            hashed_password=hash_password("Admin@12345"),
            full_name="Admin",
            role_id=admin_role.id,
            customer_id="CUST001",
        )
    )
    cust_role = db.query(Role).filter(Role.name == "CUSTOMER").first()
    db.add(
        User(
            email="customer@bank.ai",
            hashed_password=hash_password("Customer@123"),
            full_name="Customer",
            role_id=cust_role.id,
            customer_id="CUST001",
        )
    )
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_token(client: TestClient) -> str:
    resp = client.post("/auth/login", json={"email": "admin@bank.ai", "password": "Admin@12345"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture
def customer_token(client: TestClient) -> str:
    resp = client.post("/auth/login", json={"email": "customer@bank.ai", "password": "Customer@123"})
    assert resp.status_code == 200
    return resp.json()["access_token"]
