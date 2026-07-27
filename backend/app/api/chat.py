"""Chat / RAG query API with optional tool calling."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth.deps import CurrentUser
from app.database import get_db
from app.rag.service import rag_service
from app.schemas import ChatQueryRequest, ChatQueryResponse
from app.security.pii import mask_pii
from app.services.audit import write_audit
from app.tools.banking import tool_orchestrator

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/query", response_model=ChatQueryResponse)
def chat_query(payload: ChatQueryRequest, user: CurrentUser, db: Session = Depends(get_db)):
    tool_name = None
    if payload.use_tools:
        tool_name = tool_orchestrator.select_tool(payload.query)

    if tool_name:
        result = tool_orchestrator.execute(
            db,
            tool_name=tool_name,
            user_id=user.id,
            customer_id=user.customer_id,
        )
        answer = mask_pii(json.dumps(result.get("data", {}), indent=2))
        write_audit(
            db,
            event_type="TOOL_CALL",
            event_category="tool",
            details=f"{tool_name}: {payload.query}",
            user_id=user.id,
        )
        return ChatQueryResponse(
            answer=answer,
            sources=[],
            conversation_id=payload.conversation_id,
            tool_used=tool_name,
        )

    response = rag_service.query(
        db,
        query=payload.query,
        user_id=user.id,
        conversation_id=payload.conversation_id,
    )
    write_audit(
        db,
        event_type="POLICY_QUERY",
        event_category="policy",
        details=payload.query[:500],
        user_id=user.id,
    )
    return response


@router.post("/query/stream")
async def chat_query_stream(payload: ChatQueryRequest, user: CurrentUser, db: Session = Depends(get_db)):
    """Simple SSE-style streaming of the final answer in chunks."""

    response = chat_query(payload, user, db)

    async def event_generator():
        text = response.answer
        chunk_size = 40
        for i in range(0, len(text), chunk_size):
            piece = text[i : i + chunk_size]
            yield f"data: {json.dumps({'token': piece})}\n\n"
        yield f"data: {json.dumps({'done': True, 'sources': [s.model_dump() for s in response.sources], 'conversation_id': response.conversation_id, 'tool_used': response.tool_used})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
