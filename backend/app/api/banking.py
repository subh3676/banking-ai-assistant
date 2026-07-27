"""Live banking tool HTTP APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import CurrentUser
from app.database import get_db
from app.schemas import ToolResponse
from app.tools.banking import (
    get_account_balance,
    get_accounts,
    get_credit_cards,
    get_loan_details,
    get_transactions,
    tool_orchestrator,
)

router = APIRouter(prefix="/api", tags=["Banking APIs"])


@router.get("/accounts", response_model=ToolResponse)
def accounts(user: CurrentUser, db: Session = Depends(get_db)):
    result = tool_orchestrator.execute(
        db, tool_name="get_accounts", user_id=user.id, customer_id=user.customer_id
    )
    return ToolResponse(**result)


@router.get("/balance", response_model=ToolResponse)
def balance(user: CurrentUser, db: Session = Depends(get_db), account_id: str | None = None):
    result = tool_orchestrator.execute(
        db,
        tool_name="get_account_balance",
        user_id=user.id,
        customer_id=user.customer_id,
        account_id=account_id,
    )
    return ToolResponse(**result)


@router.get("/transactions", response_model=ToolResponse)
def transactions(user: CurrentUser, db: Session = Depends(get_db), limit: int = 10):
    result = tool_orchestrator.execute(
        db,
        tool_name="get_transactions",
        user_id=user.id,
        customer_id=user.customer_id,
        limit=limit,
    )
    return ToolResponse(**result)


@router.get("/loans", response_model=ToolResponse)
def loans(user: CurrentUser, db: Session = Depends(get_db)):
    result = tool_orchestrator.execute(
        db, tool_name="get_loan_details", user_id=user.id, customer_id=user.customer_id
    )
    return ToolResponse(**result)


@router.get("/cards", response_model=ToolResponse)
def cards(user: CurrentUser, db: Session = Depends(get_db)):
    result = tool_orchestrator.execute(
        db, tool_name="get_credit_cards", user_id=user.id, customer_id=user.customer_id
    )
    return ToolResponse(**result)
