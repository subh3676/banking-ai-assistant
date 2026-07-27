"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.models import DocumentStatus, UserRole


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    expires_in: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    role: UserRole = UserRole.CUSTOMER
    customer_id: Optional[str] = None


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    role: UserRole = UserRole.CUSTOMER
    customer_id: Optional[str] = None
    is_active: bool = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    customer_id: Optional[str] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    customer_id: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SourceCitation(BaseModel):
    document: str
    page: int
    score: Optional[float] = None


class ChatQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[int] = None
    use_tools: bool = True


class ChatQueryResponse(BaseModel):
    answer: str
    sources: List[SourceCitation] = []
    conversation_id: Optional[int] = None
    tokens_used: int = 0
    latency_ms: float = 0.0
    retrieval_score: Optional[float] = None
    tool_used: Optional[str] = None


class DocumentOut(BaseModel):
    id: int
    name: str
    document_type: str
    current_version: str
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    page_count: Optional[int] = None

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int]
    event_type: str
    event_category: str
    details: str
    ip_address: Optional[str]
    success: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class MonitoringSummary(BaseModel):
    request_count: int
    error_count: int
    average_latency_ms: float
    total_tokens: int
    total_cost_usd: float
    policy_searches: int
    embedding_time_ms: float
    retrieval_time_ms: float
    llm_generation_time_ms: float
    monthly_cost_usd: float


class EvaluationOut(BaseModel):
    id: int
    query: str
    answer: str
    precision_at_k: float
    recall: float
    latency_ms: float
    groundedness: float
    citation_validity: float
    hallucination_ratio: float
    created_at: datetime

    model_config = {"from_attributes": True}


class ToolResponse(BaseModel):
    status: str = "success"
    data: dict[str, Any] = {}


class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None
