"""Secure banking tool calling with mocked live data + PII masking."""

from __future__ import annotations

import json
import time
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from app.models import ToolExecution
from app.security.pii import mask_dict


# Demo banking dataset keyed by customer_id
BANK_DATA: dict[str, dict[str, Any]] = {
    "CUST001": {
        "accounts": [
            {"account_id": "ACC1001", "type": "SAVINGS", "currency": "USD", "status": "ACTIVE"},
            {"account_id": "ACC1002", "type": "CHECKING", "currency": "USD", "status": "ACTIVE"},
        ],
        "balances": {
            "ACC1001": {"account_id": "ACC1001", "available": 15234.55, "ledger": 15234.55},
            "ACC1002": {"account_id": "ACC1002", "available": 3201.10, "ledger": 3250.10},
        },
        "transactions": [
            {
                "txn_id": "TXN9001",
                "account_id": "ACC1001",
                "amount": -120.50,
                "description": "POS Purchase",
                "date": "2026-07-20",
            },
            {
                "txn_id": "TXN9002",
                "account_id": "ACC1001",
                "amount": 2500.00,
                "description": "Salary Credit",
                "date": "2026-07-01",
            },
        ],
        "loans": [
            {
                "loan_id": "LN7001",
                "type": "HOME",
                "principal": 250000,
                "outstanding": 198450.25,
                "rate": 6.5,
                "status": "ACTIVE",
            }
        ],
        "cards": [
            {
                "card_id": "CRD5001",
                "card_number": "1234567890123456",
                "type": "CREDIT",
                "limit": 10000,
                "available": 6400,
                "email": "john.doe@gmail.com",
                "mobile": "9876543210",
            }
        ],
    },
    "CUST002": {
        "accounts": [
            {"account_id": "ACC2001", "type": "SAVINGS", "currency": "USD", "status": "ACTIVE"},
        ],
        "balances": {
            "ACC2001": {"account_id": "ACC2001", "available": 890.00, "ledger": 890.00},
        },
        "transactions": [],
        "loans": [],
        "cards": [
            {
                "card_id": "CRD5002",
                "card_number": "4111111111111111",
                "type": "DEBIT",
                "limit": 0,
                "available": 890.00,
                "email": "jane.smith@bank.ai",
                "mobile": "9123456780",
            }
        ],
    },
}


def _customer_or_default(customer_id: Optional[str]) -> str:
    if customer_id and customer_id in BANK_DATA:
        return customer_id
    return "CUST001"


def get_account_balance(customer_id: Optional[str] = None, account_id: Optional[str] = None) -> dict:
    cid = _customer_or_default(customer_id)
    balances = BANK_DATA[cid]["balances"]
    if account_id:
        data = balances.get(account_id, {})
    else:
        data = {"accounts": list(balances.values())}
    return {"status": "success", "data": mask_dict(data if isinstance(data, dict) else {"value": data})}


def get_transactions(customer_id: Optional[str] = None, limit: int = 10) -> dict:
    cid = _customer_or_default(customer_id)
    txns = BANK_DATA[cid]["transactions"][:limit]
    return {"status": "success", "data": {"transactions": mask_dict({"items": txns})["items"]}}


def get_loan_details(customer_id: Optional[str] = None) -> dict:
    cid = _customer_or_default(customer_id)
    return {"status": "success", "data": {"loans": BANK_DATA[cid]["loans"]}}


def get_credit_cards(customer_id: Optional[str] = None) -> dict:
    cid = _customer_or_default(customer_id)
    cards = [mask_dict(c) for c in BANK_DATA[cid]["cards"]]
    return {"status": "success", "data": {"cards": cards}}


def get_accounts(customer_id: Optional[str] = None) -> dict:
    cid = _customer_or_default(customer_id)
    return {"status": "success", "data": {"accounts": BANK_DATA[cid]["accounts"]}}


TOOL_REGISTRY: dict[str, Callable[..., dict]] = {
    "get_account_balance": get_account_balance,
    "get_transactions": get_transactions,
    "get_loan_details": get_loan_details,
    "get_credit_cards": get_credit_cards,
    "get_accounts": get_accounts,
}


TOOL_KEYWORDS = {
    "get_account_balance": ["balance", "available funds", "how much"],
    "get_transactions": ["transaction", "statement", "recent spend", "history"],
    "get_loan_details": ["loan", "mortgage", "emi", "outstanding loan"],
    "get_credit_cards": ["credit card", "card limit", "my card"],
    "get_accounts": ["my account", "list account", "accounts"],
}


class ToolOrchestrator:
    def select_tool(self, query: str) -> Optional[str]:
        q = query.lower()
        for tool, keywords in TOOL_KEYWORDS.items():
            if any(k in q for k in keywords):
                return tool
        return None

    def execute(
        self,
        db: Session,
        *,
        tool_name: str,
        user_id: Optional[int],
        customer_id: Optional[str],
        **kwargs: Any,
    ) -> dict:
        start = time.perf_counter()
        fn = TOOL_REGISTRY.get(tool_name)
        if not fn:
            result = {"status": "error", "data": {"message": f"Unknown tool: {tool_name}"}}
        else:
            result = fn(customer_id=customer_id, **kwargs)
        latency = (time.perf_counter() - start) * 1000
        db.add(
            ToolExecution(
                user_id=user_id,
                tool_name=tool_name,
                arguments_json=json.dumps({"customer_id": customer_id, **kwargs}),
                result_json=json.dumps(result),
                status=result.get("status", "success"),
                latency_ms=latency,
            )
        )
        db.commit()
        return result


tool_orchestrator = ToolOrchestrator()
