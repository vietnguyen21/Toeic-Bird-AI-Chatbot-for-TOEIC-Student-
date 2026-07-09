from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import logging

from backend.app.core.auth import get_current_user
from backend.app.services.chat_service import chat_service

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., description="The user's question or message")
    mode: str = Field("auto", description="Chat mode: 'auto', 'answer_now', 'step_by_step'")
    document_id: Optional[str] = Field(None, description="Optional specific document ID for RAG")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    session_id: Optional[str] = Field(None, description="Session ID for grouping chat history")


@router.post("/", tags=["chat"])
async def chat_endpoint(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(get_current_user),
):
    if not request.message.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty.")

    user_id = user["user_id"]
    response = await chat_service.get_chat_response(
        user_id=user_id,
        message=request.message,
        mode=request.mode,
        document_id=request.document_id,
        session_id=request.session_id,
    )

    return {
        "user_id": user_id,
        "source": response["source"],
        "answer": response["answer"],
        "structured": response["structured"],
        "mode": request.mode,
    }
